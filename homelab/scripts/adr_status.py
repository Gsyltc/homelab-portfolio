#!/usr/bin/env python3
"""Précondition du Cadrage : l'ADR de service désignée est `Accepted`.

  adr_status.py --root <WORK_DIRECTORY> --adr <chemin de l'ADR>

Code retour : 0 `Accepted` ; 1 autre statut ; 2 ADR illisible, mal placée, sans front matter ou sans statut unique.
Seul `0` autorise à continuer. Lecture seule. Python >= 3.9, bibliothèque standard.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "sensors"))

from adr_service_sections import STATUSES, check_location, split_front  # noqa: E402
from sensorlib.common import code_mask, strip_comments, unterminated_fence  # noqa: E402

STATUS_TITLE_RE = re.compile(r"^ {0,3}##\s+Status\s*$")
ANY_STATUS_TITLE_RE = re.compile(r"^\s*##\s+Status\s*$")  # compte aussi les titres en retrait
RAW_HTML_RE = re.compile(r"\s*<(?:pre|script|style|textarea)(?![\w-])", re.I)  # bloc HTML : titres non rendus


def status_of(body: str) -> str | None:
    """Valeur de l'unique `## Status` ; None si ambigu. Un titre cité (code, commentaire) compte aussi."""
    lines = body.split("\n")
    found = [i for i, ln in enumerate(lines) if ANY_STATUS_TITLE_RE.match(ln)]
    if len(found) != 1 or unterminated_fence(lines) is not None:
        return None
    start = found[0]
    visible = strip_comments(body).split("\n")
    if any(RAW_HTML_RE.match(ln) for ln, code in zip(visible[:start], code_mask(lines)) if not code):
        return None
    if code_mask(lines)[start] or not STATUS_TITLE_RE.match(visible[start]) or any("<!--" in ln for ln in visible):
        return None
    value = []
    for line in visible[start + 1:]:
        if line.startswith("## "):
            break
        value.append(line)
    return "\n".join(value).strip()


def check(root: Path, adr: Path) -> tuple[int, str]:
    base = (root / "architecture" / "decisions").resolve()
    path = (adr if adr.is_absolute() else root / adr).resolve()
    if base not in path.parents:
        return 2, "ADR hors de `architecture/decisions/`"
    if check_location(path) or not path.is_file():
        return 2, "emplacement : attendu `architecture/decisions/<domaine>/<service>/NNNN-slug.md`"
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return 2, "ADR illisible"
    front, body = split_front(text)
    if front is None:
        return 2, "front matter absent"
    status = status_of(body)
    if status not in STATUSES:
        return 2, "`## Status` absent, multiple, invalide ou bloc de code non refermé"
    return (0 if status == "Accepted" else 1), f"Status : {status}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", required=True, type=Path, help="${WORK_DIRECTORY}")
    ap.add_argument("--adr", required=True, type=Path, help="chemin de l'ADR de service")
    args = ap.parse_args(argv)
    code, message = check(args.root, args.adr)
    print(message if code == 0 else f"{message} : ne rien engager")
    return code


if __name__ == "__main__":
    sys.exit(main())
