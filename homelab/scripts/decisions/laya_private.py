"""Emplacement privé des données Laya (journal, corpus, étiquettes, rapports).

Ces données contiennent l'inventaire des stacks et des URL : elles ne doivent jamais entrer dans git.
Répertoire : ``$LAYA_DATA_DIR``, sinon ``$XDG_DATA_HOME/laya``, sinon ``~/.local/share/laya`` (mode 0700,
hors dépôt). Toute écriture dans un arbre de travail git est refusée.

Python >= 3.9, bibliothèque standard.
"""

from __future__ import annotations

import os
from pathlib import Path


class PrivateDataError(RuntimeError):
    """Chemin refusé : dans un dépôt git."""


def inside_git(path: Path) -> bool:
    """Vrai si ``path`` (existant ou non) est dans un arbre de travail git."""
    current = path.resolve()
    for candidate in (current, *current.parents):
        if (candidate / ".git").exists():
            return True
    return False


def ensure_outside_git(path: Path) -> Path:
    if inside_git(path):
        raise PrivateDataError(f"{path} est dans un dépôt git : données privées interdites (voir LAYA_DATA_DIR)")
    return path


def data_dir() -> Path:
    """Répertoire privé (créé en 0700), jamais dans un dépôt git."""
    configured = os.environ.get("LAYA_DATA_DIR")
    base = Path(configured) if configured else Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "laya"
    ensure_outside_git(base)
    base.mkdir(mode=0o700, parents=True, exist_ok=True)
    base.chmod(0o700)
    return base


def private_file(*parts: str) -> Path:
    """Chemin d'un fichier privé sous le répertoire de données (parents créés en 0700)."""
    path = data_dir().joinpath(*parts)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    return path


def private_output(path: Path) -> Path:
    """Valide un répertoire ou fichier de sortie fourni par l'utilisateur : hors git, créé en 0700."""
    ensure_outside_git(path)
    return path
