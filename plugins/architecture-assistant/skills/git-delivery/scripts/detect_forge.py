#!/usr/bin/env python3
"""Détecte le type de forge (github, gitlab, bitbucket) d'un dépôt Git.

Source : l'URL du remote `origin`, lue dans la configuration du dépôt
(`.git/config`, via `git config --get remote.origin.url`), ou une URL donnée
en argument (cas du dépôt pas encore cloné).

Forge auto-hébergée dont le nom d'hôte ne la révèle pas : forcer la valeur
par la variable `GIT_DELIVERY_FORGE` ou, dans un dépôt, par
`git config git-delivery.forge <github|gitlab|bitbucket>`. La variable prime.

Usage :
    detect_forge.py [<repertoire>]      # lit le remote origin du dépôt
    detect_forge.py --url <url>         # analyse une URL

Sortie : une ligne `<forge>` sur stdout.
Codes de sortie : 0 forge reconnue ; 2 forge inconnue ou remote absent.
"""
from __future__ import annotations

import os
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


FORGES = ("github", "gitlab", "bitbucket")


def git_config(directory: str, key: str) -> str | None:
    result = subprocess.run(
        ["git", "-C", directory, "config", "--get", key],
        capture_output=True,
        text=True,
    )
    return result.stdout.strip() or None if result.returncode == 0 else None


def remote_url(directory: str) -> str | None:
    return git_config(directory, "remote.origin.url")


def forced_forge(directory: str | None) -> str | None:
    """Valeur forcée (variable d'environnement, puis git config), ou None."""
    value = os.environ.get("GIT_DELIVERY_FORGE", "").strip().lower()
    if not value and directory is not None:
        value = (git_config(directory, "git-delivery.forge") or "").lower()
    return value or None


def main(argv: list[str]) -> int:
    directory: str | None = None
    if len(argv) == 3 and argv[1] == "--url":
        url = argv[2]
    elif len(argv) <= 2 and not (len(argv) == 2 and argv[1].startswith("-")):
        directory = argv[1] if len(argv) == 2 else "."
        url = remote_url(directory)
        if url is None:
            print("remote origin absent", file=sys.stderr)
            return 2
    else:
        print(__doc__, file=sys.stderr)
        return 2
    forced = forced_forge(directory)
    if forced is not None and forced not in FORGES:
        print(f"forge forcée invalide : {forced} (attendu : {', '.join(FORGES)})", file=sys.stderr)
        return 2
    forge = forced or forge_of(host_of(url))
    print(forge)
    return 0 if forge != "unknown" else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
