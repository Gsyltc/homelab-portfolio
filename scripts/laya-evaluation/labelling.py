"""Étiquettes OIDC proposées pour validation humaine : terme, drapeaux, appui.

Seule une relecture humaine valide : la proposition sert de point de départ.
"""

from __future__ import annotations

import re
from typing import Any

OIDC_TERMS = re.compile(r"oidc|openid", re.IGNORECASE)
PAID_HINT = re.compile(r"enterprise|paid|premium|\bpro\b|licen[sc]e|payant|not included|cloud only", re.IGNORECASE)
NEGATION_HINT = re.compile(r"not (?:supported|available|included)|unsupported|n'est pas|non support|no (?:oidc|openid|sso)", re.IGNORECASE)


def label_candidate(text: str, shown: str, pattern: str | None = None) -> dict[str, Any]:
    """Étiquette proposée pour « la documentation décrit-elle la fonctionnalité ? » (OIDC par défaut).

    Seule une relecture humaine valide : la proposition sert de point de départ.
    `a_verifier` : une seule mention, offre payante ou négation voisine du terme.
    """
    terms = re.compile(pattern, re.IGNORECASE) if pattern else OIDC_TERMS
    hits = list(terms.finditer(text))
    counts: dict[str, int] = {"termes": len(hits)}
    if pattern is None:
        counts["oauth"] = len(re.findall(r"oauth", text, re.IGNORECASE))
        counts["sso"] = len(re.findall(r"\bsso\b|single sign", text, re.IGNORECASE))
    if not hits:
        return {"proposition": "non", "drapeaux": [], "occurrences": counts, "appui": "", "dans_extrait": False}
    first = hits[0]
    window = text[max(0, first.start() - 160): first.end() + 200]
    flags = []
    if len(hits) == 1:
        flags.append("une_seule_mention")
    if PAID_HINT.search(window):
        flags.append("edition_payante_possible")
    if NEGATION_HINT.search(window):
        flags.append("negation_possible")
    if not terms.search(shown):
        flags.append("hors_extrait")
    return {
        "proposition": "oui", "drapeaux": flags, "occurrences": counts,
        "appui": re.sub(r"\s+", " ", window).strip(), "dans_extrait": bool(terms.search(shown)),
    }


def labels_report(items: list[dict[str, Any]], title: str = "OIDC") -> str:
    out = [f"# Étiquettes {title} à valider", "",
           "Question posée à la documentation. Étiquette = ce que dit la page, pas le déploiement.",
           "Corriger la colonne **Validée** (oui / non / ?) ; les drapeaux signalent les cas à relire en priorité.", "",
           "| Stack | Question | Proposée | Validée | Drapeaux | Occurrences | Appui |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for item in items:
        occurrences = ", ".join(f"{key} {value}" for key, value in item["occurrences"].items())
        appui = item["appui"][:170].replace("|", "/")
        out.append(f"| {item['stack']} | {item.get('question', '-')} | {item['proposition']} | {item.get('validee') or ''} | "
                   f"{', '.join(item['drapeaux']) or '-'} | {occurrences} | {appui} |")
    return "\n".join(out) + "\n"
