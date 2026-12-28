#!/usr/bin/env python3
"""Outil de lint des livrables d'un producteur (lecture seule sur les livrables).

`python3 homelab/scripts/lint_livrable.py --type <compose|terraform|ansible> --root <projet> --path <fichier>...`

Note l'exécution dans `outillage-<type>.json`. Sortie : un objet JSON.
Codes : 0 conforme, 1 écart, 2 usage, 3 indisponible.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from format_livrable import parser  # noqa: E402
from sensorlib import outillage  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    args = parser("Vérifie le formatage des livrables d'un type.").parse_args(argv)
    root = Path(args.root).resolve()
    try:
        paths = [outillage.resolve(root, p, args.type) for p in args.path]
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2
    results, code = [], 0
    for path in paths:
        entry = {"fichier": path.relative_to(root).as_posix(), "sha256": outillage.sha256(path)}
        try:
            gaps = outillage.lint_file(args.type, root, path)
            outillage.record(path, args.type, "lint")
            entry.update(verdict="ecart" if gaps else "conforme", ecarts=[outillage.clean(g) for g in gaps])
            code = max(code, 1 if gaps else 0)
        except outillage.Indisponible as exc:
            entry.update(verdict="indisponible", motif=outillage.clean(str(exc)))
            code = 3
        results.append(entry)
    print(json.dumps({"type": args.type, "resultats": results}, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
