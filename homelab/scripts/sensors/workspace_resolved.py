#!/usr/bin/env python3
"""Sensor `workspace-resolved` : applique `homelab/sensors/sensors/workspace-resolved.md`.

Vérifie que la variable d'environnement `WORK_DIRECTORY` est définie, non vide et désigne un répertoire
existant. Contrôle d'environnement : aucun fichier n'est lu ni énuméré. La valeur est un chemin, jamais un
secret.

Exécution seule : `python3 homelab/scripts/sensors/workspace_resolved.py [--format json]`.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sensorlib.common import Result  # noqa: E402
from sensorlib.context import Ctx, res  # noqa: E402

ID = "workspace-resolved"
VAR = "WORK_DIRECTORY"


def check(value: str | None) -> list[str]:
    if value is None:
        return [f"{VAR} : non définie"]
    if not value.strip():
        return [f"{VAR} : vide"]
    path = Path(value.strip())
    if not path.exists():
        return [f"{VAR} : répertoire introuvable ({path})"]
    if not path.is_dir():
        return [f"{VAR} : ce n'est pas un répertoire ({path})"]
    return []


def run(ctx: Ctx) -> list[Result]:
    return [res(ID, VAR, check(os.environ.get(VAR)), "répertoire de travail défini et existant",
                "répertoire de travail non résolu")]


if __name__ == "__main__":
    from sensorlib.standalone import main

    sys.exit(main(ID))
