#!/usr/bin/env python3
"""Précondition : l'ADR désignée est `Accepted`. Tant qu'elle ne l'est pas, rien n'est engagé.

  adr_status.py --root <projet> --adr <chemin de l'ADR> [--base architecture/decisions|decisions]

`architecture/decisions` (défaut) : ADR de service, `<domaine>/<service>/NNNN-slug.md`. `decisions` : ADR du projet,
`NNNN-slug.md`. Code retour : 0 `Accepted` ; 1 autre statut ; 2 ADR illisible, mal placée, sans front matter ou sans
statut unique. Seul `0` autorise à continuer. Lecture seule. Python >= 3.9, bibliothèque standard.

Copie identique dans chaque workflow : toute modification porte sur toutes les copies.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

BASES = {"architecture/decisions": 3, "decisions": 1}  # base admise -> profondeur du fichier sous la base
STATUSES = {"Proposed", "Accepted", "Rejected", "Superseded", "Deprecated"}
SLUG_RE = re.compile(r"^[a-z0-9-]+$")
STATUS_TITLE_RE = re.compile(r"^ {0,3}##\s+Status\s*$")
ANY_STATUS_TITLE_RE = re.compile(r"^\s*##\s+Status\s*$")  # compte aussi les titres en retrait
# Toute balise HTML en début de ligne avant le statut : les titres qui suivent peuvent ne pas être rendus.
RAW_HTML_RE = re.compile(r"\s*(?:(?:[-*+>]|\d{1,9}[.)])\s*)*<(?:/?[A-Za-z][A-Za-z0-9-]*(?=[\s/>]|$)|![A-Za-z\[]|\?)")
MAX_BYTES = 200_000
_FENCE = re.compile(r"^(\s*)(`{3,}|~{3,})")


def _indent(line: str) -> int:
    lead = line[: len(line) - len(line.lstrip())]
    return len(lead.expandtabs(4))


def _closes(line: str, fence: str, indent: int) -> bool:
    """Clôture : même caractère, au moins aussi longue, sans rien après, au plus 3 colonnes après l'ouverture."""
    mark = line.strip()
    return len(mark) >= len(fence) and mark == fence[0] * len(mark) and _indent(line) <= indent + 3


def strip_comments(text: str) -> str:
    """Retire les commentaires HTML en conservant les retours à la ligne (numéros de ligne stables)."""
    parts, pos = [], 0
    while True:  # recherche linéaire : un `<!--` non fermé ne fait pas relire la suite à chaque occurrence
        start = text.find("<!--", pos)
        end = text.find("-->", start + 4) if start >= 0 else -1
        if end < 0:
            parts.append(text[pos:])
            return "".join(parts)
        parts += [text[pos:start], "\n" * text.count("\n", start, end + 3)]
        pos = end + 3


def code_mask(lines: list[str]) -> list[bool]:
    """True pour chaque ligne située dans un bloc de code clôturé (délimiteurs inclus)."""
    mask, fence, indent = [], None, 0
    for line in lines:
        m = _FENCE.match(line)
        if fence is None and m:
            fence, indent = m.group(2), _indent(line)
            mask.append(True)
        elif fence is not None:
            mask.append(True)
            if _closes(line, fence, indent):
                fence = None
        else:
            mask.append(False)
    return mask


def unterminated_fence(lines: list[str]) -> int | None:
    """Numéro (1-based) de la ligne ouvrant un bloc de code jamais refermé, sinon None."""
    fence, start, indent = None, 0, 0
    for i, line in enumerate(lines, 1):
        m = _FENCE.match(line)
        if m and fence is None:
            fence, start, indent = m.group(2), i, _indent(line)
        elif fence is not None and _closes(line, fence, indent):
            fence = None
    return start if fence else None


def split_front(text: str) -> tuple[dict[str, str] | None, str]:
    """Front matter `clé: valeur` (texte brut) et corps ; `None` si le fichier ne commence pas par `---`."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None, text
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            fm: dict[str, str] = {}
            for ln in lines[1:i]:
                key, sep, val = ln.partition(":")
                if sep:
                    fm[key.strip()] = val.strip().strip('"').strip("'")
            return fm, "\n".join(lines[i + 1:])
    return None, text


def check_location(path: Path, base: Path, depth: int) -> str:
    """"" si le fichier est à sa place sous `base`, sinon le motif."""
    if base not in path.parents:
        return f"ADR hors de `{base.name}/`"
    rest = path.relative_to(base).parts
    if len(rest) != depth or any(not SLUG_RE.fullmatch(part) for part in rest[:-1]) or path.suffix != ".md":
        return "emplacement : ADR mal placée sous la base"
    return ""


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


def check(root: Path, adr: Path, base: str = "architecture/decisions") -> tuple[int, str]:
    folder = (root / base).resolve()
    if (adr if adr.is_absolute() else root / adr).is_symlink():
        return 2, "ADR en lien symbolique"
    path = (adr if adr.is_absolute() else root / adr).resolve()
    problem = check_location(path, folder, BASES[base])
    if problem:
        return 2, problem
    if not path.is_file():
        return 2, "ADR introuvable"
    try:
        with path.open("rb") as handle:
            raw = handle.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            return 2, f"ADR de plus de {MAX_BYTES} octets, non analysée"
        text = raw.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    except (OSError, UnicodeDecodeError):
        return 2, "ADR illisible"
    front, body = split_front(text)
    if front is None:
        return 2, "front matter absent"
    status = status_of(body)
    if status and status.startswith("Superseded par ["):
        status = "Superseded"
    if status not in STATUSES:
        return 2, "`## Status` absent, multiple, invalide ou bloc de code non refermé"
    return (0 if status == "Accepted" else 1), f"Status : {status}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", required=True, type=Path, help="racine du projet")
    ap.add_argument("--adr", required=True, type=Path, help="chemin de l'ADR")
    ap.add_argument("--base", choices=sorted(BASES), default="architecture/decisions", help="répertoire des ADR")
    args = ap.parse_args(argv)
    code, message = check(args.root, args.adr, args.base)
    print(message if code == 0 else f"{message} : ne rien engager")
    return code


if __name__ == "__main__":
    sys.exit(main())
