#!/usr/bin/env python3
"""Variables d'environnement ajoutées, supprimées ou modifiées entre deux fichiers déclaratifs amont.

  env_diff.py --avant F --apres F

Formats : `.env.example` (lignes `NOM=valeur`, y compris commentées) ou compose (`environment:` et `${NOM}`).
Sortie : les noms seuls, jamais les valeurs. Code retour : 0 ; 2 si le diff est indisponible (jamais lu comme
« aucun changement »). Lecture seule, contenu traité comme une donnée. Python >= 3.9, bibliothèque standard.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

MAX_BYTES = 200_000
MAX_LINE = 4_000
MAX_NAME = 64
NAME = r"[A-Za-z_][A-Za-z0-9_]*"
DOTENV_RE = re.compile(rf"^\s*(?:export\s+)?({NAME})=(.*)$")
COMMENTED_RE = re.compile(r"^\s*#\s?([A-Z_][A-Z0-9_]*)=(.*)$")
INTERPOLATION_RE = re.compile(rf"(?<!\$)\$(\{{?)({NAME})")
# Clé nue, entre guillemets ou en notation en ligne ; clé complexe `? clé`
UNREAD_RE = re.compile(r"""(?<![\w.-])["']?(?:env_file|extends|include)["']?\s*:|^(?:-\s*)?\?(?:\s|$)""")
HIDDEN_ENV_RE = re.compile(r"""["']environment["']\s*:|[{,]\s*environment\s*:""")
ESCAPED_KEY_RE = re.compile(r'"[^"\\]*\\[^"]*"\s*:')  # clé à échappement : nom réel non lu
ITEM_RE = re.compile(rf"""^-\s*(["']?)({NAME})(?:=(.*?))?\1$""")
KEY_RE = re.compile(rf"""^(["']?)({NAME})\1\s*:(?:\s+(.*))?$""")


class Unavailable(ValueError):
    """Diff impossible ; le message est le motif, sans contenu de la source."""


def confined(base: Path, value: str | None) -> str | None:
    """Chemin relatif confiné à `base` ; `None` sinon."""
    rel = Path(value.strip()) if isinstance(value, str) and value.strip() else None
    if rel is None or rel.is_absolute() or ".." in rel.parts or not (base / rel).parent.resolve().is_relative_to(base.resolve()):
        return None
    return str(base / rel)


def compare_declared(base: Path, files: dict | None) -> list[tuple[str, str]]:
    """Diff du bloc `declaratif` d'un fichier des sources. Lève `Unavailable`."""
    if not isinstance(files, dict):
        raise Unavailable("aucun fichier déclaratif déclaré")
    before, after = confined(base, files.get("actuelle")), confined(base, files.get("visee"))
    if before is None or after is None:
        raise Unavailable("chemin hors du répertoire des sources")
    return compare(before, after)


def _read(path: str | Path) -> str:
    p = Path(path)
    if p.is_symlink() or not p.is_file():
        raise Unavailable("fichier introuvable")
    try:
        data = p.read_bytes()
    except OSError:
        raise Unavailable("fichier illisible") from None
    if len(data) > MAX_BYTES:
        raise Unavailable("fichier trop volumineux")
    text = data.decode("utf-8", errors="replace")
    if any(len(line) > MAX_LINE for line in text.splitlines()):
        raise Unavailable("ligne trop longue")
    return text


def _dotenv(text: str) -> dict[str, set[str]]:
    active: dict[str, set[str]] = {}
    commented: dict[str, set[str]] = {}
    for line in text.splitlines():
        m, target = DOTENV_RE.match(line), active
        if not m:
            m, target = COMMENTED_RE.match(line), commented
        if m:
            prefix = "#" if target is commented else ""  # active devenue commentée : modifiée
            target.setdefault(m.group(1), set()).add(prefix + m.group(2).strip())
    return {**commented, **active}


def _interpolations(line: str):
    """`(nom, suite)` de chaque `${NOM…}` ou `$NOM` de la ligne."""
    for m in INTERPOLATION_RE.finditer(line):
        if not m.group(1):
            yield m.group(2), ""
            continue
        end = line.find("}", m.end())
        yield m.group(2), line[m.end():end if end != -1 else None]


def _compose(text: str) -> dict[str, tuple]:
    interpolated: dict[str, set[str]] = {}
    declared: dict[str, list[str]] = {}  # une entrée par déclaration : un retrait dans un seul service se voit
    block: int | None = None  # indentation de la clé `environment:` courante
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if UNREAD_RE.search(line):
            raise Unavailable("env_file, extends, include ou clé complexe non lus")
        if HIDDEN_ENV_RE.search(line):
            raise Unavailable("clé environment entre guillemets ou en ligne, non lue")
        for name, default in _interpolations(line):
            interpolated.setdefault(name, set()).add(default)
        if ESCAPED_KEY_RE.search(line):
            raise Unavailable("clé à échappement, non lue")
        indent = len(raw) - len(raw.lstrip())
        if block is not None and (indent > block or (indent == block and line.startswith("-"))):
            m = ITEM_RE.match(line) or KEY_RE.match(line)
            if not m:
                raise Unavailable("bloc environment non reconnu")
            declared.setdefault(m.group(2), []).append((m.group(3) or "").strip().strip("\"'"))
            continue
        block = None
        if re.match(r"^environment\s*:", line):
            if line.split(":", 1)[1].split(" #")[0].strip():
                raise Unavailable("bloc environment en ligne ou par référence, non lu")
            block = indent
    return {n: (sorted(declared.get(n, [])), sorted(interpolated.get(n, []))) for n in declared.keys() | interpolated.keys()}


def variables(text: str) -> tuple[str, dict]:
    if re.search(r"""^["']?services["']?\s*:""", text, re.M):
        return "compose", _compose(text)
    return "env", _dotenv(text)


def compare(before: str | Path, after: str | Path) -> list[tuple[str, str]]:
    """`[(état, nom)]` avec état `ajoutee` | `modifiee` | `supprimee`. Lève `Unavailable`."""
    kind_a, a = variables(_read(before))
    kind_b, b = variables(_read(after))
    if kind_a != kind_b:
        raise Unavailable("formats différents entre les deux versions")
    if not a and not b:
        raise Unavailable("aucune variable reconnue")
    if any(len(n) > MAX_NAME for n in a.keys() | b.keys()):
        raise Unavailable("nom de variable trop long")
    changes = [("ajoutee", n) for n in b.keys() - a.keys()]
    changes += [("supprimee", n) for n in a.keys() - b.keys()]
    changes += [("modifiee", n) for n in a.keys() & b.keys() if a[n] != b[n]]
    return sorted(changes, key=lambda c: (c[1], c[0]))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--avant", required=True, help="fichier déclaratif de la version actuelle")
    ap.add_argument("--apres", required=True, help="fichier déclaratif de la version visée")
    args = ap.parse_args(argv)
    try:
        changes = compare(args.avant, args.apres)
    except Unavailable as exc:
        print(f"diff indisponible : {exc}", file=sys.stderr)
        return 2
    for state, name in changes:
        print(f"{state} {name}")
    if not changes:
        print("aucun changement dans les variables lues")
    return 0


if __name__ == "__main__":
    sys.exit(main())
