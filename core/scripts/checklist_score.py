#!/usr/bin/env python3
"""Barème 80/10/10, % de section, % global et gate ≥ 80 % de la checklist d'architecture, calculés en lecture seule.

  checklist_score.py calculer --projet P [--issue I]
  checklist_score.py elements

La formule, l'arrondi et le périmètre du gate ont leur source unique dans
`core/common/protocols/architecture-checklist.md`, section 3 ; ce script les applique et ne juge aucune conformité.
Faits lus, jamais recopiés par l'agent :
  - fichier d'état `documentation/00-checklist-architecture.md` : colonnes « Conformité » (`conforme`,
    `non conforme`, ou `k / N rôles` pour Arrimages), « Couverts / total » (`n / total` ou `Sans objet`),
    « Sections conformes » (`n / total`) et « Acceptation humaine » (`oui`, `non`) ; % portés (colonne « % »,
    titres de section, `**% global :**`), comparés au calcul ;
  - part revue pair et acceptant enregistré : `peer_review.py lire` (la colonne « Revue pair » est comparée, jamais lue
    comme part) ;
  - Loi 25 : pack `loi-25` de `.a-valider/<issue>/impacts_securite.json` ⇒ 6 rôles d'Arrimages, sinon 5 ; fichier
    absent ou illisible ⇒ 6, motif `loi25_inconnue`.

Règle, calculée ici et jamais par un agent :
  - % élément = 80 × conformes / total + 10 × revue pair + 10 × acceptation, sur fraction exacte, arrondi au demi
    supérieur ; % section et % global = moyenne des % entiers des éléments, même arrondi ;
  - fait illisible (ligne ou colonne absente, `0 / n`, total nul, `n > total`, valeur inconnue) : part à 0, élément
    `non_evalue` ; `oui` d'acceptation sans acceptant enregistré : part à 0, écart ;
  - gate sur le % global : `bloque` si `< 80` ou si un élément est `non_evalue`, sinon `deblocable` ; toujours
    `decision_humaine_requise`. Le script n'autorise jamais le lancement.

Sortie JSON sur la sortie standard ; rien n'est écrit. Codes retour : 0 calcul sans écart ; 1 écart entre % portés et
calculés, ou élément `non_evalue` ; 2 entrée invalide (fichier d'état absent, hors projet, lien symbolique, trop gros).
Python >= 3.9, bibliothèque standard.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import peer_review  # noqa: E402
from security_impact import OUTPUT_NAME as IMPACTS_NAME, InputError, read_source  # noqa: E402
from sensorlib import review  # noqa: E402
from sensorlib.common import sections, strip_comments  # noqa: E402
from sensorlib.ea import confined  # noqa: E402

STATE_FILE = "documentation/00-checklist-architecture.md"
SEUIL = 80
MAX_IMPACTS_BYTES = 2_097_152
ELEMENTS = peer_review.ELEMENTS
SECTIONS = list(dict.fromkeys(section for section, _ in ELEMENTS.values()))
ARRIMAGES = "projet-arrimages"
# Colonne de la part 80 % par section (en-tête exact, normalisé).
CONFORMITY_COLUMN = {"Cadrage": "conformité", "Besoins (MoSCoW)": "couverts / total",
                     "Livrables": "sections conformes", "Projets": "conformité"}
COL_LABEL, COL_PEER, COL_ACCEPT, COL_PCT = "élément", "revue pair", "acceptation humaine", "%"

_GLOBAL = re.compile(r"\*\*\s*%\s*global\s*:\s*\*\*\s*(\d{1,3})\s*%", re.I)
_TITLE = re.compile(r"^(.*?)\s*[—–-]\s*(\d{1,3})\s*%\s*$")
_RATIO = re.compile(r"^(\d{1,4})\s*/\s*(\d{1,4})(?:\s*(rôles?))?$")
_PCT = re.compile(r"^(\d{1,3})\s*%$")


def half_up(value: Fraction) -> int:
    """Arrondi au demi supérieur (82,5 → 83), jamais l'arrondi bancaire."""
    return int((value + Fraction(1, 2)) // 1)


def cell(value: str) -> str:
    """Cellule normalisée : sans emphase ni backticks, espaces réduits, casse ignorée (sans retirer de chiffre)."""
    value = re.sub(r"[*_`]", "", value).replace("’", "'")
    return re.sub(r"\s+", " ", value).strip().casefold()


def read_pct(value: str | None) -> int | None:
    m = _PCT.match(cell(value)) if value is not None else None
    return int(m.group(1)) if m and int(m.group(1)) <= 100 else None


def first_table(lines: list[str]) -> list[dict[str, str]] | None:
    """Lignes du premier tableau de la section, avant toute sous-section ; None sans tableau."""
    rows: list[list[str]] = []
    for line in lines:
        if line.lstrip().startswith("#"):
            break
        if line.strip().startswith("|"):
            rows.append([c.strip() for c in line.strip().strip("|").split("|")])
        elif rows:
            break
    if len(rows) < 2:
        return None
    header = [cell(c) for c in rows[0]]
    return [dict(zip(header, r)) for r in rows[2:] if len(r) == len(header)]


def parse_state(text: str) -> dict[str, Any]:
    """Faits et % portés du fichier d'état : {global, sections{nom: %}, titres{libellé: %}, lignes{section: table}}."""
    body = strip_comments(text)
    gm = _GLOBAL.search(body)
    out: dict[str, Any] = {"global": int(gm.group(1)) if gm and int(gm.group(1)) <= 100 else None,
                           "sections": {}, "titres": {}, "lignes": {}}
    for sec in sections(text):
        m = _TITLE.match(sec.title.strip())
        name, pct = (m.group(1), int(m.group(2))) if m else (sec.title, None)
        key = next((s for s in SECTIONS if cell(s) == cell(name)), None)
        if sec.level == 2 and key and key not in out["lignes"]:
            out["sections"][key] = pct if pct is not None and pct <= 100 else None
            out["lignes"][key] = first_table(sec.body)
        elif sec.level == 3 and pct is not None:
            out["titres"][cell(name)] = pct
    return out


def review_file(projet: Path, issue: str, name: str) -> Path | None:
    """Fichier du répertoire de relecture, sans rien créer ; None si absent, hors projet ou lien symbolique."""
    target = confined(projet, f"{review.REVIEW_DIR}/{issue}/{name}")
    return target if target is not None and target.is_file() else None


def loi25(projet: Path, issue: str) -> tuple[int, str]:
    """(dénominateur d'Arrimages, motif). Inconnu ⇒ 6 (le plus exigeant)."""
    target = review_file(projet, issue, IMPACTS_NAME)
    if target is None:
        return 6, "loi25_inconnue"
    try:
        if target.stat().st_size > MAX_IMPACTS_BYTES:
            return 6, "loi25_inconnue"
        packs = json.loads(target.read_text(encoding="utf-8")).get("packs")
    except (OSError, ValueError, RecursionError, AttributeError):
        return 6, "loi25_inconnue"
    if not isinstance(packs, list):
        return 6, "loi25_inconnue"
    return (6, "loi25_active") if any(isinstance(p, dict) and p.get("nom") == "loi-25" for p in packs) else (5, "")


def peer_state(projet: Path, issue: str) -> tuple[int, dict[str, Any]]:
    """`peer_review.py lire`, appelé seulement si le fichier existe (la lecture ne crée aucun répertoire)."""
    if review_file(projet, issue, peer_review.OUTPUT_NAME) is None:
        return 1, {"motif": "non_evalue:fichier_absent", "elements": peer_review.report(None)}
    return peer_review.read_state(argparse.Namespace(projet=str(projet), issue=issue))


def conformity(element: str, section: str, value: str | None, roles: int) -> tuple[Fraction | None, str, str]:
    """(fraction conforme, valeur restituée, motif). None ⇒ non évalué."""
    if value is None:
        return None, "absent", "colonne_absente"
    v = cell(value)
    if section == "Besoins (MoSCoW)" and v == "sans objet":
        return Fraction(1), "Sans objet", ""
    if CONFORMITY_COLUMN[section] == "conformité" and element != ARRIMAGES:
        if v in ("conforme", "non conforme"):
            return Fraction(v == "conforme"), v, ""
        return None, value.strip(), "valeur_inconnue"
    m = _RATIO.match(v)
    if not m or bool(m.group(3)) != (element == ARRIMAGES):
        return None, value.strip(), "valeur_inconnue"
    done, total = int(m.group(1)), int(m.group(2))
    if element == ARRIMAGES:
        if done > roles:
            return None, value.strip(), "roles_au_dela_du_denominateur"
        motif = "" if total == roles else f"denominateur_arrimages:{total}≠{roles}"
        return Fraction(done, roles), f"{done} / {roles} rôles", motif
    if total == 0:
        if section == "Besoins (MoSCoW)":
            return Fraction(0), "0 / 0", "domaine_sans_entree"
        return None, value.strip(), "total_nul"
    if done > total:
        return None, value.strip(), "conformes_au_dela_du_total"
    return Fraction(done, total), f"{done} / {total}", ""


def compute(projet: Path, issue: str = review.DEFAULT_ISSUE) -> tuple[int, dict[str, Any]]:
    projet = projet.resolve()
    if not projet.is_dir():
        raise InputError(f"projet introuvable : {projet}")
    try:
        issue = review.check_issue(issue)
    except review.ReviewError as exc:
        raise InputError(str(exc)) from exc
    _, text = read_source(projet, STATE_FILE, "fichier d'état")
    state = parse_state(text)
    pr_code, pr = peer_state(projet, issue)
    peers = pr["elements"]
    roles, loi_motif = loi25(projet, issue)
    ecarts: list[str] = []
    elements: dict[str, Any] = {}
    for name, (section, label) in ELEMENTS.items():
        table = state["lignes"].get(section)
        row = next((r for r in table or [] if cell(r.get(COL_LABEL, "")) == cell(label)), None)
        item: dict[str, Any] = {"section": section, "libelle": label, "motifs": []}
        if row is None:
            item["motifs"].append("ligne_absente" if table is not None else "tableau_absent")
            frac, shown = None, "absent"
        else:
            frac, shown, motif = conformity(name, section, row.get(CONFORMITY_COLUMN[section]), roles)
            item["motifs"] += [motif] if motif else []
            if motif.startswith("denominateur_arrimages"):
                ecarts.append(f"{label} : dénominateur porté ≠ {roles} rôles mandatory attendus")
        item["non_evalue"] = frac is None
        item["conformite"] = shown
        peer = peers[name]["part"]
        item["revue_pair"] = peer
        porte_peer = cell(row.get(COL_PEER, "")) if row else ""
        if row and porte_peer != ("oui" if peer else "non"):
            ecarts.append(f"{label} : revue pair portée « {row.get(COL_PEER, '').strip()} » ≠ constatée "
                          f"« {'oui' if peer else 'non'} »")
        accept = cell(row.get(COL_ACCEPT, "")) if row else ""
        if accept == "oui" and not peers[name]["acceptant"]:
            item["acceptation"] = 0
            item["motifs"].append("acceptation_sans_acceptant")
            ecarts.append(f"{label} : acceptation portée sans acceptant enregistré (`peer_review.py accepter`)")
        elif accept in ("oui", "non"):
            item["acceptation"] = int(accept == "oui")
        else:
            item["acceptation"] = 0
            if row is not None:
                item["non_evalue"] = True
                item["motifs"].append("acceptation_illisible")
        value = 80 * (frac or Fraction(0)) + 10 * peer + 10 * item["acceptation"]
        item["pourcentage"] = half_up(value)
        item["porte"] = read_pct(row.get(COL_PCT)) if row else None
        if item["porte"] != item["pourcentage"]:
            ecarts.append(f"{label} : % porté {item['porte'] if item['porte'] is not None else 'illisible'} ≠ "
                          f"calculé {item['pourcentage']} %")
        titre = state["titres"].get(cell(label))
        if titre is not None and titre != item["pourcentage"]:
            ecarts.append(f"{label} (sous-section) : % porté {titre} ≠ calculé {item['pourcentage']} %")
        elements[name] = item
    sections_out: dict[str, Any] = {}
    for section in SECTIONS:
        values = [e["pourcentage"] for e in elements.values() if e["section"] == section]
        pct = half_up(Fraction(sum(values), len(values)))
        porte = state["sections"].get(section)
        sections_out[section] = {"pourcentage": pct, "porte": porte}
        if porte != pct:
            ecarts.append(f"section {section} : % porté {porte if porte is not None else 'illisible'} ≠ calculé {pct} %")
    glob = half_up(Fraction(sum(e["pourcentage"] for e in elements.values()), len(elements)))
    if state["global"] != glob:
        ecarts.append(f"% global porté {state['global'] if state['global'] is not None else 'illisible'} ≠ "
                      f"calculé {glob} %")
    non_evalues = [n for n, e in elements.items() if e["non_evalue"]]
    motifs = ([f"global_sous_seuil:{glob}<{SEUIL}"] if glob < SEUIL else []) + \
             ([f"non_evalue:{','.join(non_evalues)}"] if non_evalues else [])
    result = {
        "fichier": STATE_FILE, "issue": issue,
        "revue_pair": {"motif": pr["motif"] if pr_code else ""},
        "loi25": {"roles_arrimages": roles, "motif": loi_motif},
        "elements": elements, "sections": sections_out,
        "global": {"pourcentage": glob, "porte": state["global"]},
        "gate": {"verdict": "bloque" if motifs else "deblocable", "seuil": SEUIL, "porte_sur": "global",
                 "motifs": motifs, "decision_humaine_requise": True},
        "non_evalues": non_evalues, "ecarts": ecarts,
    }
    return (1 if ecarts or non_evalues else 0), result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="commande", required=True)
    calc = sub.add_parser("calculer")
    calc.add_argument("--projet", required=True, help="répertoire du projet")
    calc.add_argument("--issue", default=review.DEFAULT_ISSUE, help="identifiant de l'issue (répertoire de relecture)")
    sub.add_parser("elements")
    args = parser.parse_args(argv)
    try:
        if args.commande == "elements":
            code, result = 0, {k: {"section": s, "libelle": label} for k, (s, label) in ELEMENTS.items()}
        else:
            code, result = compute(Path(args.projet), args.issue)
    except InputError as exc:
        sys.stderr.write(f"checklist_score : {exc}\n")
        return 2
    sys.stdout.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
