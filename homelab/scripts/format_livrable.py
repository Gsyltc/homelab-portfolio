#!/usr/bin/env python3
"""Formateur des livrables d'un producteur.

`python3 homelab/scripts/format_livrable.py --type <compose|terraform|ansible> --root <projet> --path <fichier>...`

Formate les fichiers sur place et note l'exécution dans `outillage-<type>.json`, à côté d'eux.
Sortie : un objet JSON. Codes : 0 formaté, 2 usage, 3 indisponible.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sensorlib import outillage  # noqa: E402


def parser(description: str) -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=description)
    ap.add_argument("--type", required=True, choices=outillage.TYPES)
    ap.add_argument("--root", required=True)
    ap.add_argument("--path", required=True, nargs="+")
    return ap


def main(argv: list[str] | None = None) -> int:
    args = parser("Formate les livrables d'un type.").parse_args(argv)
    root = Path(args.root).resolve()
    try:
        paths = [outillage.resolve(root, p, args.type) for p in args.path]
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2
    results, code = [], 0
    for path in paths:
        entry = {"fichier": path.relative_to(root).as_posix()}
        try:
            before = outillage.sha256(path)
            outillage.format_file(args.type, root, path)
            outillage.record(path, args.type, "format")
            entry.update(verdict="formate", modifie=before != outillage.sha256(path), sha256=outillage.sha256(path))
        except outillage.Indisponible as exc:
            entry.update(verdict="indisponible", motif=outillage.clean(str(exc)))
            code = 3
        results.append(entry)
    print(json.dumps({"type": args.type, "resultats": results}, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
