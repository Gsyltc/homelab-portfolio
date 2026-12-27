#!/usr/bin/env python3
"""Sensor `version-impact-acceptance` : applique `homelab/sensors/sensors/version-impact-acceptance.md`.

Vérifie que l'analyse d'impact de version (`analyse-impact-version.json`) est cohérente et qu'un halt n'est levé que par une
acceptation formelle dédiée de l'humain. Contrôle la forme et la cohérence des champs, jamais la bonne foi du Tech Lead :
l'identité de l'auteur est lue dans l'issue par le Tech Lead (invariant : seul l'humain débloque).

Parsing **statique** (SG-4). Aucune valeur de secret n'est lue ni affichée.

Exécution seule : `python3 homelab/scripts/sensors/version_impact_acceptance.py --root <projet> [--path <fichier>...]`.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sensorlib.common import OK, UNAVAILABLE, Result  # noqa: E402
from sensorlib.context import Ctx, no_scope, res  # noqa: E402
from version_report import validate as validate_report  # noqa: E402

ID = "version-impact-acceptance"
KEYS = {"version_cible", "controles", "enjeux", "halt", "blocage", "acceptation", "rapport"}
# Motifs du sensor `version-impact-checks` (source : homelab/sensors/sensors/version-impact-checks.md)
MOTIFS = {"rupture_declaree", "pre_version", "source_introuvable", "source_vide", "source_tronquee",
          "variable_env", "impact_securite"}
# Enjeu que chaque motif impose (table du stage `version-impact-analysis`, Step 3)
ENJEU_DU_MOTIF = {"rupture_declaree": "rupture", "pre_version": "non_stable", "source_introuvable": "source_incomplete",
                  "source_vide": "source_incomplete", "source_tronquee": "source_incomplete",
                  "variable_env": "variable_env", "impact_securite": "impact_securite"}
BLOCAGE_KEYS = {"commentaire", "date"}
ACCEPTATION_KEYS = {"par", "commentaire", "date", "version", "versions", "enjeux"}


def _str(v) -> bool:
    return isinstance(v, str) and v.strip() != ""


def _date(v):
    if not _str(v):
        return None
    try:
        return datetime.fromisoformat(v.strip().replace("Z", "+00:00"))
    except ValueError:
        return None


def _unknown(obj: dict, allowed: set[str], where: str, gaps: list[str]) -> None:
    for k in sorted(set(obj) - allowed):
        gaps.append(f"{where}{k} : clé inconnue (attendues : {', '.join(sorted(allowed))})")


def _check_acceptation(acc, p: dict, blocage: dict, gaps: list[str]) -> None:
    if not isinstance(acc, dict):
        gaps.append("acceptation : objet attendu")
        return
    _unknown(acc, ACCEPTATION_KEYS, "acceptation.", gaps)
    par = acc.get("par")
    if not (isinstance(par, dict) and _str(par.get("nom")) and par.get("type") == "humain"):
        gaps.append("acceptation.par : {nom, type: humain} requis (un agent ne débloque jamais)")
    if not _str(acc.get("commentaire")):
        gaps.append("acceptation.commentaire : identifiant du message de l'humain requis")
    elif acc["commentaire"] == blocage.get("commentaire"):
        gaps.append("acceptation.commentaire : doit être distinct du commentaire de blocage")
    accepted, blocked = _date(acc.get("date")), _date(blocage.get("date"))
    if accepted is None:
        gaps.append("acceptation.date : date ISO requise")
    elif blocked is not None and (accepted.tzinfo is None) == (blocked.tzinfo is None) and accepted <= blocked:
        gaps.append("acceptation.date : doit être postérieure au blocage")
    if acc.get("version") != p.get("version_cible"):
        gaps.append("acceptation.version : doit être la version cible analysée (nouvelle version : nouvelle acceptation)")
    report = p.get("rapport")
    services = report.get("services") if isinstance(report, dict) else None
    targets = {s["visee"] for s in services if isinstance(s, dict) and isinstance(s.get("visee"), str)} if isinstance(services, list) else set()
    if len(targets) > 1:
        versions = acc.get("versions")
        if not (isinstance(versions, list) and all(isinstance(v, str) for v in versions) and targets <= set(versions)):
            gaps.append("acceptation.versions : chaque version visée doit être nommée")
    named = acc.get("enjeux")
    if not (isinstance(named, list) and set(p.get("enjeux") or []) <= set(named)):
        gaps.append("acceptation.enjeux : chaque enjeu relevé doit être nommé (une acceptation ne couvre que les enjeux qu'elle nomme)")


def check(p: dict) -> list[str]:
    gaps: list[str] = []
    _unknown(p, KEYS, "", gaps)
    if not _str(p.get("version_cible")):
        gaps.append("version_cible : requise")
    motifs = p.get("controles")
    if not (isinstance(motifs, list) and all(isinstance(m, str) for m in motifs) and len(set(motifs)) == len(motifs)
            and set(motifs) <= MOTIFS):
        gaps.append(f"controles : liste (éventuellement vide) de motifs distincts du sensor version-impact-checks ({', '.join(sorted(MOTIFS))})")
        motifs = []
    issues = p.get("enjeux")
    if not (isinstance(issues, list) and all(_str(i) for i in issues) and len(set(issues)) == len(issues)):
        gaps.append("enjeux : liste (éventuellement vide) de signaux distincts")
        issues = []
    gaps += validate_report(p)
    for m in motifs:
        if ENJEU_DU_MOTIF[m] not in issues:
            gaps.append(f"enjeux : le motif {m} impose l'enjeu {ENJEU_DU_MOTIF[m]}")
    halt = p.get("halt")
    if not isinstance(halt, bool):
        gaps.append("halt : booléen requis")
        return gaps
    if issues and not halt:
        gaps.append("halt : un enjeu relevé impose le halt")
    if motifs and not halt:
        gaps.append(f"halt : un motif relevé par le sensor version-impact-checks impose le halt ({', '.join(motifs)})")
    if halt and not issues:
        gaps.append("enjeux : un halt nomme au moins un enjeu")
    if not halt:
        return gaps
    blocage = p.get("blocage")
    if not (isinstance(blocage, dict) and _str(blocage.get("commentaire")) and _date(blocage.get("date")) is not None):
        gaps.append("blocage : {commentaire, date ISO} requis (issue bloquée, humain alerté)")
        blocage = blocage if isinstance(blocage, dict) else {}
    else:
        _unknown(blocage, BLOCAGE_KEYS, "blocage.", gaps)
    if "acceptation" not in p:
        gaps.append("halt : acceptation formelle dédiée de l'humain requise (seul l'humain débloque)")
    else:
        _check_acceptation(p["acceptation"], p, blocage, gaps)
    return gaps


def run(ctx: Ctx) -> list[Result]:
    results: list[Result] = []
    for rel in ctx.targets:
        try:
            p = json.loads(ctx.text(rel))
        except json.JSONDecodeError as exc:
            results.append(Result(ID, rel, UNAVAILABLE, f"indisponible : JSON invalide (ligne {exc.lineno})"))
            continue
        if not isinstance(p, dict):
            results.append(Result(ID, rel, UNAVAILABLE, "indisponible : objet JSON attendu"))
            continue
        results.append(res(ID, rel, check(p), "analyse cohérente, halt levé par une acceptation formelle ou absent",
                           "analyse d'impact incohérente ou halt non levé"))
    return results or no_scope(ID, "aucun analyse-impact-version.json sous .a-valider/<id-tâche>/<stack>/")
