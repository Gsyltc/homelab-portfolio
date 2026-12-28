#!/usr/bin/env python3
"""Liens relatifs de `decisions/*.md` : la cible existe dans le dépôt (lecture seule).

  adr_links.py [--root R] [--staged]

`--staged` lit les ADR et les cibles dans l'index git (hook pre-commit). Seuls les liens `[texte](cible)`
sont lus, pas les définitions `[x]: cible` ni le HTML. Un lien placé entre des accents graves échappés est
ignoré comme du code.

Code retour : 0 conforme, 1 lien cassé, 2 contrôle impossible (dossier absent, fichier illisible,
non régulier, trop volumineux ou bloc de code non refermé) sans lien cassé. Bibliothèque standard seule.
"""

from __future__ import annotations

import argparse
import posixpath
import re
import subprocess
import sys
from pathlib import Path

MAX_BYTES = 200_000
# Seule la forme `](cible` est cherchée, avec une cible bornée : temps linéaire.
TARGET = re.compile(r"\]\([ \t]*<?([^)\s>]{1,500})")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
INLINE_CODE = re.compile(r"`[^`\n]*`")
SKIPPED = re.compile(r"(?i)(https?:|mailto:|mention:|#)")
# Exemptions propres au projet : `decisions/liens-exemptes.tsv`, une ligne `ADR<TAB>cible<TAB>motif`.
EXEMPTIONS_FILE = "decisions/liens-exemptes.tsv"


def exemptions(root: Path, staged: bool = False) -> set:
    """{(ADR, cible)} exemptés ; une ligne sans motif est ignorée. Fichier absent ou illisible : aucune."""
    try:
        if staged:
            raw = _git(root, "cat-file", "blob", f":{EXEMPTIONS_FILE}")
        else:
            path = root / EXEMPTIONS_FILE
            if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_BYTES:
                return set()
            raw = path.read_bytes()
        rows = [line.split("\t") for line in raw[:MAX_BYTES].decode("utf-8").splitlines() if not line.startswith("#")]
    except (OSError, UnicodeDecodeError, subprocess.SubprocessError):
        return set()
    return {(r[0], r[1]) for r in rows if len(r) == 3 and r[2].strip()}


def _git(root: Path, *args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, check=True, timeout=30).stdout


def check(root: Path, staged: bool = False, only: set | None = None):
    """(nombre de liens vérifiés, liens cassés, contrôles impossibles)."""
    base, count, broken, unavailable = root / "decisions", 0, [], []
    tracked, known, links = [], set(), set()
    exempted = exemptions(root, staged)
    if staged:
        try:
            for entry in _git(root, "ls-files", "-s", "-z").decode("utf-8").split("\0"):
                if entry:
                    meta, file = entry.split("\t", 1)
                    tracked.append(file)
                    if meta.startswith("120000"):
                        links.add(file)
        except (OSError, subprocess.SubprocessError, ValueError):
            return 0, [], ["index git illisible"]
        for file in tracked:
            parts = file.split("/")
            known.update("/".join(parts[:n]) for n in range(1, len(parts) + 1))
        names = sorted(f[10:] for f in tracked
                       if f.startswith("decisions/") and f.endswith(".md") and f.count("/") == 1)
    elif base.is_dir():
        names = sorted(p.name for p in base.glob("*.md"))
    else:
        names = []
    if not names:
        return 0, [], ["aucune ADR dans `decisions/`"]
    for file in names:
        if only is not None and file not in only:
            continue
        path, name = base / file, f"decisions/{file}"
        try:
            if staged:
                if name in links or int(_git(root, "cat-file", "-s", f":{name}")) > MAX_BYTES:
                    unavailable.append(f"{name} : lien symbolique ou plus de {MAX_BYTES} octets, non analysé")
                    continue
                raw = _git(root, "cat-file", "blob", f":{name}")
            else:
                if path.is_symlink() or not path.is_file():
                    unavailable.append(f"{name} : fichier non régulier, non analysé")
                    continue
                with path.open("rb") as handle:
                    raw = handle.read(MAX_BYTES + 1)
                if len(raw) > MAX_BYTES:
                    unavailable.append(f"{name} : plus de {MAX_BYTES} octets, non analysé")
                    continue
            text = raw.decode("utf-8")
        except (OSError, UnicodeDecodeError, ValueError, subprocess.SubprocessError):
            unavailable.append(f"{name} : fichier illisible (UTF-8 attendu)")
            continue
        fence = ""
        for number, line in enumerate(text.splitlines(), 1):
            marker = FENCE.match(line)
            if fence:
                if marker and marker[1].startswith(fence) and not marker[2].strip():
                    fence = ""
                continue
            if marker and not (marker[1][0] == "`" and "`" in marker[2]):
                fence = marker[1]
                continue
            for target in TARGET.findall(INLINE_CODE.sub("", line)):
                if SKIPPED.match(target) or (file, target) in exempted:
                    continue
                relative = target.split("#", 1)[0].split("?", 1)[0]
                if not relative:
                    continue
                count += 1
                try:
                    if staged:
                        inside = posixpath.normpath(posixpath.join("decisions", relative))
                        found = not relative.startswith("/") and (inside == "." or inside in known)
                    else:
                        destination = (base / relative).resolve()
                        destination.relative_to(root.resolve())
                        found = destination.exists()
                except ValueError:
                    found = False
                except (OSError, RuntimeError):
                    unavailable.append(f"{name}:{number} lien non vérifiable")
                    continue
                if not found:
                    broken.append(f"{name}:{number} lien cassé : {target}")
        if fence:
            unavailable.append(f"{name} : bloc de code non refermé, liens non vérifiés au-delà")
    return count, broken, unavailable


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description="Liens relatifs des ADR")
    parser.add_argument("--root", type=Path, default=Path("."), help="racine du projet (défaut : répertoire courant)")
    parser.add_argument("--staged", action="store_true", help="lit l'index git (hook pre-commit)")
    args = parser.parse_args(argv)
    count, broken, unavailable = check(args.root, args.staged)
    for line in broken + unavailable:
        print(line)
    print(f"{count} lien(s) d'ADR vérifié(s), {len(broken)} cassé(s), {len(unavailable)} non vérifiable(s)")
    return 1 if broken else 2 if unavailable else 0


if __name__ == "__main__":
    sys.exit(main())
