#!/usr/bin/env python3
"""Sensor `traceability` — applique le bloc `checks` de `core/sensors/sensors/traceability.md`.

Lit le registre des besoins et exigences (`documentation/03-besoins_affaires_exigences.md`) et sa
matrice de traçabilité : identifiants uniques, MoSCoW et domaine, besoin ↔ exigence, lignes de matrice
complètes, renvois (ADR, `EA-…`, spécifications, chapitres) qui se résolvent, comptes couverts / total.

Exécution seule : `python3 core/scripts/sensors/traceability.py --root <projet> [--path <fichier>...] [--format json]`
(advisory : code retour 0 ; `--strict` renvoie 1 en cas d'écart ou de ⛔, usage CI).
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sensorlib import registre  # noqa: E402
from sensorlib.common import GAP, OK, UNAVAILABLE, Result  # noqa: E402
from sensorlib.context import Ctx, ADR_PATH  # noqa: E402


ID = "traceability"

_MOSCOW_TXT = "Must, Should, Could ou Won't"


def _registre_gaps(reg: registre.Registre) -> list[str]:
    gaps = [f"{d} : identifiant dupliqué" for d in reg.duplicates]
    for e in reg.entries.values():
        where = f"{e.id} (ligne {e.line})"
        if e.type != e.kind:
            gaps.append(f"{where} : type « {e.type or 'absent'} » ≠ {e.kind}")
        if not e.title:
            gaps.append(f"{where} : intitulé absent")
        if not e.moscow:
            gaps.append(f"{where} : priorité MoSCoW absente ou invalide ({_MOSCOW_TXT})")
        if e.domaine not in registre.DOMAINES:
            gaps.append(f"{where} : domaine absent ou invalide ({', '.join(registre.DOMAINES)})")
        if not e.statut:
            gaps.append(f"{where} : statut absent ou invalide ({', '.join(registre.STATUTS)})")
        if not e.active:
            continue
        if e.kind == "EX":
            if not e.parents:
                gaps.append(f"{where} : exigence sans besoin amont (colonne Parent)")
            for p in e.parents:
                parent = reg.entries.get(p)
                if parent is None or parent.kind != "BA":
                    gaps.append(f"{where} : parent {p} inconnu ou n'est pas un besoin")
                elif not parent.active:
                    gaps.append(f"{where} : parent {p} retiré")
        elif not any(c.active for c in reg.children(e.id)):
            gaps.append(f"{where} : besoin sans exigence active")
    return gaps


def _matrix_gaps(root: Path, reg: registre.Registre, cov: registre.Coverage, sweep: bool) -> list[str]:
    gaps: list[str] = []
    seen: dict[str, int] = {}
    for row in reg.matrix:
        unknown = [i for i in row.ids if i not in reg.entries]
        if unknown:
            gaps.append(f"matrice ligne {row.line} : identifiant inconnu du registre : {', '.join(unknown)}")
        ex = [i for i in row.ids if i.startswith("EX-") and i in reg.entries]
        if not ex:
            gaps.append(f"matrice ligne {row.line} : aucune exigence (une ligne par exigence)")
        for i in ex:
            seen[i] = seen.get(i, 0) + 1
    gaps += [f"{i} : {n} lignes de matrice (une ligne par exigence)" for i, n in sorted(seen.items()) if n > 1]
    for ident, reasons in sorted(cov.uncovered.items()):
        if reg.entries[ident].kind != "EX":
            continue
        if reasons == ["aucune ligne de matrice"]:
            if sweep:
                gaps.append(f"{ident} : aucune ligne de matrice (exigence non couverte)")
        else:
            gaps += [f"{ident} : ligne de matrice incomplète : {r}" for r in reasons]
    gaps += cov.declared_mismatch
    return gaps


def _adr_gaps(root: Path, reg: registre.Registre, ctx: Ctx) -> list[str]:
    cited = {n for r in reg.matrix for m in registre.ADR_RE.finditer(r.get("Solution")) for n in [m.group(1) or m.group(2)]}
    gaps = []
    for rel in (t for t in ctx.targets if ADR_PATH.match(t)):
        number = Path(rel).name[:4]
        if registre.adr_status(root, number) != "Accepted" or number in cited:
            continue
        if not registre.FIND_RE.search(ctx.text(rel)):
            gaps.append(f"{rel} : décision sans besoin ni exigence amont, absente de la matrice (orphelin dérivé)")
    return gaps


def run(ctx: Ctx) -> list[Result]:
    try:
        reg = registre.read_registre(ctx.root)
    except registre.RegistreError as exc:
        return [Result(ID, registre.REGISTRE_REL, UNAVAILABLE, f"indisponible : {exc} (fail closed)")]
    if not reg.entries:
        return [Result(ID, registre.REGISTRE_REL, UNAVAILABLE, "indisponible : aucune entrée BA-… / EX-… dans le registre (fail closed)")]
    cov = registre.coverage(ctx.root, reg)
    gaps = _registre_gaps(reg) + _matrix_gaps(ctx.root, reg, cov, sweep=not ctx.explicit) + _adr_gaps(ctx.root, reg, ctx)
    totals = registre.counts_text(cov)
    note = f" ; {cov.opaque_links} lien(s) Structurizr non vérifiable(s)" if cov.opaque_links else ""
    if gaps:
        return [Result(ID, registre.REGISTRE_REL, GAP, f"maillon manquant / orphelin : {len(gaps)} point(s) ; couverts / total : {totals}{note}", gaps)]
    return [Result(ID, registre.REGISTRE_REL, OK, f"chaîne tracée ; couverts / total : {totals}{note}")]


if __name__ == "__main__":
    from sensorlib.standalone import main

    sys.exit(main(ID))
