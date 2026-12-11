"""Extrait déterministe de la documentation pour Laya, centré sur les termes de preuve du contrat.

Une fenêtre par groupe de termes (champ ``preuve`` de chaque question, plus ``extrait_contexte``), prises
à tour de rôle : un groupe très présent ne chasse pas les autres. Même texte, même extrait.

Plafond : ``$LAYA_EXCERPT_MAX`` (défaut 6 000 caractères), borné à 10 000. Mesures (hôte de 8 Go,
checkpoint ``multilingual``, cinq questions) : pointe mémoire de 2,3 Go à 3 000 caractères, 2,6 Go à 6 000,
2,7 Go à 10 000, 3,4 Go à 20 000. Si la mémoire disponible tombe sous 2 000 Mo, le plafond retombe à
3 000 caractères : le service ne doit jamais être arrêté par manque de mémoire.

Python >= 3.9, bibliothèque standard.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

WINDOW = 300  # caractères conservés autour de chaque terme
DEFAULT_MAX = 6_000
CEILING = 10_000
FLOOR = 3_000  # repli quand la mémoire est basse
LOW_MEMORY_MB = 2_000


def available_memory_mb() -> int | None:
    """Mémoire disponible (``MemAvailable``), ``None`` si illisible."""
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) // 1024
    except (OSError, ValueError, IndexError):
        pass
    return None


def excerpt_limit() -> int:
    """Plafond de l'extrait : configuré, borné, réduit si la mémoire disponible est basse."""
    try:
        configured = int(os.environ.get("LAYA_EXCERPT_MAX", DEFAULT_MAX))
    except ValueError:
        configured = DEFAULT_MAX
    limit = max(500, min(configured, CEILING))
    memory = available_memory_mb()
    if memory is not None and memory < LOW_MEMORY_MB:
        limit = min(limit, FLOOR)
    return limit


def ranked_windows(text: str, keywords: str) -> list[tuple[int, int]]:
    """Fenêtres autour des termes, fusionnées, les plus denses d'abord."""
    pattern = re.compile(keywords, re.IGNORECASE)
    spans: list[list[int]] = []
    for match in pattern.finditer(text):
        start, end = max(0, match.start() - WINDOW), min(len(text), match.end() + WINDOW)
        if spans and start <= spans[-1][1]:
            spans[-1][1] = max(spans[-1][1], end)
        else:
            spans.append([start, end])
    ranked = sorted(spans, key=lambda span: (-len(pattern.findall(text[span[0]:span[1]])), span[0]))
    return [(a, b) for a, b in ranked]


def excerpt_groups(text: str, patterns: list[str], limit: int | None = None) -> str:
    """Meilleure fenêtre de chaque groupe d'abord (tour de rôle), fusion, ordre du document, plafonné."""
    limit = limit or excerpt_limit()
    queues = [ranked_windows(text, pattern) for pattern in patterns if pattern]
    cap = max(limit // max(len(queues), 1), 2 * WINDOW + 50)  # part maximale d'une fenêtre : aucun groupe ne prend tout
    kept: list[list[int]] = []

    def total() -> int:
        return sum(b - a + 3 for a, b in kept)

    while any(queues) and total() < limit:
        for queue in queues:
            if not queue or total() >= limit:
                continue
            start, natural_end = queue.pop(0)
            end = min(natural_end, start + cap, start + limit - total())
            if end - start < 50 and end < natural_end:
                continue  # reste de budget trop court pour une fenêtre utile
            kept.append([start, end])
            kept.sort()
            merged: list[list[int]] = []
            for a, b in kept:
                if merged and a <= merged[-1][1]:
                    merged[-1][1] = max(merged[-1][1], b)
                else:
                    merged.append([a, b])
            kept = merged
    return "\n…\n".join(text[a:b] for a, b in kept)[:limit]


def focus_patterns(contract: dict[str, Any]) -> list[str]:
    """Groupes de termes : un par champ `preuve` du contrat, plus le contexte `extrait_contexte`."""
    patterns = [q["preuve"] for q in contract["questions"].values() if q.get("preuve")]
    context = contract.get("extrait_contexte")
    return patterns + ([context] if context else [])


def build_extract(contract: dict[str, Any], text: str, limit: int | None = None) -> str:
    """Extrait ciblé pour un contrat : vide si aucun terme n'est présent dans le texte."""
    return excerpt_groups(text, focus_patterns(contract), limit)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Affiche l'extrait ciblé d'une page pour un contrat de questions.")
    parser.add_argument("--contract", type=Path, required=True)
    parser.add_argument("--page", type=Path, action="append", required=True, help="texte de la page (répétable)")
    args = parser.parse_args(argv)
    try:
        contract = json.loads(args.contract.read_text(encoding="utf-8"))
        text = "\n\n".join(page.read_text(encoding="utf-8") for page in args.page)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        sys.stderr.write(f"laya_extract : {type(exc).__name__}\n")
        return 2
    sys.stdout.write(build_extract(contract, text) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
