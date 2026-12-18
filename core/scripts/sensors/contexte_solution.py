#!/usr/bin/env python3
"""Sensor `contexte-solution` — applique le bloc `checks` de `core/sensors/sensors/contexte-solution.md`.

Contrôle `couverture-solution.yaml` (répertoire de relecture `.a-valider/<issue>/`) contre le registre
des besoins et exigences, la preuve de chargement `contexte-registre.yaml` du même répertoire et
l'architecture d'entreprise du client : contexte chargé complet et à jour, identifiants existants et
chargés, issue de chaque entrée chargée, verdict de chaque `EA-P` et `EA-C` imposable.

Exécution seule : `python3 core/scripts/sensors/contexte_solution.py --root <projet> [--path <fichier>...] [--format json]`
(advisory : code retour 0 ; `--strict` renvoie 1 en cas d'écart ou de ⛔, usage CI).
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sensorlib import ea, registre, review  # noqa: E402
from sensorlib.common import UNAVAILABLE, Result, norm  # noqa: E402
from sensorlib.context import Ctx, res  # noqa: E402


ID = "contexte-solution"


def _items(d: dict, key: str) -> list[dict]:
    v = d.get(key, [])
    return v if isinstance(v, list) and all(isinstance(x, dict) for x in v) else []


def _loaded(reg: registre.Registre, proof: dict, touched: list[str]) -> tuple[list[str], dict]:
    """Écarts du contexte chargé : entrées touchées et voisines présentes, empreintes à jour."""
    gaps: list[str] = []
    elements = {e.get("ref"): e.get("empreinte") for e in _items(proof, "elements")}
    required = set(touched)
    for t in touched:
        required |= reg.neighbors(t)
    for ident in sorted(required):
        if ident not in elements:
            role = "touchée" if ident in touched else "voisine d'une entrée touchée"
            gaps.append(f"contexte : {ident} ({role}) non chargée")
    for ident, fp in sorted(elements.items()):
        entry = reg.entries.get(ident)
        if entry is None:
            gaps.append(f"contexte : {ident} chargée mais absente du registre actuel")
        elif entry.fingerprint != fp:
            gaps.append(f"contexte : {ident} relue avant sa dernière modification")
    if proof.get("touchees") is not None and set(proof.get("touchees", [])) != set(touched):
        gaps.append("contexte : entrées touchées de la preuve ≠ entrées touchées de la couverture")
    return gaps, elements


def _entries(couv: dict, elements: dict, reg: registre.Registre) -> list[str]:
    gaps: list[str] = []
    given: dict[str, str] = {}
    for it in _items(couv, "entrees"):
        ident, issue = it.get("id", ""), it.get("issue", "")
        if ident not in reg.entries:
            gaps.append(f"couverture : {ident or '(vide)'} cité mais inexistant dans le registre")
            continue
        if ident not in elements:
            gaps.append(f"couverture : {ident} cité mais non chargé")
        if issue not in registre.ISSUES:
            gaps.append(f"couverture : {ident} : issue « {issue or 'absente'} » invalide ({', '.join(registre.ISSUES)})")
        given[ident] = issue
    for ident in sorted(elements):
        if ident in reg.entries and ident not in given:
            gaps.append(f"couverture : {ident} chargée sans issue")
    return gaps


def _conformity(couv: dict, doc: ea.Ae) -> list[str]:
    gaps: list[str] = []
    verdicts: dict[str, dict] = {}
    for it in _items(couv, "conformite"):
        ref = it.get("ref", "")
        if ref not in doc.ids():
            gaps.append(f"conformité : {ref or '(vide)'} cité mais absent de l'architecture d'entreprise")
            continue
        v = it.get("verdict", "")
        if v not in registre.VERDICTS:
            gaps.append(f"conformité : {ref} : verdict « {v or 'absent'} » invalide ({', '.join(registre.VERDICTS)})")
        if v == "derogation" and it.get("der") not in doc.ids():
            gaps.append(f"conformité : {ref} : dérogation sans registre DER-nnn existant (clé `der`)")
        verdicts[ref] = it
    applicable = [r.id for r in doc.by_kind("EA-P")]
    applicable += [r.id for r in doc.by_kind("EA-C") if norm(r.get("Degré")) == "imposable"]
    gaps += [f"conformité : {i} imposable sans verdict" for i in applicable if i not in verdicts]
    return gaps


def _solution(couv: dict) -> list[str]:
    s = couv.get("solution")
    if not isinstance(s, dict) or not s:
        return ["solution : bloc `solution` absent (réutilisation, enfermement, obsolescence)"]
    gaps = []
    for key, allowed in (("reutilisation", registre.REUTILISATION), ("enfermement", registre.ENFERMEMENT)):
        if s.get(key) not in allowed:
            gaps.append(f"solution : {key} « {s.get(key, 'absent')} » invalide ({', '.join(allowed)})")
    if not s.get("obsolescence"):
        gaps.append("solution : obsolescence absente (`aucune` ou une transition EA-R-nnn)")
    return gaps


def run(ctx: Ctx) -> list[Result]:
    files = [t for t in ctx.targets if t.endswith("/" + registre.COUVERTURE_NAME)]
    if not files:
        where = f"{review.REVIEW_DIR}/<issue>/{registre.COUVERTURE_NAME}"
        return [Result(ID, where, UNAVAILABLE, f"indisponible : {where} absent, aucune couverture de la solution")]
    try:
        reg = registre.read_registre(ctx.root)
        doc = ea.read_ae(ctx.root.resolve().parent)
    except (registre.RegistreError, ea.EaError) as exc:
        return [Result(ID, f, UNAVAILABLE, f"indisponible : {exc}") for f in files]
    out: list[Result] = []
    for rel in files:
        proof_rel = str(Path(rel).with_name(registre.CHARGE_NAME).as_posix())
        if not ctx.exists(proof_rel):
            out.append(Result(ID, rel, UNAVAILABLE, f"indisponible : {proof_rel} absent, aucun chargement prouvé"))
            continue
        try:
            couv = registre.parse_flow(ctx.text(rel), "couverture-solution")
            proof = registre.parse_flow(ctx.text(proof_rel), "contexte-registre")
        except registre.RegistreError as exc:
            out.append(Result(ID, rel, UNAVAILABLE, f"indisponible : {exc}"))
            continue
        touched = couv.get("touchees", [])
        touched = touched if isinstance(touched, list) else []
        gaps = [f"couverture : {t} touchée mais inexistante dans le registre" for t in touched if t not in reg.entries]
        loaded_gaps, elements = _loaded(reg, proof, [t for t in touched if t in reg.entries])
        gaps += loaded_gaps + _entries(couv, elements, reg) + _conformity(couv, doc) + _solution(couv)
        out.append(res(ID, rel, gaps, "contexte chargé, identifiants existants, issues et verdicts complets",
                       "écart de contexte, d'identifiant, d'issue ou de verdict"))
    return out


if __name__ == "__main__":
    from sensorlib.standalone import main

    sys.exit(main(ID))
