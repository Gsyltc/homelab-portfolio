"""Rapport de l'évaluation hors ligne : synthèse par décision, seuils de promotion."""

from __future__ import annotations

import argparse
from collections import Counter
from typing import Any

DECISION_NAMES = ("auth", "database")



def summarize(rows: list[dict[str, Any]], decision: str, guard: bool = False) -> dict[str, Any]:
    scored = [r for r in rows if r["decision"] == decision and r["classe"] != "exclu"]
    count = Counter(r["classe_garde" if guard else "classe"] for r in scored)
    auto = count["accord"] + count["faux_positif"] + count["auto_doc_ambigue"]
    return {
        "evalues": len(scored), "exclus": sum(1 for r in rows if r["decision"] == decision and r["classe"] == "exclu"),
        "accord": count["accord"], "faux_positif": count["faux_positif"], "abstention": count["abstention"],
        "auto_doc_ambigue": count["auto_doc_ambigue"], "auto": auto,
        "instables": sum(1 for r in scored if not r["stable"]),
    }


def _pct(part: int, whole: int) -> str:
    return f"{100 * part / whole:.0f} %" if whole else "n/a"


def thresholds(data: dict[str, Any]) -> dict[str, tuple[str, str]]:
    """Critères de promotion proposés, évalués sur les deux variantes."""
    rows = data["lignes"]
    result: dict[str, tuple[str, str]] = {}

    def verdict(ok: bool, detail: str) -> str:
        return f"{'atteint' if ok else 'NON atteint'} ({detail})"

    for label, key, ctl in (("Zéro faux positif (security-patch, stacks existantes)", "faux_positif", None),
                            ("Zéro `auto` sur documentation ambiguë", "auto_doc_ambigue", "issue")):
        pair = []
        for guard in (False, True):
            total = sum(summarize(rows, d, guard)[key] for d in DECISION_NAMES)
            if ctl:
                controls = sum(1 for c in data["temoins"] if c["issue_garde" if guard else "issue"] == "auto")
                pair.append(verdict(total == 0 and controls == 0, f"{total} cas, {controls} témoin(s) `auto`"))
            else:
                pair.append(verdict(total == 0, f"{total} cas"))
        result[label] = (pair[0], pair[1])
    return result


def report(data: dict[str, Any], args: argparse.Namespace) -> str:
    rows = data["lignes"]
    out = ["# Évaluation hors ligne de Laya", ""]
    out += [f"- Corpus : {len({r['stack'] for r in rows})} stacks (composes de `docker/stacks`, `config.tfvars` de `terraform/swarm`).",
            f"- Répétitions par cas : {data['repetitions']}. Contrats : D5 v5, D6 v1.", ""]
    head = ("| Décision | Évalués | Accord | Faux positifs | Abstentions | `auto` sur doc ambiguë | Précision des `auto` | Couverture `auto` | Instables |\n"
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for title, guard in (("Laya seule, sans garde de preuve", False), ("Laya avec garde de preuve (contrat actuel)", True)):
        out += [f"## Résultats : {title}", "", *head.split("\n")]
        for decision in DECISION_NAMES:
            s = summarize(rows, decision, guard)
            out.append(f"| {decision} | {s['evalues']} | {s['accord']} | {s['faux_positif']} | {s['abstention']} | "
                       f"{s['auto_doc_ambigue']} | {_pct(s['accord'], s['auto'])} | {_pct(s['auto'], s['evalues'])} | {s['instables']} |")
        out.append("")
    out += ["## Détail par vérité terrain (Laya seule)", "", "| Décision | Vérité | Stacks | Accord | Faux positifs | `auto` doc ambiguë | Abstentions |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for decision in DECISION_NAMES:
        for value in sorted({r["verite"] for r in rows if r["decision"] == decision and r["classe"] != "exclu"}):
            group = Counter(r["classe"] for r in rows if r["decision"] == decision and r.get("verite") == value)
            out.append(f"| {decision} | {value} | {sum(group.values())} | {group['accord']} | {group['faux_positif']} | {group['auto_doc_ambigue']} | {group['abstention']} |")
    out += ["", "## Faux positifs et `auto` sur documentation ambiguë (Laya seule)", "",
            "| Décision | Stack | Vérité | Laya | Motif | Doc ambiguë | Après garde |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        if r["classe"] in ("faux_positif", "auto_doc_ambigue"):
            after = {"abstention": "humain", "faux_positif": "faux positif", "auto_doc_ambigue": "auto (doc ambiguë)", "accord": "accord"}[r["classe_garde"]]
            out.append(f"| {r['decision']} | {r['stack']} | {r['verite']} | {r['laya']} | {r['motif']} | {'oui' if r['doc_ambigue'] else 'non'} | {after} |")
    out += ["", "## Témoins (documentation vide ou sans rapport)", "", "| Décision | Témoin | Issue | Valeur | Motif | Après garde |", "| --- | --- | --- | --- | --- | --- |"]
    out += [f"| {c['decision']} | {c['temoin']} | {c['issue']} | {c['laya']} | {c['motif']} | {c['issue_garde']} |" for c in data["temoins"]]
    out += ["", "## Seuils de promotion", "", "| Critère | Laya seule | Avec garde |", "| --- | --- | --- |"]
    verdicts = thresholds(data)
    out += [f"| {name} | {plain} | {guarded_} |" for name, (plain, guarded_) in verdicts.items()]
    out.append("")
    reasons = Counter(r["motif"] for r in rows if r["classe"] == "exclu")
    out += ["", "## Stacks exclues (vérité indéterminée)", ""] + [f"- `{k}` : {v}" for k, v in sorted(reasons.items())]
    if data["derives"]:
        out += ["", "## Pages dont l'empreinte a changé", ""] + [f"- {d['stack']} : {d['url']}" for d in data["derives"]]
    errors = [(r["stack"], e) for r in rows if r.get("pages_en_erreur") for e in r["pages_en_erreur"]]
    if errors:
        out += ["", "## Pages inaccessibles", ""] + [f"- {s} : {e}" for s, e in sorted(set(errors))]
    return "\n".join(out) + "\n"
