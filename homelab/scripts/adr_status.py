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

from adr_service_sections import STATUSES, check_location, sections, split_front  # noqa: E402
from sensorlib.common import code_mask  # noqa: E402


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
    lines = body.split("\n")
    titles = [ln for ln, code in zip(lines, code_mask(lines)) if not code and re.match(r"^##\s+Status\s*$", ln)]
    status = sections(body).get("Status", "")
    if len(titles) != 1 or status not in STATUSES:
        return 2, "`## Status` absent, multiple ou invalide"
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
