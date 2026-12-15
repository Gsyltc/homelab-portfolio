#!/usr/bin/env python3
"""Détecte le type de forge (github, gitlab, bitbucket) d'un dépôt Git.

Source : l'URL du remote `origin`, lue dans la configuration du dépôt
(`.git/config`, via `git config --get remote.origin.url`), ou une URL donnée
en argument (cas du dépôt pas encore cloné).

Usage :
    detect_forge.py [<repertoire>]      # lit le remote origin du dépôt
    detect_forge.py --url <url>         # analyse une URL

Sortie : une ligne `<forge>` sur stdout.
Codes de sortie : 0 forge reconnue ; 2 forge inconnue ou remote absent.
"""
from __future__ import annotations

import re
import subprocess
import sys
from urllib.parse import urlsplit

# Forme scp : git@host:chemin/depot.git
_SCP = re.compile(r"^(?:[^@/\s]+@)?(?P<host>[^:/\s]+):(?!//)(?P<path>.+)$")


def host_of(url: str) -> str | None:
    """Retourne le nom d'hôte (minuscules) d'une URL Git, ou None."""
    url = url.strip()
    if "://" in url:
        return (urlsplit(url).hostname or "").lower() or None
    match = _SCP.match(url)
    return match.group("host").lower() if match else None


def forge_of(host: str | None) -> str:
    """Classe un nom d'hôte : github, gitlab, bitbucket ou unknown."""
    if not host:
        return "unknown"
    if host == "github.com":
        return "github"
    if host == "bitbucket.org":
        return "bitbucket"
    if "gitlab" in host:
        return "gitlab"
    return "unknown"


def remote_url(directory: str) -> str | None:
    result = subprocess.run(
        ["git", "-C", directory, "config", "--get", "remote.origin.url"],
        capture_output=True,
        text=True,
    )
    return result.stdout.strip() or None if result.returncode == 0 else None


def main(argv: list[str]) -> int:
    if len(argv) == 3 and argv[1] == "--url":
        url = argv[2]
    elif len(argv) <= 2 and not (len(argv) == 2 and argv[1].startswith("-")):
        url = remote_url(argv[1] if len(argv) == 2 else ".")
        if url is None:
            print("remote origin absent", file=sys.stderr)
            return 2
    else:
        print(__doc__, file=sys.stderr)
        return 2
    forge = forge_of(host_of(url))
    print(forge)
    return 0 if forge != "unknown" else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
