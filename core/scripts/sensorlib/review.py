"""Répertoire de relecture `.a-valider/<issue>/` d'un projet.

Les fichiers générés par les chargeurs (`contexte-charge.yaml`, `contexte-registre.yaml`) et le
fichier `couverture-solution.yaml` y sont écrits : jamais dans `documentation/`, jamais livrés.
Écriture confinée : `.a-valider` et le répertoire de l'issue ne sont pas des liens symboliques,
le nom de l'issue est borné, aucune sortie hors du répertoire. Bibliothèque standard uniquement.
"""

from __future__ import annotations

import re
from pathlib import Path

REVIEW_DIR = ".a-valider"
DEFAULT_ISSUE = "courante"
_ISSUE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


class ReviewError(Exception):
    """Écriture refusée : le chargeur quitte avec le code 2, sans écrire de preuve."""


def check_issue(issue: str) -> str:
    if not _ISSUE.match(issue) or ".." in issue:
        raise ReviewError(f"identifiant d'issue refusé : {issue!r} (lettres, chiffres, `.`, `_`, `-` ; 64 caractères au plus)")
    return issue


def review_rel(name: str, issue: str = DEFAULT_ISSUE) -> str:
    """Chemin relatif POSIX d'un fichier du répertoire de relecture."""
    return f"{REVIEW_DIR}/{check_issue(issue)}/{name}"


def output_path(projet: Path, name: str, issue: str = DEFAULT_ISSUE, explicit: Path | None = None) -> Path:
    """Chemin d'écriture d'un fichier généré ; refuse toute sortie hors de `<projet>/.a-valider/`."""
    base = projet.resolve()
    review = base / REVIEW_DIR
    out = explicit if explicit is not None else review / check_issue(issue) / name
    if out.is_symlink():
        raise ReviewError(f"sortie refusée : {out} est un lien symbolique")
    parent = out.parent
    try:
        rel = parent.resolve().relative_to(review.resolve()) if review.exists() else parent.absolute().relative_to(review)
    except ValueError:
        raise ReviewError(f"sortie refusée : {out} doit être un fichier de {REVIEW_DIR}/ du projet") from None
    cur = review
    if cur.is_symlink():
        raise ReviewError(f"sortie refusée : {REVIEW_DIR} est un lien symbolique")
    for part in rel.parts:
        cur = cur / part
        if cur.is_symlink():
            raise ReviewError(f"sortie refusée : {cur.name} est un lien symbolique")
    parent.mkdir(parents=True, exist_ok=True)
    return out
