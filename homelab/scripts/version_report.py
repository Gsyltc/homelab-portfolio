#!/usr/bin/env python3
"""Compte-rendu minimal de l'analyse d'impact de version, composé depuis `analyse-impact-version.json`.

  version_report.py --analyse F --sources F [F...]

Sortie : le Markdown à poster, sans autre bloc. Code retour : 0 ; 2 si les données sont absentes ou
incohérentes (aucun compte-rendu). Lecture seule. Python >= 3.9, bibliothèque standard.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import env_diff  # noqa: E402

VERSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]{0,63}$")
KEY_RE = re.compile(r"^VERSION(?:_[A-Z0-9_]+)?$")
NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
TYPES = ("Docker Swarm", "Proxmox")
STATES = {"ajoutee": ("ajoutée", "ajouter"), "modifiee": ("modifiée", "mettre à jour"), "supprimee": ("supprimée", "retirer")}
MAX_TEXT = 300
MAX_NAME = 64
SIGNAL_RE = re.compile(r"^[a-z_]{1,32}$")
FORBIDDEN = ("mention:", "](", "![", "<", ">", "`", "://", "www.", "javascript:", "mailto:", "xmpp:")
DIFF_STATES = ("realise", "indisponible")
REFUSAL_NOTICE = ("**En cas de refus** : un refus écrit de la mise à jour exécute le flux n8n avec `refusée` ; "
                  "n8n supprime alors le mail de la demande. Votre réponse vaut autorisation.")


def _text(value) -> bool:
    """Texte sur une ligne, borné, sans bloc ni mention injectables."""
    return (isinstance(value, str) and 0 < len(value.strip()) <= MAX_TEXT and value.isprintable()
            and not any(f in value.casefold() for f in FORBIDDEN))


def _list(value) -> list:
    return value if isinstance(value, list) else []


def validate(p: dict) -> list[str]:
    """Écarts des données du compte-rendu (bloc `rapport` et champs de l'analyse)."""
    r = p.get("rapport")
    if not isinstance(r, dict):
        return ["rapport : objet requis"]
    gaps = []
    if set(r) - {"type", "services", "changements", "variables", "diff_variables", "recommandation"}:
        gaps.append("rapport : clé inconnue")
    if r.get("type") not in TYPES:
        gaps.append(f"rapport.type : {' ou '.join(TYPES)}")
    services = r.get("services")
    if not (isinstance(services, list) and services and all(
            isinstance(s, dict) and set(s) == {"nom", "cle", "actuelle", "visee", "versions_lues"}
            and _text(s["nom"]) and isinstance(s["cle"], str) and KEY_RE.fullmatch(s["cle"])
            and all(isinstance(v, str) and VERSION_RE.fullmatch(v) for v in [s["actuelle"], s["visee"], *_list(s["versions_lues"])])
            and _list(s["versions_lues"]) and s["visee"] in s["versions_lues"] for s in services)):
        gaps.append("rapport.services : {nom, cle, actuelle, visee, versions_lues (avec la visée)} requis")
    if p.get("version_cible") not in [s.get("visee") for s in _list(services) if isinstance(s, dict)]:
        gaps.append("rapport.services : version_cible doit être la visee d'un service")
    if r.get("diff_variables") not in DIFF_STATES:
        gaps.append(f"rapport.diff_variables : {' | '.join(DIFF_STATES)}")
    changes, variables = r.get("changements", []), r.get("variables", [])
    if not (isinstance(changes, list) and all(
            isinstance(c, dict) and set(c) == {"changement", "action"} and all(map(_text, c.values())) for c in changes)):
        gaps.append(f"rapport.changements : liste de {{changement, action}}, une ligne de {MAX_TEXT} caractères au plus")
    if not (isinstance(variables, list) and all(
            isinstance(v, dict) and set(v) == {"nom", "etat"} and isinstance(v["nom"], str) and NAME_RE.fullmatch(v["nom"]) and len(v["nom"]) <= MAX_NAME
            and v["etat"] in list(STATES) for v in variables)):
        gaps.append(f"rapport.variables : liste de {{nom, etat : {' | '.join(STATES)}}}")
    halt, issues = p.get("halt"), p.get("enjeux")
    if not isinstance(halt, bool) or not (isinstance(issues, list) and all(isinstance(i, str) and SIGNAL_RE.fullmatch(i) for i in issues)) or halt != bool(issues):
        gaps.append("halt, enjeux : un halt nomme ses enjeux, et un enjeu impose le halt")
    else:
        if (changes or variables) and not halt:
            gaps.append("halt : un breaking change ou une variable relevée impose le halt")
        if variables and "variable_env" not in issues:
            gaps.append("enjeux : variable_env requis quand une variable est relevée")
        if "variable_env" in issues and not (variables or changes):
            gaps.append("rapport : variable_env sans variable ni changement listé")
        if {"rupture", "migration"} & set(issues) and not changes:
            gaps.append("rapport.changements : requis pour l'enjeu rupture ou migration")
    if halt is True and not _text(r.get("recommandation")):
        gaps.append("rapport.recommandation : requise en cas de halt")
    return gaps


def render(p: dict) -> str:
    """Lève `ValueError` avec les écarts."""
    gaps = validate(p)
    if gaps:
        raise ValueError(" ; ".join(gaps))
    r = p["rapport"]
    out = ["## Stack", ""]
    for s in r["services"]:
        out += [f"- Service : {s['nom']}",
                f"- **Version cible** : {s['visee']} (actuelle : {s['actuelle']} lue depuis Vault, clé `{s['cle']}`)",
                f"- **Versions lues** : {', '.join(s['versions_lues'])}"]
    out += ["- **Scope** : service-version-update (mise à jour service existant)",
            f"- **Type** : {r['type']} (constaté en Initialisation par `stack-detection`)", ""]
    changes, variables = r.get("changements", []), r.get("variables", [])
    if changes or variables:
        out += ["## Breaking Change : ⚠️ **Breaking changes détectés**", ""]
        out += [f"- {c['changement']} → action : {c['action']}" for c in changes]
        out += [f"- Variable d'environnement `{v['nom']}` {STATES[v['etat']][0]} → action : "
                f"{STATES[v['etat']][1]} la clé dans Vault et le Terraform" for v in variables]
    elif r["diff_variables"] == "indisponible":
        out += ["## Breaking Change : ⚠️ **Aucun breaking change annoncé, variables non comparées**"]
    elif p["halt"]:
        out += ["## Breaking Change : ⚠️ **Aucun breaking change relevé, analyse bloquée**"]
    else:
        out += ["## Breaking Change : ✅ **AUCUN breaking change détecté**"]
    state = "diff réalisé" if r["diff_variables"] == "realise" else "diff indisponible, notes lues seules"
    out += ["", f"**Variables d'environnement** : {state}"]
    if p["halt"]:
        out += ["", "## Enjeux à accepter", ""] + [f"- `{e}`" for e in p["enjeux"]]
        out += ["", f"**Recommandation** : {r['recommandation']}"]
        out += ["", REFUSAL_NOTICE]
        if "impact_securite" in p["enjeux"]:
            out += ["", "**Report de priorité** : `security-patch`, après l'acceptation."]
    return "\n".join(out) + "\n"


def check_sources(p: dict, paths: list[str]) -> None:
    """Versions et diff des variables repris des fichiers des sources ; lève `ValueError` sinon."""
    declared, changes, state = [], set(), "realise"
    for path in paths:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        try:
            declared.append((data["actuelle"], data["visee"], sorted(e["version"] for e in data["versions"])))
        except (KeyError, TypeError):
            raise ValueError("fichier des sources invalide") from None
        try:
            changes |= set(env_diff.compare_declared(Path(path).parent, data.get("declaratif")))
        except env_diff.Unavailable:
            state = "indisponible"
    if p["rapport"]["diff_variables"] != state:
        raise ValueError(f"rapport.diff_variables : {state} d'après les fichiers des sources")
    missing = changes - {(v["etat"], v["nom"]) for v in p["rapport"].get("variables", [])}
    if missing:
        raise ValueError(f"rapport.variables : absentes du compte-rendu : {', '.join(sorted(n for _, n in missing))}")
    for s in p["rapport"]["services"]:
        if (s["actuelle"], s["visee"], sorted(s["versions_lues"])) not in declared:
            raise ValueError("rapport.services : actuelle, visee, versions_lues diffèrent du fichier des sources")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--analyse", required=True, help="analyse-impact-version.json")
    ap.add_argument("--sources", required=True, nargs="+", help="fichier(s) des sources lus par le capteur")
    args = ap.parse_args(argv)
    try:
        data = json.loads(Path(args.analyse).read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("objet JSON attendu")
        out = render(data)
        check_sources(data, args.sources)
        sys.stdout.write(out)
    except (OSError, ValueError) as exc:
        print(f"version_report : {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
