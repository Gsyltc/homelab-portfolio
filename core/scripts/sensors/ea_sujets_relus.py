#!/usr/bin/env python3
"""Sensor `ea-sujets-relus` — applique le contrat de `core/sensors/sensors/ea-sujets-relus.md`.

Trois volets, advisory, parsing statique (aucun réseau, aucune exécution, SG-4) :
- lecture : chaque sujet requis figure dans `contexte-charge.yaml` avec l'empreinte du contenu actuel ;
- structure : identifiants, objectifs, enfermement et sortie, écarts, obsolescence, dérogations, revue ;
- diagrammes : fichiers présents, confinés, autoportants, empreinte égale à celle déclarée.
L'AE est lue à `<projet>/../architecture-entreprise.md`, jamais à un chemin fourni par les données.
Exécution seule : `python3 core/scripts/sensors/ea_sujets_relus.py --root <projet> [--format json]`.
La date du jour se force avec `SENSORS_TODAY=AAAA-MM-JJ` (tests).
"""

from __future__ import annotations

import os
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sensorlib import ea, review  # noqa: E402
from sensorlib.common import UNAVAILABLE, Result, norm  # noqa: E402
from sensorlib.context import Ctx, res  # noqa: E402

ID = "ea-sujets-relus"

_OPENNESS = {"ouvert", "propriétaire", "proprietaire"}
_LOCK = {"faible", "moyen", "élevé", "eleve"}
_LIFECYCLE = {"émergent", "emergent", "standard", "à surveiller", "a surveiller", "à migrer", "a migrer", "retiré", "retire"}
_MIGRATING = {"à migrer", "a migrer", "retiré", "retire"}
_GAPS = {"conservé", "conserve", "modifié", "modifie", "remplacé", "remplace", "retiré", "retire", "nouveau", "accepté", "accepte"}
_HORIZONS = {"court", "moyen", "long"}
_CLOSED = {"levée", "levee", "close", "clos", "révoquée", "revoquee", "expirée", "expiree"}
_EMPTY = {"", "—", "-", "–", "aucune", "aucun", "n/a"}
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_OBJECTIVE = re.compile(r"EA-[VC]-\d{3}")
_SUPPORT_HORIZON_MONTHS = 12


def today() -> date:
    forced = os.environ.get("SENSORS_TODAY")
    return date.fromisoformat(forced) if forced else date.today()


def add_months(d: date, months: int) -> date:
    y, m = divmod(d.month - 1 + months, 12)
    year, month = d.year + y, m + 1
    last = (date(year + (month == 12), month % 12 + 1, 1) - date.resolution).day
    return date(year, month, min(d.day, last))


def parse_date(v: str) -> date | None:
    try:
        return date.fromisoformat(v) if _DATE.match(v) else None
    except ValueError:
        return None


def empty(v: str) -> bool:
    return norm(v) in _EMPTY


def structure(doc: ea.Ae) -> list[str]:
    gaps: list[str] = []
    now = today()
    # identifiants
    seen: dict[str, int] = {}
    for r in doc.rows:
        if not ea._ID.match(r.id):
            gaps.append(f"structure : identifiant mal formé « {r.id} » (ligne {r.line})")
        seen[r.id] = seen.get(r.id, 0) + 1
    gaps += [f"structure : identifiant en double « {i} »" for i, n in seen.items() if n > 1]
    ids = doc.ids()
    # rubriques
    for ref in ea.RUBRICS:
        if ref not in doc.rubrics:
            gaps.append(f"structure : rubrique {ref} absente")
        elif not doc.rubric_empty_ok.get(ref):
            gaps.append(f"structure : rubrique {ref} vide (ni entrée ni « sans objet »)")
    # objectif
    for kind in ("EA-P", "EA-T", "EA-R", "EA-G"):
        for r in doc.by_kind(kind):
            obj = r.get("objectif")
            if empty(obj):
                gaps.append(f"structure : {r.id} sans objectif")
                continue
            for ref in ea.refs_in(obj):
                if not _OBJECTIVE.fullmatch(ref):
                    gaps.append(f"structure : {r.id} cite {ref}, qui n'est ni un objectif EA-V ni un standard EA-C")
                elif ref not in ids:
                    gaps.append(f"structure : {r.id} cite {ref}, introuvable")
            if not ea.refs_in(obj):
                gaps.append(f"structure : {r.id} : objectif sans renvoi EA-V ou EA-C")
    # standards : ouverture
    for r in doc.by_kind("EA-C"):
        if norm(r.get("ouverture")) not in _OPENNESS:
            gaps.append(f"structure : {r.id} : ouverture absente ou invalide (ouvert / propriétaire)")
    # catalogue : enfermement, sortie, cycle de vie, fin de support
    covered = " ".join(r.get("éléments") for r in doc.by_kind("EA-R"))
    for r in doc.by_kind("EA-K"):
        lock = norm(r.get("enfermement"))
        if lock not in _LOCK:
            gaps.append(f"structure : {r.id} : enfermement absent ou invalide (faible / moyen / élevé)")
        elif lock in {"moyen", "élevé", "eleve"} and empty(r.get("stratégie de sortie")):
            gaps.append(f"structure : {r.id} : enfermement {lock} sans stratégie de sortie")
        cycle = norm(r.get("cycle de vie"))
        if cycle not in _LIFECYCLE:
            gaps.append(f"structure : {r.id} : cycle de vie absent ou invalide")
        support = r.get("fin de support")
        end = parse_date(support)
        if not support:
            gaps.append(f"structure : {r.id} : fin de support non renseignée")
        elif end is None and norm(support) not in _EMPTY:
            gaps.append(f"structure : {r.id} : fin de support illisible « {support} » (AAAA-MM-JJ ou « aucune »)")
        obsolete = cycle in _MIGRATING or (end is not None and end <= add_months(now, _SUPPORT_HORIZON_MONTHS))
        if obsolete and r.id not in ea.refs_in(covered):
            gaps.append(f"structure : {r.id} : obsolescence sans transition EA-R (cycle {cycle or '?'}, fin de support {support or '?'})")
    # écart baseline / cible
    transitions = {r.id for r in doc.by_kind("EA-R")}
    for r in doc.by_kind("EA-T"):
        gap = norm(r.get("écart"))
        if r.get("couche") not in ea.LAYERS:
            gaps.append(f"structure : {r.id} : couche absente ou invalide ({', '.join(ea.LAYERS)})")
        if gap not in _GAPS:
            gaps.append(f"structure : {r.id} : écart absent ou invalide")
        elif gap in {"accepté", "accepte"}:
            if empty(r.get("motif")):
                gaps.append(f"structure : {r.id} : écart accepté sans motif")
        elif gap not in {"conservé", "conserve"}:
            if not set(ea.refs_in(r.get("transition"))) & transitions:
                gaps.append(f"structure : {r.id} : écart {gap} sans transition EA-R existante")
    for r in doc.by_kind("EA-R"):
        if norm(r.get("horizon")) not in _HORIZONS:
            gaps.append(f"structure : {r.id} : horizon absent ou invalide (court / moyen / long)")
    # dérogations
    for r in doc.by_kind("DER"):
        target = r.get("entrée dérogée")
        if target not in ids:
            gaps.append(f"structure : {r.id} : entrée dérogée « {target or 'vide'} » introuvable")
        for col in ("projet", "approbateur", "issue", "échéance"):
            if empty(r.get(col)):
                gaps.append(f"structure : {r.id} : {col} non renseigné")
        due = parse_date(r.get("échéance"))
        if r.get("échéance") and due is None:
            gaps.append(f"structure : {r.id} : échéance illisible « {r.get('échéance')} »")
        if due is not None and due < now and norm(r.get("état")) not in _CLOSED:
            gaps.append(f"structure : {r.id} : dérogation expirée le {due.isoformat()}")
        if target.startswith("EA-S") and empty(r.get("mesure compensatoire")):
            gaps.append(f"structure : {r.id} : dérogation sur {target} sans mesure compensatoire")
    # front-matter : version, revue périodique, sensibilité, historique
    fm = doc.front
    for key in ("version", "revue", "sensibilite"):
        if not fm.get(key):
            gaps.append(f"structure : front-matter sans `{key}`")
    reviewed = parse_date(fm.get("revue", ""))
    try:
        months = int(fm.get("revue_max_mois", "12"))
    except ValueError:
        months = 12
        gaps.append("structure : `revue_max_mois` illisible (entier attendu)")
    if reviewed is not None and now > add_months(reviewed, months):
        gaps.append(f"structure : revue périodique dépassée (dernière revue {reviewed.isoformat()}, maximum {months} mois)")
    if not doc.has_history:
        gaps.append("structure : section « Historique » absente")
    return gaps


def reading(doc: ea.Ae, charge: dict) -> list[str]:
    gaps: list[str] = []
    if charge.get("fichier") != ea.AE_NAME:
        gaps.append(f"lecture : `fichier` de la preuve ({charge.get('fichier', 'absent')}) ≠ {ea.AE_NAME}")
    if norm(charge.get("client", "")) != norm(str(doc.front.get("client", ""))):
        gaps.append("lecture : `client` de la preuve ≠ client de l'AE")
    layers = charge.get("couches", [])
    if not layers:
        gaps.append("lecture : aucune couche déclarée : confirmer qu'aucune couche n'est touchée par la demande")
    bad = [c for c in layers if c not in ea.LAYERS]
    gaps += [f"lecture : couche inconnue « {c} »" for c in bad]
    loaded = {e.get("ref"): e.get("empreinte") for e in charge.get("elements", [])}
    required: dict[str, str] = {ref: doc.rubrics[ref] for ref in ea.ALWAYS if ref in doc.rubrics}
    for ref in charge.get("rubriques", []):
        if ref in doc.rubrics and ref in ea.ON_DEMAND:
            required[ref] = doc.rubrics[ref]
        else:
            gaps.append(f"lecture : rubrique demandée « {ref} » inconnue ou non chargeable à la demande")
    for kind in ("EA-T", "EA-K"):
        if kind in required:
            continue
        for r in doc.by_kind(kind):
            if r.get("couche") in layers:
                required[r.id] = r.fingerprint
    for ref, current in required.items():
        got = loaded.get(ref)
        if got is None:
            gaps.append(f"lecture : sujet non relu : {ref}")
        elif got != current:
            gaps.append(f"lecture : {ref} relu avant sa dernière modification (empreinte périmée)")
    known = set(doc.rubrics) | doc.ids()
    gaps += [f"lecture : élément chargé inconnu « {ref} »" for ref in loaded if ref not in known]
    return gaps


def diagrams(doc: ea.Ae, client_dir: Path, charge: dict) -> list[str]:
    gaps: list[str] = []
    recorded = {e.get("fichier"): e.get("empreinte") for e in charge.get("diagrammes", [])}
    for r in doc.by_kind("EA-D"):
        rel = r.get("fichier")
        if not rel.startswith(ea.DIAGRAM_DIR + "/") or not rel.endswith(".html"):
            gaps.append(f"diagrammes : {r.id} : chemin hors `{ea.DIAGRAM_DIR}/*.html` « {rel or 'vide'} »")
            continue
        path = ea.confined(client_dir, rel)
        if path is None:
            gaps.append(f"diagrammes : {r.id} : chemin refusé (lien symbolique ou hors du client) « {rel} »")
            continue
        if not path.is_file():
            gaps.append(f"diagrammes : {r.id} : fichier absent « {rel} »")
            continue
        if path.stat().st_size > ea.MAX_DIAGRAM_BYTES:
            gaps.append(f"diagrammes : {r.id} : taille supérieure à {ea.MAX_DIAGRAM_BYTES} octets")
            continue
        data = path.read_bytes()
        actual = ea.sha(data)
        found = ea.diagram_findings(data.decode("utf-8", errors="replace"))
        if found:
            gaps.append(f"diagrammes : {r.id} : motifs interdits (non autoportant) : {', '.join(found)}")
        declared = r.get("empreinte").lower().removeprefix("sha256:")
        if declared != actual:
            gaps.append(f"diagrammes : {r.id} : empreinte déclarée ≠ empreinte du fichier (diagramme modifié depuis la finalisation)")
        if recorded.get(rel) != actual:
            gaps.append(f"diagrammes : {r.id} : empreinte absente de la preuve de chargement ou périmée")
    return gaps


def run(ctx: Ctx) -> list[Result]:
    root = ctx.root.resolve()
    client_dir = root.parent
    proofs = [t for t in ctx.targets if t.endswith("/" + ea.CHARGE_NAME)]
    if not proofs:
        where = f"{review.REVIEW_DIR}/<issue>/{ea.CHARGE_NAME}"
        return [Result(ID, where, UNAVAILABLE, f"indisponible : {where} absent, aucun chargement prouvé")]
    try:
        doc = ea.read_ae(client_dir)
    except ea.EaError as exc:
        return [Result(ID, p, UNAVAILABLE, f"indisponible : {exc}") for p in proofs]
    results: list[Result] = []
    for proof in proofs:
        try:
            charge = ea.parse_charge(ctx.text(proof))
        except ea.EaError as exc:
            results.append(Result(ID, proof, UNAVAILABLE, f"indisponible : {exc}"))
            continue
        gaps = reading(doc, charge) + structure(doc) + diagrams(doc, client_dir.resolve(), charge)
        results.append(res(ID, proof, gaps, "conforme", "écart de lecture, de structure ou de diagramme"))
    return results


if __name__ == "__main__":
    from sensorlib.standalone import main

    sys.exit(main(ID))
