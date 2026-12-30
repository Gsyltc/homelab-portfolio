#!/usr/bin/env python3
"""Messages de gate et réponses humaines du workflow Homelab, avec registre durable.

  render --dir D --gate G --stack S [--phase P] [--prenom N] [--mention M] [--link U]
         [--gate-type light|granular|explicit] [--part message|notification] [--input F] [--card F]
      Lignes JSON (stdin ou --input) -> message au format `output-format` (§ 2 à § 4)
      ou consigne de notification (§ 5). Les identifiants D<n> viennent du registre.
      `--card F` : écrit aussi la question à choix (10 décisions par fichier : F, F-2, …) et
      réduit le tableau du message à l'identifiant, au contexte et à l'impact.
      `alternatives` : liste de 4 valeurs au plus ; la carte porte un choix `Corriger : <valeur>` par alternative.
      Gate léger (`proposition-initiale`, type `light`) : le QUOI seulement. Sans décision,
      ni message ni notification (code 2). Blocs de COMMENT (Vault, actions) : gate `parametres`.

  parse --dir D [--input F] [--dry-run]
      Réponse humaine, texte ou réponse de question à choix (stdin ou --input) -> JSON structuré. Ambiguïté : question de
      clarification, jamais de devinette. Les réponses résolues sont écrites au registre.
      Chaque Corriger ou Rejeter résolu produit une ligne `[candidat-règle]` (clé `candidats`),
      sauf au gate `actions-humaines`, où « Accepter sauf » ne confirme par ailleurs rien.
      « Accepter sauf » n'accepte pas non plus `vault-ecriture` ni `kestra-deploiement`.
      Statut écrit : Accepter ou Corriger vers une alternative listée -> `validee` ; Rejeter -> `rejetee`
      (jamais re-présentée) ; autre Corriger, et Rejeter au gate `actions-humaines` -> `a_representer`.

Registre : `<D>/decisions.json`, `D` = `.a-valider/<id-tâche>/<stack>`. Numérotation globale :
aucun identifiant n'est réutilisé. Python >= 3.9, bibliothèque standard uniquement.
Code retour : 0 = terminé, 3 = suite requise (parse), 2 = erreur d'usage ou d'entrée.
Aucun secret : une entrée qui en contient est refusée sans être recopiée ni enregistrée.
"""

from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

from gate_candidates import SLUG, candidate_line

REGISTRY = "decisions.json"
VERSION = 1
PENDING, TO_REPRESENT, VALIDATED, REJECTED = "en_attente", "a_representer", "validee", "rejetee"

# Gate léger : le QUOI seulement (`output-format` § 3). Seul gate de type `light`.
LIGHT_GATE = "proposition-initiale"
# Signatures de décision (`intent-scope-approval` Step 3) et noms de paramètre déduit du QUOI.
QUOI_SIGNATURES = {"intention", "scope-axes", "cible-deploiement", "domaine"}
QUOI_PARAMS = {"intention", "scope", "axes", "cible", "domaine"}
# Blocs de lignes -> gates où ils sont admis (`vault` et `action` : COMMENT, donc Cadrage).
BLOCK_GATES = {"deduit": {LIGHT_GATE, "parametres"}, "vault": {"parametres"}, "action": {"parametres"}}

# Gate -> (phase, action). `blocage` : phase fournie par --phase.
GATES = {
    LIGHT_GATE: ("idéation", "valider l'intention et le périmètre"),
    "parametres": ("cadrage", "valider les informations"),
    "synthese-qa-securite": ("production", "arbitrer les écarts relevés"),
    "validation-finale": ("validation", "valider les livrables, le dépôt et le déploiement"),
    "validation-n8n": ("validation", "valider les modifications et les appels"),
    "validation-home-assistant": ("validation", "valider les modifications et les appels"),
    "actions-humaines": ("déploiement", "confirmer les actions réalisées"),
    "regles": ("clôture", "statuer sur les règles proposées"),
    "blocage": (None, "débloquer la situation"),
}
# Sujet de la notification, par gate (défaut : la stack).
SUBJECTS = {"validation-n8n": "le flux", "validation-home-assistant": "l'élément"}
VERDICTS = {"conforme": "✅ conforme", "ecart": "⚠️ écart", "indisponible": "⛔ indisponible"}
VAULT_MOTIFS = {"absente", "vide", "tiret", "to_change", "indisponible"}
VERBS = {
    "accepter": "accepter", "accepte": "accepter", "✅": "accepter",
    "corriger": "corriger", "corrige": "corriger", "💬": "corriger",
    "rejeter": "rejeter", "rejete": "rejeter", "❌": "rejeter",
}


CARD_SIZE = 10
# Une question porte 6 options au plus : Accepter, Rejeter et les alternatives.
MAX_ALTERNATIVES = 4
# Gate de confirmation : « fait » ou « pas fait », jamais de validation en bloc ni de candidat-règle.
ACTIONS_GATE = "actions-humaines"
# Proposition « oui » sur une action à impact : réponse propre exigée, jamais de validation en bloc.
OWN_ANSWER_SIGNATURES = {"vault-ecriture", "kestra-deploiement"}


class GateError(Exception):
    """Erreur d'usage ou d'entrée (code retour 2)."""


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# --------------------------------------------------------------------------- #
# Garde-fou secret : aucune valeur n'entre dans un message ni dans le registre
# --------------------------------------------------------------------------- #

_SECRET_KEY = re.compile(
    r"(?i)\w*(?:password|passwd|pwd|token|secret|api[_-]?key|access[_-]?key)\w*\s*[:=]\s*['\"]?(\S{8,})"
)
_SECRET_OTHER = (
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{16,}"),
)


def looks_secret(text: str) -> bool:
    if any(p.search(text) for p in _SECRET_OTHER):
        return True
    for m in _SECRET_KEY.finditer(text):
        value = m.group(1).strip("'\"")
        if value.startswith(("${", "vault:", "/run/secrets/")):
            continue
        mixed = re.search(r"[A-Za-z]", value) and re.search(r"\d", value)
        if mixed or len(value) >= 20:
            return True
    return False


def refuse_secret(text: str, where: str) -> None:
    if looks_secret(text):
        raise GateError(f"secret probable dans {where} : rien n'est écrit ni recopié")


# --------------------------------------------------------------------------- #
# Registre
# --------------------------------------------------------------------------- #


def load_registry(directory: Path) -> dict:
    path = directory / REGISTRY
    if not path.exists():
        return {"version": VERSION, "suivant": 1, "decisions": []}
    try:
        reg = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise GateError(f"{path} illisible : {exc.msg}") from exc
    if not isinstance(reg, dict) or reg.get("version") != VERSION or "decisions" not in reg:
        raise GateError(f"{path} : format de registre inconnu")
    reg["suivant"] = max(reg.get("suivant", 1), 1 + max((int(d["id"][1:]) for d in reg["decisions"]), default=0))
    return reg


def save_registry(directory: Path, reg: dict) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / REGISTRY
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def find(reg: dict, ident: str) -> dict | None:
    return next((d for d in reg["decisions"] if d["id"] == ident), None)


def pending(reg: dict) -> list[dict]:
    return [d for d in reg["decisions"] if d["statut"] == PENDING]


# --------------------------------------------------------------------------- #
# render
# --------------------------------------------------------------------------- #


def cell(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ").strip()


def read_rows(text: str) -> list[dict]:
    rows = []
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise GateError(f"ligne {n} : JSON invalide ({exc.msg})") from exc
        if not isinstance(row, dict) or "type" not in row:
            raise GateError(f"ligne {n} : objet avec champ `type` attendu")
        refuse_secret(line, f"la ligne {n}")
        rows.append(row)
    return rows


def need(row: dict, n: int, *keys: str) -> list[str]:
    missing = [k for k in keys if not str(row.get(k, "")).strip()]
    if missing:
        raise GateError(f"ligne {n} ({row['type']}) : champ(s) manquant(s) : {', '.join(missing)}")
    return [str(row[k]) for k in keys]


def read_alternatives(row: dict, n: int) -> list[str]:
    raw = row.get("alternatives")
    if raw is None or raw == "":
        return []
    if not isinstance(raw, list) or not all(isinstance(a, str) and a.strip() for a in raw):
        raise GateError(f"ligne {n} : `alternatives` doit être une liste de valeurs non vides")
    values = [plain(a) for a in raw]
    if len({fold(v) for v in values}) != len(values):
        raise GateError(f"ligne {n} : `alternatives` en double")
    if len(values) > MAX_ALTERNATIVES:
        raise GateError(f"ligne {n} : {MAX_ALTERNATIVES} alternatives au plus, en retirer avant de présenter")
    return values


def alternatives_of(dec: dict) -> list[str]:
    """Alternatives en liste. Registre antérieur (texte libre) : aucune valeur à proposer."""
    raw = dec.get("alternatives")
    return raw if isinstance(raw, list) else []


def check_light_signature(signature: str, n: int, gate: str) -> None:
    if gate == LIGHT_GATE and signature not in QUOI_SIGNATURES:
        raise GateError(f"ligne {n} : décision `{signature}` hors QUOI, non admise au gate léger "
                        f"(admis : {', '.join(sorted(QUOI_SIGNATURES))})")


def register_decision(reg: dict, row: dict, n: int, gate: str) -> dict:
    contexte, proposition = need(row, n, "contexte", "proposition")
    fields = {
        "contexte": contexte,
        "proposition": proposition,
        "alternatives": read_alternatives(row, n),
        "justification": str(row.get("justification", "")).strip(),
        "compromis": str(row.get("compromis", "")).strip(),
        "impact": str(row.get("impact", "")).strip(),
    }
    ident = row.get("id")
    known = find(reg, str(ident)) if ident else None
    if fields["alternatives"] and (known or row).get("signature") in OWN_ANSWER_SIGNATURES:
        raise GateError(f"ligne {n} : question en oui / non à impact, aucune alternative admise")
    if not ident:
        signature, stage = need(row, n, "signature", "stage")
        for label, value in (("signature", signature), ("stage", stage)):
            if not SLUG.fullmatch(value):
                raise GateError(f"ligne {n} : {label} invalide (minuscules, chiffres et tirets, 64 caractères au plus)")
        check_light_signature(signature, n, gate)
        fields.update(signature=signature, stage=stage, secret=row.get("secret") is True)
    if ident:
        dec = find(reg, str(ident))
        if dec is None:
            raise GateError(f"ligne {n} : identifiant inconnu {ident}")
        if dec["statut"] != TO_REPRESENT:
            raise GateError(f"ligne {n} : {ident} n'est pas à re-présenter (statut {dec['statut']})")
        check_light_signature(dec["signature"], n, gate)
        dec.update(fields, statut=PENDING, represente_le=now())
        return dec
    dec = {"id": f"D{reg['suivant']}", "gate": gate, **fields, "statut": PENDING,
           "propose_le": now(), "historique": []}
    reg["suivant"] += 1
    reg["decisions"].append(dec)
    return dec


def has_gate(rows: list[dict]) -> bool:
    """Un gate est posté s'il porte au moins une décision ou un point bloquant."""
    return any(row["type"] in ("decision", "blocage") for row in rows)


def notification(gate: str, stack: str, phase: str, prenom: str, link: str) -> str:
    action = GATES[gate][1]
    lead = f"{prenom}, merci de" if prenom else "Merci de"
    subject = SUBJECTS.get(gate, "la stack")
    lines = [
        f"Titre: {stack} : phase de {phase}",
        f"Message: {lead} {action} de la phase de {phase} pour {subject} {stack}",
        "Priorité: high",
    ]
    if link:
        lines.append(f"Lien: {link}")
    return "\n".join(lines) + "\n"


def plain(value: object) -> str:
    return str(value).replace("\n", " ").strip()


def card_title(dec: dict) -> str:
    return f"{dec['id']} — {plain(dec['contexte'])}"


def question(dec: dict) -> dict:
    """Une décision -> une question à choix."""
    if dec.get("gate") == ACTIONS_GATE:  # libellés inchangés : la lecture de la carte les exige
        options = [{"id": "accepter", "label": "Accepter", "description": "Action réalisée"},
                   {"id": "rejeter", "label": "Rejeter", "description": "Pas encore réalisée"}]
    else:
        options = [{"id": "accepter", "label": "Accepter"},
                   *({"id": f"corriger-{n}", "label": f"Corriger : {value}"}
                     for n, value in enumerate(alternatives_of(dec), 1)),
                   {"id": "rejeter", "label": "Rejeter"}]
        if not fold(dec["proposition"]).startswith(("aucune", "a fournir")):
            options[0]["recommended"] = True
    # Les valeurs des alternatives sont sur les boutons : la description ne les répète pas.
    parts = [f"Proposition : {plain(dec['proposition'])}"]
    parts += [f"{label} : {plain(dec[key])}" for key, label in (("justification", "Justification"),
                                                              ("compromis", "Compromis")) if dec.get(key)]
    return {"id": dec["id"], "type": "single", "title": card_title(dec),
            "description": ". ".join(p.rstrip(".") for p in parts), "options": options}


def is_card(path: Path) -> bool:
    """Carte écrite par ce script : seules celles-là sont supprimées."""
    try:
        questions = json.loads(path.read_text(encoding="utf-8"))["questions"]
        return bool(questions) and all(re.fullmatch(r"D\d+", q["id"]) for q in questions)
    except (OSError, ValueError, KeyError, TypeError):
        return False


def write_cards(path: Path, decisions: list[dict]) -> None:
    def target(n: int) -> Path:
        return path if n == 1 else path.with_name(f"{path.stem}-{n}{path.suffix}")

    count = 0
    for i in range(0, len(decisions), CARD_SIZE):
        count += 1
        card = {"questions": [question(d) for d in decisions[i:i + CARD_SIZE]]}
        target(count).write_text(json.dumps(card, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # Cartes d'un rendu précédent : supprimées pour ne pas être posées.
    n = count + 1
    while is_card(target(n)):
        target(n).unlink()
        n += 1


def message(args, rows: list[dict], reg: dict, phase: str) -> str:
    summary, sensors, blockers, livrables, decisions, suite = [], [], [], [], [], []
    deduits, vaults, actions = [], [], []
    for n, row in enumerate(rows, 1):
        kind = row["type"]
        if kind in BLOCK_GATES and args.gate not in BLOCK_GATES[kind]:
            raise GateError(f"ligne {n} : `{kind}` non admis au gate `{args.gate}` "
                            f"(admis : {', '.join(sorted(BLOCK_GATES[kind]))})")
        if kind == "resume":
            summary.append(need(row, n, "text")[0])
        elif kind == "sensor":
            sensor, decl, artefact, verdict, detail = need(row, n, "sensor", "declenchement", "artefact", "verdict", "detail")
            if verdict not in VERDICTS:
                raise GateError(f"ligne {n} : verdict inconnu (attendu : {', '.join(VERDICTS)})")
            sensors.append(f"| `{cell(sensor)}` | `{cell(decl)}` | {cell(artefact)} | {VERDICTS[verdict]} | {cell(detail)} |")
        elif kind == "blocage":
            if row.get("cle"):
                cle, motif = need(row, n, "cle", "motif")
                if motif not in VAULT_MOTIFS:
                    raise GateError(f"ligne {n} : motif Vault inconnu (attendu : {', '.join(sorted(VAULT_MOTIFS))})")
                blockers.append(f"⛔ {cle} — {motif}")
            else:
                blockers.append(need(row, n, "text")[0])
        elif kind == "livrable":
            livrables.append(f"`{need(row, n, 'path')[0]}`")
        elif kind == "decision":
            decisions.append(register_decision(reg, row, n, args.gate))
        elif kind == "deduit":
            nom, valeur, source = need(row, n, "parametre", "valeur", "source")
            if args.gate == LIGHT_GATE and fold(nom).strip() not in QUOI_PARAMS:
                raise GateError(f"ligne {n} : paramètre `{nom}` hors QUOI, non admis au gate léger "
                                f"(admis : {', '.join(sorted(QUOI_PARAMS))})")
            deduits.append(f"| {cell(nom)} | {cell(valeur)} | {cell(source)} |")
        elif kind == "vault":
            montage, cle, categorie, etat = need(row, n, "montage", "cle", "categorie", "etat")
            vaults.append(f"| `{cell(montage)}` | `{cell(cle)}` | {cell(categorie)} | {cell(row.get('proposition') or '—')} | "
                          f"{cell(etat)} | {cell(row.get('besoin') or '—')} |")
        elif kind == "action":
            actions.append(need(row, n, "text")[0])
        elif kind == "suite":
            suite.append(need(row, n, "text")[0])
        else:
            raise GateError(f"ligne {n} : type inconnu `{kind}`")
    if not decisions and not blockers:
        raise GateError("aucune décision ni point bloquant : pas de gate à présenter (gate non posté : ni message ni notification)")
    if args.gate == "parametres":
        late = False
        for d in decisions:
            if d["signature"] not in QUOI_SIGNATURES:
                late = True
            elif late:
                raise GateError(f"décision de QUOI `{d['signature']}` après une décision de COMMENT : "
                                "les éléments déduits de l'Idéation ouvrent le message")

    if args.card:
        write_cards(Path(args.card), decisions)
    out = ["## Résumé", ""]
    out += [f"- {s}" for s in summary]
    out.append(f"- Service `{args.stack}` · phase {phase} · gate `{args.gate_type}`")
    if sensors:
        out += ["", "## Sensors", "", "| Sensor | Déclenchement | Artefact | Verdict | Détail |", "| --- | --- | --- | --- | --- |", *sensors]
    if blockers:
        out += ["", "## Points bloquants", ""] + [f"- {b}" for b in blockers]
    if decisions:
        out += ["", "## Décisions à prendre", ""]
        if livrables:
            out += ["### Livrables à relire", ""] + [f"- {x}" for x in livrables] + [""]
        if args.card:
            out += ["Répondre par la carte de question.", "", "| # | Contexte | Impact |", "| --- | --- | --- |"]
            out += [f"| {d['id']} | {cell(d['contexte'])} | {cell(d['impact'] or '—')} |" for d in decisions]
        else:
            out += ["| # | Contexte | Proposition par défaut | Alternatives | Impact | Réponse attendue |", "| --- | --- | --- | --- | --- | --- |"]
        expected = "Accepter / Rejeter" if args.gate == ACTIONS_GATE else "Accepter / Corriger : <valeur> / Rejeter"
        for d in [] if args.card else decisions:
            proposed = " — ".join(x for x in (d["proposition"], d.get("justification")) if x)
            legacy = d["alternatives"] if isinstance(d["alternatives"], str) else ""  # registre antérieur
            others = " — ".join(x for x in (" ; ".join(alternatives_of(d)) or legacy, d.get("compromis")) if x)
            out.append(f"| {d['id']} | {cell(d['contexte'])} | {cell(proposed)} | {cell(others or '—')} | "
                       f"{cell(d['impact'] or '—')} | {expected} |")
    if deduits:
        out += ["", "## Paramètres déduits", "", "| Paramètre | Valeur | Source |", "| --- | --- | --- |", *deduits]
    if vaults:
        out += ["", "## Valeurs Vault", "", "| Montage | Clé | Catégorie | Proposition | État | Besoin |",
                "| --- | --- | --- | --- | --- | --- |", *vaults]
    if actions:
        out += ["", "## Actions humaines à réaliser", ""] + [f"- {a}" for a in actions]
    if suite:
        out += ["", *[f"Après la réponse : {s}" for s in suite]]
    action = GATES[args.gate][1]
    out += ["", f"{args.mention} {action}."]
    return "\n".join(out) + "\n"


def cmd_render(args) -> int:
    phase, _ = GATES[args.gate]
    phase = phase or args.phase
    if not phase:
        raise GateError("--phase requis pour le gate `blocage`")
    if args.part == "message" and not args.mention:
        raise GateError("--mention requise (mention de l'humain, résolue selon la plateforme)")
    gate_type = args.gate_type or ("light" if args.gate == LIGHT_GATE else "granular")
    if (gate_type == "light") != (args.gate == LIGHT_GATE):
        raise GateError(f"type `light` réservé au gate `{LIGHT_GATE}` (QUOI), et ce gate est toujours `light`")
    args.gate_type = gate_type
    directory = Path(args.dir)
    reg = load_registry(directory)
    rows = read_rows(read_input(args.input))
    if args.part == "notification":
        if not has_gate(rows):
            raise GateError("aucune décision ni point bloquant : gate non posté, aucune notification")
        sys.stdout.write(notification(args.gate, args.stack, phase, args.prenom, args.link))
        return 0
    text = message(args, rows, reg, phase)
    save_registry(directory, reg)
    sys.stdout.write(text)
    return 0


# --------------------------------------------------------------------------- #
# parse
# --------------------------------------------------------------------------- #


def fold(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(c) != "Mn")


def verb_of(word: str) -> str | None:
    """Verbe reconnu, fautes de frappe légères comprises ; sinon None."""
    w = fold(word).strip(".,:;!()")
    if w in VERBS:
        return VERBS[w]
    if len(w) < 4:
        return None
    close = difflib.get_close_matches(w, [k for k in VERBS if k.isalpha()], n=1, cutoff=0.75)
    return VERBS[close[0]] if close else None


_IDS = re.compile(r"(?i)^(D\d+(?:\s*(?:,|/|&|et)\s*D\d+)*)\s*(.*)$", re.S)
_SPLIT = re.compile(r"\s*[;\n,]\s*(?=D\d+\b)", re.I)
_SAUF = re.compile(r"(?is)^\s*(\S+)\s+(?:sauf|except\w*)\b(.*)$")


def split_value(rest: str) -> tuple[str | None, str]:
    """`Corriger : x` -> (verbe, valeur). Verbe absent -> (None, texte)."""
    rest = rest.strip()
    m = re.match(r"(\S+)\s*(.*)$", rest, re.S)
    if not m:
        return None, ""
    verb = verb_of(m.group(1))
    if verb is None:
        return None, rest
    value = re.sub(r"^[:\-=]\s*", "", m.group(2).strip()).strip()
    if value.startswith("(") and value.endswith(")"):
        value = value[1:-1].strip()
    return verb, value.strip("\"'« »")


def parse_items(text: str) -> tuple[list[dict], list[str]]:
    """Découpe en items {ids, verbe, valeur}. Retourne (items, questions)."""
    items: list[dict] = []
    questions: list[str] = []
    carry: list[str] = []
    if not re.search(r"(?i)\bD\d+\b", text):
        return items, questions
    parts = _SPLIT.split(text.strip())
    first = parts[0] if parts else ""
    if not re.match(r"(?i)^D\d+\b", first):
        # texte avant le premier identifiant : tolérer le bruit, refuser un verbe orphelin
        head = re.match(r"(?i)^(.*?)(?=\bD\d+\b)", first, re.S)
        prefix = head.group(1) if head else first
        if any(verb_of(w) for w in re.findall(r"[^\s,;:]+", prefix)):
            questions.append("Écrire « D<n> Accepter / Corriger : <valeur> / Rejeter » : le verbe doit suivre l'identifiant.")
            return items, questions
        parts[0] = first[len(prefix):]
        if not parts[0]:
            parts = parts[1:]
    for part in parts:
        m = _IDS.match(part.strip())
        if not m:
            continue
        ids = [i.upper() for i in re.findall(r"(?i)D\d+", m.group(1))]
        verb, value = split_value(m.group(2))
        if verb is None and not m.group(2).strip():
            carry += ids
            continue
        if verb is None:
            questions.append(f"{', '.join(carry + ids)} : réponse non reconnue (Accepter, Corriger : <valeur> ou Rejeter).")
            carry = []
            continue
        items.append({"ids": carry + ids, "verbe": verb, "valeur": value})
        carry = []
    if carry:
        questions.append(f"{', '.join(carry)} : réponse manquante (Accepter, Corriger : <valeur> ou Rejeter).")
    return items, questions


# Réponse d'une question à choix : titre de la question, puis `- libellé (`option`)`,
# `- Other: texte` ou `- Not answered`. Lecture stricte : un doute n'écrit rien.
_CARD_HEAD = re.compile(r"(?i)^\s*answered the question\s*:")
_CARD_OTHER = re.compile(r"(?i)^- other\s*:\s*(.*)$")
_CARD_EXTRA = re.compile(r"(?im)^\s*(?:additional note|annotations)\s*:")
_CARD_UNCLEAR = {"non", "no", "nok", "refus", "refuse", "oui", "ok"}


def free_answer(text: str) -> tuple[str | None, str]:
    """Texte libre -> (verbe, valeur). Verbe exact seulement ; (None, texte) si douteux."""
    if fold(text) in VERBS:
        return VERBS[fold(text)], ""
    words = text.split()
    if not words:
        return None, text
    first = fold(words[0]).strip(".,:;!()")
    if first in VERBS and VERBS[first] != "accepter":
        return split_value(text)
    close = verb_of(words[0])
    if first in {"non", "refus"} or (len(words) == 1 and (first in _CARD_UNCLEAR or close)) or close == "rejeter":
        if first not in VERBS:
            return None, text
    return "corriger", text


def card_choices(dec: dict) -> dict[str, tuple[str, str]]:
    """Lignes de choix admises pour une décision -> (verbe, valeur)."""
    alternatives = alternatives_of(dec)
    # `Corriger` seul : carte posée avant les options nommées.
    choices = {"- Corriger (`corriger`)": ("corriger", "")}
    for option in question(dec)["options"]:
        verb, _, rank = option["id"].partition("-")
        choices[f"- {option['label']} (`{option['id']}`)"] = (verb, alternatives[int(rank) - 1] if rank else "")
    return choices


def parse_card(text: str, pend: dict) -> tuple[list[dict], list[str]]:
    """Réponse de carte -> items {ids, verbe, valeur}.

    Une note ou une annotation jointe peut contredire n'importe quel choix : rien n'est retenu.
    """
    body = _CARD_HEAD.sub("", text, count=1)
    extra = _CARD_EXTRA.search(body)
    if extra:
        note = " ".join(body[extra.start():].split())
        return [], [f"Réponse accompagnée d'une note, rien n'est enregistré : la traiter avec l'humain "
                    f"puis reposer la carte. {note}"]
    titles = {card_title(d): ident for ident, d in pend.items()}
    blocks: dict[str, list[str]] = {}
    doubts: dict[str, str] = {}
    questions: list[str] = []
    ident = None
    for line in body.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped in titles:
            ident = titles[stripped]
            if ident in blocks:
                doubts[ident] = "question répétée"
            blocks.setdefault(ident, [])
        elif ident is None:
            questions.append(f"Ligne hors d'une question en attente, ignorée : {stripped}")
        else:
            blocks[ident].append(stripped)
    items: list[dict] = []
    for ident, lines in blocks.items():
        head = lines[0] if lines else ""
        option = card_choices(pend[ident]).get(head)
        rest = lines[1:]
        verb, value = None, ""
        if head.lower() == "- not answered" and not rest:
            continue
        if option:
            verb, value = option
            other = _CARD_OTHER.match(rest[0]) if rest else None
            if head.endswith("(`corriger`)") and other:  # choix `Corriger`, puis valeur écrite à part
                value = " ".join([other.group(1), *rest[1:]]).strip()
            elif rest:
                verb = None
        else:
            other = _CARD_OTHER.match(head)
            if other:
                verb, value = free_answer(" ".join([other.group(1), *rest]).strip())
        if verb is None or ident in doubts:
            doubts.setdefault(ident, " ".join(lines) or "réponse absente")
        else:
            items.append({"ids": [ident], "verbe": verb, "valeur": value})
    questions += [f"{i} : réponse ambiguë, rien n'est enregistré ({why})." for i, why in doubts.items()]
    if not blocks and not questions:
        questions.append("Aucune réponse reconnue dans la carte.")
    return items, questions


def interpret(text: str, reg: dict) -> dict:
    pend = {d["id"]: d for d in pending(reg)}
    questions: list[str] = []
    answers: dict[str, dict] = {}
    contested: set[str] = set()

    def record(ident: str, verb: str, value: str) -> None:
        if ident not in pend:
            known = find(reg, ident)
            why = "inconnu" if known is None else f"pas en attente (statut {known['statut']})"
            questions.append(f"{ident} : identifiant {why}. En attente : {', '.join(pend) or 'aucun'}.")
            return
        if ident in contested:
            return
        value = "" if verb == "accepter" else value  # Accepter : le texte libre n'est pas une valeur
        if ident in answers and (answers[ident]["reponse"], answers[ident]["valeur"]) != (verb, value):
            questions.append(f"{ident} : réponses contradictoires, laquelle retenir ?")
            del answers[ident]
            contested.add(ident)
            return
        if verb == "corriger" and not value:
            questions.append(f"{ident} : Corriger sans valeur, quelle valeur retenir ?")
            return
        answers[ident] = {"id": ident, "reponse": verb, "valeur": value}

    sauf = _SAUF.match(text)
    if _CARD_HEAD.match(text):
        items, qs = parse_card(text, pend)
        questions += qs
        for it in items:
            for ident in it["ids"]:
                record(ident, it["verbe"], it["valeur"])
    elif sauf and verb_of(sauf.group(1)) == "accepter":
        items, qs = parse_items(sauf.group(2))
        questions += qs
        excepted = {i for it in items for i in it["ids"]}
        if not excepted and not qs:
            questions.append("« sauf » sans identifiant : lesquelles sont à exclure ?")
        for it in items:
            for ident in it["ids"]:
                if it["verbe"] == "accepter":
                    questions.append(f"{ident} : « sauf » et Accepter se contredisent.")
                else:
                    record(ident, it["verbe"], it["valeur"])
        if excepted and not questions:
            for ident in pend:
                if (ident not in excepted and pend[ident].get("gate") != ACTIONS_GATE
                        and pend[ident].get("signature") not in OWN_ANSWER_SIGNATURES):
                    answers[ident] = {"id": ident, "reponse": "accepter", "valeur": ""}
    else:
        items, qs = parse_items(text)
        questions += qs
        if not items and not qs:
            verb, value = split_value(text)
            if verb and len(pend) == 1:
                record(next(iter(pend)), verb, value)
            elif verb:
                questions.append("Une réponse globale n'est pas acceptée : répondre par identifiant (D<n> Accepter / Corriger : … / Rejeter).")
            else:
                questions.append("Aucune réponse reconnue : écrire « D<n> Accepter / Corriger : <valeur> / Rejeter ».")
        for it in items:
            for ident in it["ids"]:
                record(ident, it["verbe"], it["valeur"])

    remaining = [i for i in pend if i not in answers]
    if questions:
        status = "clarification"
    elif remaining:
        status = "partiel"
    else:
        status = "ok"
    return {"statut": status, "reponses": list(answers.values()), "en_attente": remaining, "questions": questions}


def status_after(dec: dict, answer: dict) -> str:
    if answer["reponse"] == "accepter":
        return VALIDATED
    if dec.get("gate") == ACTIONS_GATE:  # « pas encore fait » : l'action est reposée
        return TO_REPRESENT
    if answer["reponse"] == "rejeter":
        return REJECTED
    listed = {fold(a) for a in alternatives_of(dec)}
    return VALIDATED if fold(plain(answer["valeur"])) in listed else TO_REPRESENT


def apply_answers(reg: dict, answers: list[dict]) -> None:
    stamp = now()
    for a in answers:
        dec = find(reg, a["id"])
        entry = {"reponse": a["reponse"], "valeur": a["valeur"], "le": stamp}
        dec["historique"].append(entry)
        dec["statut"] = status_after(dec, a)


def candidates(reg: dict, answers: list[dict]) -> list[str]:
    stamp = now()
    return [candidate_line(find(reg, a["id"]), a, stamp, looks_secret) for a in answers
            if a["reponse"] != "accepter" and find(reg, a["id"]).get("gate") != ACTIONS_GATE]


def cmd_parse(args) -> int:
    directory = Path(args.dir)
    reg = load_registry(directory)
    text = read_input(args.input)
    refuse_secret(text, "la réponse")
    result = interpret(text, reg)
    # Seules les réponses sans ambiguïté figurent dans `reponses` : elles sont enregistrées.
    result["candidats"] = candidates(reg, result["reponses"])
    if result["reponses"] and not args.dry_run:
        apply_answers(reg, result["reponses"])
        save_registry(directory, reg)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["statut"] == "ok" else 3


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #


def read_input(path: str | None) -> str:
    return Path(path).read_text(encoding="utf-8") if path else sys.stdin.read()


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Messages de gate et registre de décisions (Homelab).")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render", help="lignes JSON -> message de gate ou consigne de notification")
    r.add_argument("--dir", required=True, help=".a-valider/<id-tâche>/<stack>")
    r.add_argument("--gate", required=True, choices=sorted(GATES))
    r.add_argument("--stack", required=True)
    r.add_argument("--phase", default="", help="requis pour `blocage`")
    r.add_argument("--gate-type", default="", choices=["", "light", "granular", "explicit"],
                   help="`light` : gate `proposition-initiale` seulement (défaut selon le gate)")
    r.add_argument("--prenom", default="")
    r.add_argument("--mention", default="", help="mention de l'humain, résolue selon la plateforme")
    r.add_argument("--link", default="")
    r.add_argument("--part", default="message", choices=["message", "notification"])
    r.add_argument("--input")
    r.add_argument("--card", help="fichier de la question à choix à écrire")
    r.set_defaults(func=cmd_render)
    q = sub.add_parser("parse", help="réponse humaine -> JSON structuré + registre")
    q.add_argument("--dir", required=True)
    q.add_argument("--input")
    q.add_argument("--dry-run", action="store_true", help="n'écrit pas le registre")
    q.set_defaults(func=cmd_parse)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except GateError as exc:
        print(f"ERREUR {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
