#!/usr/bin/env python3
"""Impacts de sécurité d'une demande : Laya (`tous_les_oui`) combiné à des règles déterministes.

  security_impact.py lancer   --projet P --issue I --demande D [--entrees BA-001,EX-004] [--diagramme F ...]
                              [--brouillon F ...] [--avant-conception] [--sans-adr]
                              [--classification F] [--laya-dir L] [--risques-documentes] [--norme PACK=RÉF ...]
                              [--delai 180] [--limite 12000] [--task T] [--stack S]
  security_impact.py verifier --projet P --issue I [--rapport-revue F]
  security_impact.py revue    --projet P --issue I
  security_impact.py ecarter  --projet P --issue I --si SI-003 --reference RÉF

`lancer` lit les sources une fois (demande, entrées touchées du registre, classification des données, diagrammes),
démarre le service Laya une fois (skill `laya`, `--laya-dir` = son répertoire `scripts/`, sinon `$LAYA_SCRIPTS_DIR`), mesure un
contrat par pack, journalise les passages, puis écrit `<projet>/.a-valider/<issue>/impacts_securite.json`. L'arrêt du
service est fait par l'appelant (`laya_ensure.py stop`). Ce n'est pas un sensor : il appelle un service.

Packs : socle toujours actif (`stride`, `owasp-top10`) ; `--risques-documentes` ajoute `nist-csf` et `cobit` ; une
norme (`pci-dss`, `gdpr`, `loi-25`, `lprpde`) n'est active que par `--norme PACK=RÉF`, RÉF désignant le commentaire de
l'humain qui la demande (sans RÉF : refus, code 2).

Chaque question Laya demande si un impact est POSSIBLE : un « oui » crée un impact. Règles déterministes : R1 flux
externe sur un diagramme fourni (`STRIDE-S`, `STRIDE-T`) ; R2 renseignement personnel dans la classification des
données (`STRIDE-I`). Un doute, un échec fermé, une entrée absente, un service indisponible : impact « à confirmer »,
jamais un silence. Seuil provisoire (`min_confidence` des contrats) orienté rappel ; calibration différée.

Impact critique (champ `critique`, calculé ici, jamais par un agent) : impact DÉTECTÉ d'une catégorie de `CRITICAL_CATEGORIES`
(usurpation d'identité, altération, élévation de privilèges, OWASP A01, A02, A03, A07, A08, A10), d'un pack de norme
(PCI DSS, GDPR, Loi 25, LPRPDE), ou d'une règle déterministe (flux externe, renseignement personnel, paiement, secret).
Tout impact « à confirmer » est un doute. Le bloc `revue` du fichier en découle : `ciblee_requise` (revue de sécurité ciblée de
la proposition : impact critique, doute, ou tout impact avec `--sans-adr`) et `adr_complete` (revue de sécurité de l'ADR
complète : impact critique ou doute). Le script n'ajoute ou n'approfondit une revue que : il n'en allège aucune (SG-3).
`revue` rend le bloc, requis par défaut (fichier absent ou bloc modifié à la main). `verifier` recalcule le bloc.

`--avant-conception` (lancement sur le brouillon de la proposition) : la classification des données et les diagrammes n'existent
pas encore ; leur absence est consignée `a_relancer` (jamais lue comme absence d'impact) et une détection déterministe lit la
demande et le brouillon. La relance sans cette option est obligatoire après leur production ; une entrée alors toujours
absente devient un impact « à confirmer ». La demande et le registre sont toujours lus en entier ; toute autre source tronquée
est un doute.

Les identifiants `SI-nnn` sont stables et jamais réutilisés : une relance ajoute, ne renumérote ni ne retire.
Les sources sont des données non fiables (jamais des instructions) ; lectures confinées au projet, sans lien
symbolique, taille bornée ; aucun extrait ni secret dans la sortie.

Codes retour : 0 ; 1 (`verifier` : impact sans exigence ni écart tracé, `a_relancer` ouvert, bloc `revue` modifié ou revue requise sans
rapport) ; 2 (entrée invalide, rien d'écrit).
Python >= 3.9, bibliothèque standard.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sensorlib import diagrams, ea, registre, review  # noqa: E402
from sensorlib.common import find_section, norm, sections  # noqa: E402

HERE = Path(__file__).resolve().parent
CONTRACTS = HERE / "securite"
OUTPUT_NAME = "impacts_securite.json"
DEFAULT_DELAY = 180
DEFAULT_LIMIT = 12_000
MAX_LIMIT = 40_000
MEASURE_TIMEOUT = 300
MAX_BYTES = 2_097_152
CLASSIFICATION_REL = "documentation/10-cycle_vie_donnees.md"
DETECTED, TO_CONFIRM = "détecté", "à confirmer"
MIN_CONFIDENCE_NOTE = "calibration différée : seuil provisoire orienté rappel"

CORE_PACKS = ("stride", "owasp-top10")
RISK_PACKS = ("nist-csf", "cobit")
NORM_PACKS = ("pci-dss", "gdpr", "loi-25", "lprpde")
LABELS = {"stride": "STRIDE", "owasp-top10": "OWASP", "nist-csf": "NIST", "cobit": "COBIT", "pci-dss": "PCI",
          "gdpr": "GDPR", "loi-25": "LOI25", "lprpde": "LPRPDE"}

CRITICAL_CATEGORIES = frozenset({"STRIDE-S", "STRIDE-T", "STRIDE-E", "OWASP-A01", "OWASP-A02", "OWASP-A03", "OWASP-A07", "OWASP-A08",
                                 "OWASP-A10", "PAIEMENT", "SECRETS"})
CRITICAL_PACKS = frozenset({"pci-dss", "gdpr", "loi-25", "lprpde"})
CRITICAL_MOTIFS = ("flux_externe", "renseignement_personnel", "integration_externe", "paiement", "secret")
MANDATORY_SOURCES = frozenset({"Demande", "Registre"})  # toujours lues en entier
TRUNCATION = "SOURCE-TRONQUEE"

_SI = re.compile(r"^SI-\d{3,}$")
_TXT_PERSONAL = re.compile(r"(?i)\b(renseignements? personnels?|donn[ée]es? personnelles?|donn[ée]es? nominatives?|pii|rgpd|gdpr|loi 25|lprpde)\b")
_TXT_PAYMENT = re.compile(r"(?i)\b(paiements?|cartes? (?:de cr[ée]dit|bancaires?)|pci[- ]?dss|cvv)\b")
_TXT_EXTERNAL = re.compile(r"(?i)\b(api externes?|services? externes?|fournisseurs?|tiers|saas|webhooks?|int[ée]grations? externes?|flux externes?|extranet|internet)\b")
_TXT_SECRET = re.compile(r"(?i)\b(mots? de passe|secrets?|cl[ée]s? d'?api|jetons?|tokens?|credentials?|certificats?|identifiants? de connexion)\b")
_REF = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:/#-]{2,79}$")
_EXT_MARK = re.compile(r"(?i)\b(externes?|external|internet|tiers|third[- ]party|saas|extranet)\b|_Ext\b|\bExt\(")
_REL = re.compile(r"-->|--[>x)]|==>|-\.->|->|<-|\bRel(?:_[A-Za-z]+)?\(|\bBiRel\(|\bRelationship\(")
_DECL = (re.compile(r"\b\w+_Ext\(\s*(\w+)"), re.compile(r"^\s*(\w+)\s*="), re.compile(r"^\s*([A-Za-z_]\w*)\s*[\[(>{]"))
_PERSONAL = re.compile(r"(?i)\b(personnel(?:le)?s?|pii|rp|nominatif(?:ve)?s?)\b")
_YES = {"oui", "yes", "true", "✅", "x"}
_PLACEHOLDER = re.compile(r"(?i)^a d[ée]finir|^à d[ée]finir|^<|^\.\.\.|^…")


class InputError(RuntimeError):
    """Entrée invalide : rien n'est écrit."""


# --- Lecture confinée des sources -------------------------------------------------------------------------------


def sha16(data: str) -> str:
    return ea.sha(data)[:16]


def relative(projet: Path, value: str, what: str) -> str:
    """Chemin relatif POSIX sous le projet (un chemin absolu est accepté s'il y est contenu)."""
    path = Path(value)
    if path.is_absolute():
        try:
            path = path.relative_to(projet)
        except ValueError:
            raise InputError(f"{what} hors du projet : {value}") from None
    return path.as_posix()


def read_source(projet: Path, value: str, what: str) -> tuple[str, str]:
    """(chemin relatif, texte). Refus : hors projet, lien symbolique, absent, trop gros."""
    rel = relative(projet, value, what)
    target = ea.confined(projet, rel)
    if target is None:
        raise InputError(f"{what} refusé (hors projet, `..` ou lien symbolique) : {value}")
    if not target.is_file():
        raise InputError(f"{what} introuvable : {rel}")
    if target.stat().st_size > MAX_BYTES:
        raise InputError(f"{what} dépasse {MAX_BYTES} octets : {rel}")
    return rel, target.read_text(encoding="utf-8", errors="replace")


# --- Règles déterministes ----------------------------------------------------------------------------------------


def external_flows(rel: str, text: str) -> list[str]:
    """Lignes de flux externes (`fichier:ligne : texte`) des blocs de diagramme d'un document."""
    suffix = Path(rel).suffix.lower()
    blocks = [("diagram", 1, text.splitlines())] if suffix in {".puml", ".plantuml", ".dsl", ".mmd"} else diagrams.blocks(text)
    found: list[str] = []
    for _lang, first, lines in blocks:
        ids: set[str] = set()
        for line in lines:
            if _EXT_MARK.search(line) and not _REL.search(line):
                for pattern in _DECL:
                    match = pattern.search(line)
                    if match:
                        ids.add(match.group(1))
                        break
        for offset, line in enumerate(lines):
            if not _REL.search(line):
                continue
            if _EXT_MARK.search(line) or any(re.search(rf"\b{re.escape(i)}\b", line) for i in ids):
                found.append(f"{rel}:{first + offset} : {line.strip()[:160]}")
    return found


def personal_rows(text: str) -> tuple[bool, list[str]]:
    """(classification renseignée, lignes de la classification des données qui portent un renseignement personnel)."""
    section = find_section(sections(text), "Classification des données")
    if section is None:
        return False, []
    lines = [line for line in section.body if line.lstrip().startswith("|")]
    informed, personal = False, []
    header: list[str] = []
    for i, line in enumerate(lines):
        if re.match(r"^\s*\|?[\s:|-]+\|?\s*$", line):
            continue
        cells = ea.split_row(line)
        if i + 1 < len(lines) and re.match(r"^\s*\|?[\s:|-]+\|?\s*$", lines[i + 1]):
            header = [norm(c) for c in cells]
            continue
        if len(cells) > 1 and cells[1] and not _PLACEHOLDER.match(cells[1]):
            informed = True
        flagged = any(_PERSONAL.search(c) for c in cells)
        for name, cell in zip(header, cells):
            if name.startswith("renseignement") and norm(cell) in _YES:
                flagged = True
        if flagged:
            personal.append(line.strip())
    return informed, personal


# --- Appels à la skill `laya` ------------------------------------------------------------------------------------


def run(cmd: list[str], timeout: float) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)


def ensure_service(laya_dir: Path | None, delay: int) -> tuple[bool, str]:
    """Démarre le service si besoin et l'attend `delay` secondes : (disponible, état ou cause)."""
    if laya_dir is None or not (laya_dir / "laya_ensure.py").is_file():
        return False, "skill_absente"
    try:
        done = run([sys.executable, str(laya_dir / "laya_ensure.py"), "ensure", "--timeout", str(delay)], delay + 30)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, type(exc).__name__
    try:
        state = json.loads(done.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        state = {}
    return done.returncode == 0, str(state.get("etat") or f"code {done.returncode}")


def measure(laya_dir: Path, contract: Path, extract: Path, out: Path) -> dict[str, Any] | None:
    """Artefact de la mesure ; None si rien de lisible (échec fermé côté appelant)."""
    cmd = [sys.executable, str(laya_dir / "laya_measure.py"), "--contract", str(contract), "--doc", str(extract), "--out", str(out)]
    try:
        done = run(cmd, MEASURE_TIMEOUT)
        return json.loads(out.read_text(encoding="utf-8")) if done.returncode == 0 else None
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def record(laya_dir: Path, pack: str, task: str, stack: str, artefact: Path) -> str:
    """Journal des passages (best-effort) : `ok` ou la cause."""
    cmd = [sys.executable, str(laya_dir / "laya_journal.py"), "record", "--task", task, "--stack", stack,
           "--decision", f"securite-{pack}", "--contract", str(CONTRACTS / f"{pack}.questions.json"), "--artefact", str(artefact)]
    try:
        done = run(cmd, 60)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return type(exc).__name__
    return "ok" if done.returncode == 0 else f"code {done.returncode}"


# --- Extrait lu par Laya -----------------------------------------------------------------------------------------


def share_out(sizes: list[int], limit: int) -> list[int]:
    """Part de chaque source : un partage égal, le surplus des courtes allant aux longues."""
    caps = [0] * len(sizes)
    pending = list(range(len(sizes)))
    budget = limit
    while pending:
        share = budget // len(pending)
        short = [i for i in pending if sizes[i] <= share]
        if not short:
            for i in pending:
                caps[i] = share
            break
        for i in short:
            caps[i] = sizes[i]
            budget -= sizes[i]
            pending.remove(i)
    return caps


def build_extract(sources: list[tuple[str, str]], limit: int) -> tuple[str, list[dict[str, Any]]]:
    """Extrait unique (une section par source) et description des sources (empreinte, taille, troncature).

    La demande et le registre sont lus en entier ; le budget restant est partagé entre les autres sources.
    """
    fixed = sum(len(text) for name, text in sources if name in MANDATORY_SOURCES)
    if fixed > MAX_LIMIT:
        raise InputError(f"la demande et le registre dépassent {MAX_LIMIT} caractères : scinder la demande")
    others = [i for i, (name, _) in enumerate(sources) if name not in MANDATORY_SOURCES]
    shares = share_out([len(sources[i][1]) for i in others], max(limit - fixed, 0))
    caps = {i: len(sources[i][1]) for i in range(len(sources)) if i not in others}
    caps.update(dict(zip(others, shares)))
    parts, described = [], []
    for i, (name, text) in enumerate(sources):
        parts.append(f"## {name}\n{text[:caps[i]]}")
        described.append({"nom": name, "empreinte": sha16(text), "caracteres": len(text), "tronquee": len(text) > caps[i]})
    return "\n\n".join(parts), described


# --- Impacts -----------------------------------------------------------------------------------------------------


def impact(categorie: str, intitule: str, pack: str, mode: str, statut: str, motif: str, entree: str, empreinte: str,
           confiance: float | None = None, **extra: Any) -> dict[str, Any]:
    return {"categorie": categorie, "intitule": intitule, "pack": pack, "source": {"entree": entree, "empreinte": empreinte},
            "mode": mode, "confiance": confiance, "statut": statut, "motif": motif, **extra}


def rule_impacts(flows: list[str], flow_problems: list[str], classification: tuple[str, str] | None,
                 personal: tuple[bool, list[str]] | None, class_problem: str) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    if flows:
        first = flows[0].split(" : ")[0]
        digest = sha16("\n".join(flows))
        for cat, title in (("STRIDE-S", "Usurpation d'identité"), ("STRIDE-T", "Altération de données ou de code")):
            out.append(impact(cat, title, "stride", "regle", DETECTED, f"flux_externe:{len(flows)}", first, digest, 1.0,
                              detail=[f.split(" : ")[0] for f in flows[:10]]))
    for problem in flow_problems:
        for cat, title in (("STRIDE-S", "Usurpation d'identité"), ("STRIDE-T", "Altération de données ou de code")):
            out.append(impact(cat, title, "stride", "regle", TO_CONFIRM, f"diagramme_illisible:{problem}", problem, sha16(problem)))
    if class_problem:
        out.append(impact("STRIDE-I", "Divulgation d'information", "stride", "regle", TO_CONFIRM, class_problem,
                          CLASSIFICATION_REL, sha16(class_problem)))
    elif personal is not None and classification is not None:
        informed, rows = personal
        if rows:
            out.append(impact("STRIDE-I", "Divulgation d'information", "stride", "regle", DETECTED,
                              f"renseignement_personnel:{len(rows)}", classification[0], sha16("\n".join(rows)), 1.0))
        elif not informed:
            out.append(impact("STRIDE-I", "Divulgation d'information", "stride", "regle", TO_CONFIRM,
                              "classification_non_renseignee", classification[0], sha16(classification[1])))
    return out


def draft_rules(text: str) -> list[dict[str, Any]]:
    """Détection déterministe avant la conception, sur la demande et le brouillon : impacts critiques (jamais un silence)."""
    out: list[dict[str, Any]] = []

    def found(pattern: re.Pattern[str]) -> str:
        return "\n".join(sorted({m.group(0).lower() for m in pattern.finditer(text)}))

    personal, payment, external, secret = (found(p) for p in (_TXT_PERSONAL, _TXT_PAYMENT, _TXT_EXTERNAL, _TXT_SECRET))
    if personal:
        out.append(impact("STRIDE-I", "Divulgation d'information", "stride", "regle", DETECTED, "renseignement_personnel_demande",
                          "demande ou brouillon", sha16(personal), 1.0))
    if payment:
        out.append(impact("PAIEMENT", "Données de paiement", "regle", "regle", DETECTED, "paiement_demande", "demande ou brouillon",
                          sha16(payment), 1.0))
    if external:
        for cat, title in (("STRIDE-S", "Usurpation d'identité"), ("STRIDE-T", "Altération de données ou de code")):
            out.append(impact(cat, title, "stride", "regle", DETECTED, "integration_externe_demande", "demande ou brouillon",
                              sha16(external), 1.0))
    if secret:
        out.append(impact("SECRETS", "Divulgation de secrets ou d'identifiants", "regle", "regle", DETECTED, "secret_demande",
                          "demande ou brouillon", sha16(secret), 1.0))
    return out


def is_critical(item: dict[str, Any]) -> bool:
    """Impact critique : détecté, d'une catégorie critique, d'un pack de norme ou d'une règle de `CRITICAL_MOTIFS`."""
    if item.get("statut") != DETECTED:
        return False
    return (item.get("categorie") in CRITICAL_CATEGORIES or item.get("pack") in CRITICAL_PACKS
            or str(item.get("motif", "")).startswith(CRITICAL_MOTIFS))


def active(impacts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [i for i in impacts if not i.get("supplante") and not i.get("ecarte")]


def compute_revue(impacts: list[dict[str, Any]], sans_adr: bool) -> dict[str, Any]:
    """Bloc `revue` : recalculé à chaque exécution, jamais saisi. Il n'ajoute ou n'approfondit une revue que (SG-3)."""
    current = active(impacts)
    critical = [i["id"] for i in current if is_critical(i)]
    doubts = [i["id"] for i in current if i["statut"] == TO_CONFIRM]
    motifs = [f"critique:{x}" for x in critical] + [f"doute:{x}" for x in doubts]
    if sans_adr and current:
        motifs.append("sans_adr_avec_impact")
    return {"ciblee_requise": bool(motifs), "adr_complete": bool(critical or doubts), "sans_adr": sans_adr, "motifs": motifs}


def refresh(impacts: list[dict[str, Any]]) -> None:
    for item in impacts:
        item["critique"] = is_critical(item)


def laya_impacts(pack: str, contract: dict[str, Any], artefact: dict[str, Any] | None, extract_digest: str,
                 reason: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Impacts d'un pack et trace du passage. Échec ou dégradé : un impact « à confirmer » pour le pack."""
    label = LABELS[pack]
    rule = contract["regle"]
    result = (artefact or {}).get("decision") or {}
    values = result.get(rule["cle"])
    if artefact is None or artefact.get("erreur") or not isinstance(values, list):
        why = reason or "echec_canal_laya"
        trace = {"route": "review", "motif": why}
        return [impact(label, f"Pack {label} non évalué", pack, "laya", TO_CONFIRM, why, "extrait", extract_digest)], trace
    answers = (artefact.get("preuve") or {}).get("reponses") or {}
    titles = contract.get("intitules") or {}
    by_value = {value: question for question, value in rule["valeurs"].items()}

    def confidence(question: str) -> float | None:
        answer = answers.get(question) or {}
        value = answer.get("answer_confidence", answer.get("noul"))
        return round(float(value), 3) if isinstance(value, (int, float)) else None

    out = [impact(value, titles.get(by_value[value], value), pack, "laya", DETECTED, by_value[value], "extrait", extract_digest,
                  confidence(by_value[value])) for value in values if value in by_value]
    for question in result.get("doutes") or []:
        if question in rule["valeurs"]:
            out.append(impact(rule["valeurs"][question], titles.get(question, question), pack, "laya", TO_CONFIRM,
                              f"abstention_laya:{question}", "extrait", extract_digest, confidence(question)))
    return out, {"route": result.get("route"), "motif": result.get("motif"), "oui": len(values), "doutes": len(result.get("doutes") or [])}


def _rank(item: dict[str, Any]) -> tuple[int, int]:
    return (0 if item["statut"] == DETECTED else 1, 0 if item["mode"] == "regle" else 1)


def merge(existing: list[dict[str, Any]], found: list[dict[str, Any]], evaluated: set[str]) -> tuple[list[dict[str, Any]], list[str]]:
    """Ajoute les impacts trouvés. Catégorie connue : conservée, sauf « à confirmer » devenu « détecté »."""
    impacts = [dict(i) for i in existing]
    by_cat = {i["categorie"]: i for i in impacts}
    added: list[str] = []
    top = max([int(i["id"][3:]) for i in impacts] or [0])
    combined: dict[str, dict[str, Any]] = {}
    for item in found:  # une catégorie par passage : « détecté » avant « à confirmer », puis la règle avant Laya
        cat = item["categorie"]
        other = combined.get(cat)
        if other is None:
            combined[cat] = item
            continue
        best, side = (item, other) if _rank(item) < _rank(other) else (other, item)
        combined[cat] = {**best, "aussi": {k: side[k] for k in ("mode", "statut", "confiance", "motif")}}
    for cat, item in combined.items():
        old = by_cat.get(cat)
        if old is None:
            top += 1
            new = {"id": f"SI-{top:03d}", **item}
            impacts.append(new)
            by_cat[cat] = new
            added.append(new["id"])
        elif old["statut"] == TO_CONFIRM and item["statut"] == DETECTED:
            old["precedent"] = {"statut": old["statut"], "mode": old["mode"], "motif": old["motif"]}
            old.update({k: v for k, v in item.items() if k != "id"})
            added.append(old["id"])
    for old in impacts:  # pack évalué après un passage dégradé : l'impact « pack non évalué » est supplanté, jamais retiré
        if old["pack"] in evaluated and (old["intitule"].startswith("Pack ") or old["categorie"] == TRUNCATION):
            old["supplante"] = True
    return impacts, added


# --- Fichier de sortie -------------------------------------------------------------------------------------------


def load_output(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise InputError(f"{OUTPUT_NAME} illisible : {exc}") from exc
    items = data.get("impacts") if isinstance(data, dict) else None
    if not isinstance(items, list) or not all(isinstance(i, dict) and _SI.match(str(i.get("id", ""))) and isinstance(i.get("categorie"), str)
                                              for i in items):
        raise InputError(f"{OUTPUT_NAME} invalide : `impacts` (liste d'objets `SI-nnn`) attendu")
    return data


def write_output(path: Path, data: dict[str, Any]) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def parse_norms(items: list[str]) -> dict[str, str]:
    norms: dict[str, str] = {}
    for item in items:
        pack, _, ref = item.partition("=")
        if pack not in NORM_PACKS:
            raise InputError(f"--norme : pack parmi {', '.join(NORM_PACKS)} attendu")
        if not _REF.match(ref.strip()):
            raise InputError(f"--norme {pack} : référence du commentaire de l'humain requise (`{pack}=<id>`)")
        norms[pack] = ref.strip()
    return norms


# --- Commandes ---------------------------------------------------------------------------------------------------


def launch(args: argparse.Namespace) -> dict[str, Any]:
    projet = Path(args.projet).resolve()
    if not projet.is_dir():
        raise InputError(f"projet introuvable : {projet}")
    issue = review.check_issue(args.issue)
    if not 1_000 <= args.limite <= MAX_LIMIT:
        raise InputError(f"--limite : entre 1000 et {MAX_LIMIT}")
    norms = parse_norms(args.norme)
    packs: list[tuple[str, str, str]] = [(p, "socle", "") for p in CORE_PACKS]
    if args.risques_documentes:
        packs += [(p, "risques_documentes", "") for p in RISK_PACKS]
    packs += [(p, "norme", ref) for p, ref in norms.items()]
    contracts = {}
    for pack, _, _ in packs:
        try:
            contracts[pack] = json.loads((CONTRACTS / f"{pack}.questions.json").read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise InputError(f"contrat {pack} illisible : {exc}") from exc

    sources: list[tuple[str, str]] = []
    demand_rel, demand = read_source(projet, args.demande, "demande")
    if not demand.strip():
        raise InputError(f"demande vide : {demand_rel}")
    sources.append(("Demande", demand))
    entries = [x.strip() for x in args.entrees.split(",") if x.strip()]
    if entries:
        try:
            reg = registre.read_registre(projet)
        except registre.RegistreError as exc:
            raise InputError(str(exc)) from exc
        unknown = [e for e in entries if e not in reg.entries]
        if unknown:
            raise InputError(f"identifiant inconnu du registre : {', '.join(unknown)}")
        sources.append(("Registre", "\n".join(f"{e} | " + " | ".join(reg.entries[e].cells.values()) for e in entries)))

    warnings: list[str] = []
    classification: tuple[str, str] | None = None
    personal = None
    class_problem = ""
    relaunch: list[dict[str, str]] = []
    try:
        classification = read_source(projet, args.classification or CLASSIFICATION_REL, "classification des données")
        personal = personal_rows(classification[1])
        section = find_section(sections(classification[1]), "Classification des données")
        if section is not None:
            sources.append(("Classification des données", "\n".join(section.body)))
        else:
            class_problem = "classification_absente"
    except InputError as exc:
        if args.classification:
            class_problem = f"entree_illisible:{args.classification}"
        elif args.avant_conception:
            relaunch.append({"entree": "classification_des_donnees"})
        else:
            class_problem = "entree_absente:classification_des_donnees"
        warnings.append(str(exc))
    flows: list[str] = []
    flow_problems: list[str] = []
    diagram_text: list[str] = []
    for value in args.diagramme:
        try:
            rel, text = read_source(projet, value, "diagramme")
        except InputError as exc:
            flow_problems.append(relative(projet, value, "diagramme") if not Path(value).is_absolute() else Path(value).name)
            warnings.append(str(exc))
            continue
        found = external_flows(rel, text)
        flows += found
        diagram_text += [f"{rel}\n" + "\n".join("\n".join(b[2]) for b in diagrams.blocks(text))]
    if diagram_text:
        sources.append(("Diagrammes", "\n\n".join(diagram_text)))
    drafts: list[str] = []
    for value in args.brouillon:
        drafts.append(read_source(projet, value, "brouillon")[1])
    if drafts:
        sources.append(("Brouillon", "\n\n".join(drafts)))
    if args.avant_conception and not args.diagramme:
        relaunch.append({"entree": "diagrammes"})

    extract, described = build_extract(sources, args.limite)
    digest = sha16(extract)
    truncated = [s["nom"] for s in described if s["tronquee"]]
    warnings += [f"source tronquée : {s['nom']} ({s['caracteres']} caractères) : relancer avec une demande scindée" for s in described if s["tronquee"]]

    laya_dir = Path(args.laya_dir) if args.laya_dir else None
    available, state = ensure_service(laya_dir, args.delai)
    trace: dict[str, Any] = {"mode": "nominal" if available else "degrade", "service": state, "packs": {}}
    evaluated: set[str] = set()
    found = rule_impacts(flows, flow_problems, classification, personal, class_problem)
    if args.avant_conception:
        found += draft_rules("\n".join([demand, *drafts]))
    if not truncated:
        evaluated.add("extrait")  # une source enfin lue en entier supplante l'impact « source tronquée »
    if truncated:
        found.append(impact(TRUNCATION, "Source tronquée", "extrait", "regle", TO_CONFIRM, "source_tronquee:" + ",".join(truncated), "extrait", digest))
    task = args.task or issue
    stack = args.stack or projet.name
    with tempfile.TemporaryDirectory(prefix="security-impact-") as tmp:
        extract_file = Path(tmp) / "extrait.txt"
        extract_file.write_text(extract, encoding="utf-8")
        for pack, why, _ref in packs:
            artefact = None
            item: dict[str, Any] = {"activation": why}
            if not available:
                reason = "mode_degrade"
            else:
                reason = ""
                out = Path(tmp) / f"{pack}.json"
                artefact = measure(laya_dir, CONTRACTS / f"{pack}.questions.json", extract_file, out)  # type: ignore[arg-type]
                if artefact is not None:
                    item["journal"] = record(laya_dir, pack, task, stack, out)  # type: ignore[arg-type]
            impacts_pack, info = laya_impacts(pack, contracts[pack], artefact, digest, reason)
            if "oui" in info:
                evaluated.add(pack)
            found += impacts_pack
            trace["packs"][pack] = {**item, **info}

    out_path = review.output_path(projet, OUTPUT_NAME, issue)
    previous = load_output(out_path)
    if not args.avant_conception and any(r.get("entree") == "diagrammes" for r in previous.get("a_relancer", [])) and not args.diagramme:
        found += [impact(cat, title, "stride", "regle", TO_CONFIRM, "entree_absente:diagrammes", "diagrammes", sha16("diagrammes_absents"))
                  for cat, title in (("STRIDE-S", "Usurpation d'identité"), ("STRIDE-T", "Altération de données ou de code"))]
    impacts, added = merge(previous.get("impacts", []), found, evaluated)
    refresh(impacts)
    sans_adr = bool(args.sans_adr or previous.get("revue", {}).get("sans_adr"))
    revue = compute_revue(impacts, sans_adr)
    signals = []
    if personal is not None and personal[1] and not (set(NORM_PACKS) & set(norms)):
        signals.append({"id": "renseignement_personnel", "detail": f"{len(personal[1])} ligne(s) de la classification",
                        "action": "applicabilité des normes (GDPR, Loi 25, LPRPDE) à décider par l'humain ; aucune norme évaluée sans demande explicite"})
    data = {"version": 1, "issue": issue, "genere_le": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "service": {"mode": trace["mode"], "etat": state},
            "packs": [{"nom": p, "activation": why, **({"reference": ref} if ref else {})} for p, why, ref in packs],
            "seuil": {"min_confidence": min(c["min_confidence"] for c in contracts.values()), "note": MIN_CONFIDENCE_NOTE},
            "sources": described, "signaux": signals, "avertissements": warnings, "a_relancer": relaunch, "revue": revue,
            "impacts": impacts}
    write_output(out_path, data)
    trace.update({"sortie": str(out_path), "impacts": len(impacts), "ajoutes_ou_confirmes": added,
                  "a_confirmer": sum(1 for i in impacts if i["statut"] == TO_CONFIRM and not i.get("supplante")),
                  "signaux": signals, "avertissements": warnings, "calibration": MIN_CONFIDENCE_NOTE,
                  "a_relancer": relaunch, "revue": revue})
    return trace


def read_revue(path: Path) -> tuple[dict[str, Any], str]:
    """(bloc `revue` à appliquer, motif). Requis par défaut : fichier absent, illisible ou bloc modifié à la main."""
    closed = {"ciblee_requise": True, "adr_complete": True, "sans_adr": False, "motifs": []}
    try:
        data = load_output(path)
    except InputError:
        return closed, "fichier_illisible"
    if not data:
        return closed, "fichier_absent"
    stored = data.get("revue")
    impacts = [dict(i) for i in data["impacts"]]
    refresh(impacts)
    expected = compute_revue(impacts, bool(isinstance(stored, dict) and stored.get("sans_adr")))
    if stored != expected or any(i.get("critique") != c["critique"] for i, c in zip(data["impacts"], impacts)):
        return closed, "bloc_incoherent"
    return expected, ""


def check(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    projet = Path(args.projet).resolve()
    path = review.output_path(projet, OUTPUT_NAME, review.check_issue(args.issue))
    data = load_output(path)
    if not data:
        raise InputError(f"{OUTPUT_NAME} absent : lancer `lancer` d'abord")
    try:
        reg = registre.read_registre(projet)
    except registre.RegistreError as exc:
        raise InputError(str(exc)) from exc
    texts = {e.id: " ".join(e.cells.values()) for e in reg.entries.values() if e.kind == "EX" and e.active and e.domaine == "securite"}
    open_items, covered = [], {}
    for item in active(data["impacts"]):
        cited = [ex for ex, text in texts.items() if re.search(rf"\b{re.escape(item['id'])}\b", text)]
        if cited:
            covered[item["id"]] = cited
        else:
            open_items.append(item["id"])
    revue, why = read_revue(path)
    report_ok = False
    if args.rapport_revue:
        report_ok = read_source(projet, args.rapport_revue, "rapport de revue")[1].strip() != ""
    missing = bool(revue["ciblee_requise"] and not report_ok)
    reloop = [r.get("entree") for r in data.get("a_relancer", [])]
    report = {"sans_exigence": open_items, "couverts": covered, "a_relancer": reloop, "revue_incoherente": why or None,
              "revue_requise": revue["ciblee_requise"], "revue_non_rendue": missing}
    return (1 if open_items or reloop or why or missing else 0), report


def show_revue(args: argparse.Namespace) -> dict[str, Any]:
    projet = Path(args.projet).resolve()
    revue, why = read_revue(review.output_path(projet, OUTPUT_NAME, review.check_issue(args.issue)))
    return {**revue, "motif_defaut": why or None}


def dismiss(args: argparse.Namespace) -> dict[str, Any]:
    if not _SI.match(args.si) or not _REF.match(args.reference):
        raise InputError("--si `SI-nnn` et --reference (commentaire de l'humain) requis")
    projet = Path(args.projet).resolve()
    path = review.output_path(projet, OUTPUT_NAME, review.check_issue(args.issue))
    data = load_output(path)
    for item in data.get("impacts", []):
        if item["id"] == args.si:
            item["ecarte"] = {"reference": args.reference}
            refresh(data["impacts"])
            data["revue"] = compute_revue(data["impacts"], bool(data.get("revue", {}).get("sans_adr")))
            write_output(path, data)
            return {"ecarte": args.si, "reference": args.reference}
    raise InputError(f"{args.si} absent de {OUTPUT_NAME}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="commande", required=True)
    for name in ("lancer", "verifier", "revue", "ecarter"):
        p = sub.add_parser(name)
        p.add_argument("--projet", required=True, help="répertoire du projet")
        p.add_argument("--issue", default=review.DEFAULT_ISSUE, help="identifiant de l'issue (répertoire de relecture)")
    run_p = sub.choices["lancer"]
    run_p.add_argument("--demande", required=True, help="fichier du texte de la demande, sous le projet")
    run_p.add_argument("--entrees", default="", help="entrées touchées du registre : BA-001,EX-004")
    run_p.add_argument("--diagramme", action="append", default=[], help="document ou fichier de diagramme (répétable)")
    run_p.add_argument("--classification", help=f"document de classification des données (défaut : {CLASSIFICATION_REL})")
    run_p.add_argument("--laya-dir", default=os.environ.get("LAYA_SCRIPTS_DIR"), help="répertoire `scripts/` de la skill `laya` ($LAYA_SCRIPTS_DIR)")
    run_p.add_argument("--risques-documentes", action="store_true", help="active NIST CSF et COBIT (risques documentés par la demande)")
    run_p.add_argument("--norme", action="append", default=[], metavar="PACK=RÉF", help="norme demandée par l'humain (RÉF : son commentaire)")
    run_p.add_argument("--delai", type=int, default=DEFAULT_DELAY, help="attente du service en secondes avant le mode dégradé")
    run_p.add_argument("--limite", type=int, default=DEFAULT_LIMIT, help="taille de l'extrait lu par Laya, en caractères")
    run_p.add_argument("--task", help="identifiant de la tâche (journal ; défaut : l'issue)")
    run_p.add_argument("--stack", help="nom du projet (journal)")
    run_p.add_argument("--brouillon", action="append", default=[], help="fichier du brouillon de la proposition, sous le projet (répétable)")
    run_p.add_argument("--avant-conception", action="store_true", help="classification et diagrammes pas encore produits : `a_relancer`, détection déterministe")
    run_p.add_argument("--sans-adr", action="store_true", help="aucune décision d'architecture écrite : tout impact exige la revue ciblée")
    sub.choices["verifier"].add_argument("--rapport-revue", help="rapport de la revue ciblée (fichier sous le projet), requis si `revue.ciblee_requise`")
    dismiss_p = sub.choices["ecarter"]
    dismiss_p.add_argument("--si", required=True)
    dismiss_p.add_argument("--reference", required=True, help="commentaire de l'humain qui écarte l'impact")
    args = parser.parse_args(argv)
    try:
        if args.commande == "lancer":
            report, code = launch(args), 0
        elif args.commande == "verifier":
            code, report = check(args)
        elif args.commande == "revue":
            report, code = show_revue(args), 0
        else:
            report, code = dismiss(args), 0
    except (InputError, review.ReviewError) as exc:
        sys.stderr.write(f"security_impact : {exc}\n")
        return 2
    sys.stdout.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
