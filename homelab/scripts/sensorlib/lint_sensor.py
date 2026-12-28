"""Contrôle de passage commun aux sensors `lint-<type>` : outils exécutés sur la version, lint conforme."""

from __future__ import annotations

from . import outillage
from .common import UNAVAILABLE, Result
from .context import Ctx, no_scope, res


def check(sensor: str, type_: str, ctx: Ctx) -> list[Result]:
    results: list[Result] = []
    for rel in ctx.targets:
        if outillage.kind_of(rel) != type_:
            if ctx.explicit:
                results.append(Result(sensor, rel, UNAVAILABLE, f"indisponible : n'est pas un livrable {type_}"))
            continue
        try:
            path = outillage.resolve(ctx.root, rel, type_)
            entry = outillage.read_record(path, type_).get(path.name)
            entry = entry if isinstance(entry, dict) else {}
            digest = outillage.sha256(path)
            gaps = [f"{label} non exécuté sur cette version" for step, label in
                    (("format", "formateur"), ("lint", "outil de lint")) if entry.get(step) != digest]
            gaps += outillage.check_format(type_, ctx.root.resolve(), path)
            gaps += [outillage.clean(g) for g in outillage.lint_file(type_, ctx.root.resolve(), path)]
        except (outillage.Indisponible, ValueError, OSError) as exc:
            results.append(Result(sensor, rel, UNAVAILABLE, f"indisponible : {outillage.clean(str(exc))}"))
            continue
        results.append(res(sensor, rel, gaps, "outils exécutés et formatage conforme", "production non conforme"))
    return results or no_scope(sensor, f"aucun livrable {type_}")
