"""Calibration du seuil de confiance : courbe seuil / couverture / précision sur étiquettes validées.

Un point = une stack étiquetée (`oui` / `non` : la documentation décrit-elle OIDC ?) et la
réponse de Laya à `oidc_disponible`. Règle « oui » : `noul` ≥ 0,5 et `answer_confidence`
≥ seuil ; avec garde de preuve, le terme doit aussi figurer dans l'extrait.
"""

from __future__ import annotations

from typing import Any

STEPS = (0.50, 0.60, 0.70, 0.80, 0.85, 0.90, 0.93, 0.95, 0.96, 0.97, 0.98, 0.99)


def is_yes(point: dict[str, Any], threshold: float, guard: bool) -> bool:
    """Laya décide « oui » à ce seuil ; la garde exige le terme de preuve dans l'extrait."""
    if guard and not point["preuve_trouvee"]:
        return False
    return point["noul"] >= 0.5 and point["answer_confidence"] >= threshold


def evaluate(points: list[dict[str, Any]], threshold: float, guard: bool) -> dict[str, Any]:
    positives = [p for p in points if p["label"] == "oui"]
    negatives = [p for p in points if p["label"] == "non"]
    true_yes = [p["stack"] for p in positives if is_yes(p, threshold, guard)]
    false_yes = [p["stack"] for p in negatives if is_yes(p, threshold, guard)]
    decided = len(true_yes) + len(false_yes)
    return {
        "seuil": threshold, "vrais_oui": len(true_yes), "faux_oui": len(false_yes),
        "oui_perdus": len(positives) - len(true_yes),
        "couverture": len(true_yes) / len(positives) if positives else None,
        "precision": len(true_yes) / decided if decided else None,
        "faux_oui_stacks": sorted(false_yes),
        "oui_perdus_stacks": sorted(p["stack"] for p in positives if p["stack"] not in true_yes),
    }


def proposal(points: list[dict[str, Any]], guard: bool) -> dict[str, Any] | None:
    """Plus bas seuil observé (ou palier) sans faux « oui » ; `None` si aucun n'y parvient."""
    candidates = sorted({*STEPS, *(round(p["answer_confidence"] + 0.005, 3) for p in points)})
    for threshold in candidates:
        if threshold > 1:
            break
        result = evaluate(points, threshold, guard)
        if result["faux_oui"] == 0:
            return result
    return None


def pct(value: float | None) -> str:
    return "n/a" if value is None else f"{100 * value:.0f} %"


REPORT_STEPS = (0.50, 0.80, 0.90, 0.95, 0.99)


def render(points: list[dict[str, Any]], checkpoint: str | None, title: str = "") -> str:
    """Rapport par question : courbe compacte, seuil minimal sans faux « oui », réserves."""
    questions = sorted({p["question"] for p in points}, key=lambda q: [p["question"] for p in points].index(q))
    out = [f"# Calibration du seuil de confiance {title}".rstrip(), "",
           f"- Checkpoint : `{checkpoint}`. Une ligne = une stack étiquetée ; « oui » = la documentation décrit la fonctionnalité.",
           "- Vrai « oui » : étiquette `oui` décidée `oui`. Faux « oui » : étiquette `non` décidée `oui`. Perdu : étiquette `oui` non décidée `oui`.",
           "- Réserve : les étiquettes `oui` reposent sur la présence du terme dans les pages, la garde de preuve est favorisée par construction. "
           "Les cas « terme présent, fonctionnalité absente » (négation, sommaire, offre payante) ne sont pas dans le corpus.", "",
           "## Synthèse au seuil 0,80", "",
           "| Question | « oui » | « non » | Sans garde : vrais / faux / perdus | Avec garde : vrais / faux / perdus | Étiquettes validées |",
           "| --- | --- | --- | --- | --- | --- |"]
    for question in questions:
        pts = [p for p in points if p["question"] == question]
        plain, guarded = evaluate(pts, 0.80, False), evaluate(pts, 0.80, True)
        yes = sum(1 for p in pts if p["label"] == "oui")
        validated = sum(1 for p in pts if p.get("validee"))
        out.append(f"| `{question}` | {yes} | {len(pts) - yes} | {plain['vrais_oui']} / {plain['faux_oui']} / {plain['oui_perdus']} | "
                   f"{guarded['vrais_oui']} / {guarded['faux_oui']} / {guarded['oui_perdus']} | {validated} / {len(pts)} |")
    for question in questions:
        pts = [p for p in points if p["question"] == question]
        out += ["", f"## `{question}`", "", "| Seuil | Sans garde : vrais / faux / perdus | Avec garde : vrais / faux / perdus |", "| --- | --- | --- |"]
        for threshold in REPORT_STEPS:
            a, b = evaluate(pts, threshold, False), evaluate(pts, threshold, True)
            out.append(f"| {threshold:.2f} | {a['vrais_oui']} / {a['faux_oui']} / {a['oui_perdus']} | {b['vrais_oui']} / {b['faux_oui']} / {b['oui_perdus']} |")
        for label, guard in (("Sans garde", False), ("Avec garde", True)):
            best = proposal(pts, guard)
            if best is None:
                out.append(f"- {label} : aucun seuil sans faux « oui ».")
            else:
                out.append(f"- {label} : seuil minimal sans faux « oui » **{best['seuil']:.2f}**, couverture {pct(best['couverture'])}, "
                           f"perdus : {', '.join(best['oui_perdus_stacks']) or 'aucun'}.")
        wrong = evaluate(pts, 0.80, False)["faux_oui_stacks"]
        if wrong:
            out.append(f"- Faux « oui » sans garde à 0,80 : {', '.join(wrong)}.")
    return "\n".join(out) + "\n"
