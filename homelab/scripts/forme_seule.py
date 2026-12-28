#!/usr/bin/env python3
"""Prouve qu'une modification d'un livrable est de forme seule.

`python3 homelab/scripts/forme_seule.py <version validée> <nouvelle version>`

Terraform : `terraform fmt` donne le même résultat sur les deux versions.
YAML : mêmes données (types compris) et mêmes commentaires.
Codes : 0 forme seule, 1 modification de fond, 2 preuve impossible (à traiter comme une modification de fond).
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sensorlib import outillage  # noqa: E402


def _terraform(before: Path, after: Path) -> bool:
    binary = outillage._binary("terraform")
    with tempfile.TemporaryDirectory() as tmp:
        out = []
        for i, source in enumerate((before, after)):
            copy = Path(tmp) / f"{i}{after.suffix}"
            shutil.copyfile(source, copy)
            proc = subprocess.run([binary, "fmt", str(copy)], capture_output=True, text=True, timeout=outillage.TIMEOUT)
            if proc.returncode != 0:
                raise outillage.Indisponible("terraform fmt en échec")
            out.append(copy.read_bytes())
    return out[0] == out[1]


def _yaml(text: str):
    """(données, commentaires) ; les clés dupliquées et les étiquettes inconnues sont refusées."""
    try:
        import yaml
    except ImportError:
        raise outillage.Indisponible("PyYAML requis")

    class Loader(yaml.SafeLoader):
        def construct_mapping(self, node, deep=False):
            keys = [k.value for k, _ in node.value if isinstance(k, yaml.ScalarNode) and k.value != "<<"]
            if len(keys) != len(set(keys)):
                raise outillage.Indisponible("clé dupliquée")
            return super().construct_mapping(node, deep)

    Loader.add_constructor("tag:yaml.org,2002:map", lambda loader, node: loader.construct_mapping(node, deep=True))
    try:
        documents = list(yaml.load_all(text, Loader=Loader))
        if _size(documents, {}) > MAX_NODES:
            raise outillage.Indisponible("structure trop grande une fois les alias dépliés")
        data = [_typed(doc) for doc in documents]
        # Les commentaires sont les seuls `#` situés entre deux jetons du scanner.
        comments, end = [], 0
        for token in yaml.scan(text, Loader=yaml.SafeLoader):
            start = token.start_mark.index
            if start > end:
                comments += [ln[ln.index("#"):].rstrip() for ln in text[end:start].split("\n") if "#" in ln]
            end = max(end, token.end_mark.index)
    except (yaml.YAMLError, RecursionError) as exc:
        raise outillage.Indisponible(f"YAML illisible ({type(exc).__name__})")
    return data, comments


MAX_NODES = 100_000


def _size(value, seen: dict[int, int]) -> int:
    """Nombre de nœuds après dépliage des alias, calculé sans les déplier ; une boucle dépasse la borne."""
    if not isinstance(value, (dict, list)):
        return 1
    if id(value) not in seen:
        seen[id(value)] = MAX_NODES + 1
        children = [*value.keys(), *value.values()] if isinstance(value, dict) else value
        seen[id(value)] = 1 + sum(_size(child, seen) for child in children)
    return seen[id(value)]


def _typed(value):
    """Forme comparable qui distingue `1`, `1.0`, `true` et `"1"` ; l'ordre des clés est libre."""
    if isinstance(value, dict):
        return ("map", sorted(((_typed(k), _typed(v)) for k, v in value.items()), key=repr))
    if isinstance(value, list):
        return ("list", [_typed(v) for v in value])
    return (type(value).__name__, repr(value))


def form_only(before: Path, after: Path) -> bool:
    kind = outillage.kind_of(after.name)
    if kind is None or outillage.kind_of(before.name) != kind:
        raise outillage.Indisponible("type de fichier sans preuve de forme seule")
    if kind == "terraform":
        return _terraform(before, after)
    return _yaml(before.read_text(encoding="utf-8")) == _yaml(after.read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Prouve qu'une modification est de forme seule.")
    ap.add_argument("avant")
    ap.add_argument("apres")
    args = ap.parse_args(argv)
    try:
        same = form_only(Path(args.avant), Path(args.apres))
    except (outillage.Indisponible, OSError, UnicodeDecodeError, subprocess.TimeoutExpired) as exc:
        print(f"⛔ preuve impossible : {exc} — modification de fond")
        return 2
    print("✅ forme seule" if same else "⚠️ modification de fond")
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())
