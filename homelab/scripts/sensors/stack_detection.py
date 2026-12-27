#!/usr/bin/env python3
"""Sensor `stack-detection` : applique `homelab/sensors/sensors/stack-detection.md`.

Constate l'existence du service visé sous `${WORK_DIRECTORY}` : `terraform/swarm/<service>`,
`terraform/services/<service>` et `docker/stacks/*/<service>.yml`. Le fait et les preuves de l'absence
sont émis, jamais un choix. Lecture seule ; le nom du service vient d'un texte libre : il est validé
avant tout accès au système de fichiers (aucun chemin construit depuis un nom non validé, SG-4).

Exécution seule : `STACK_SERVICE=<service> python3 homelab/scripts/sensors/stack_detection.py [--format json]`.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sensorlib.common import OK, UNAVAILABLE, Result  # noqa: E402
from sensorlib.context import Ctx  # noqa: E402

ID = "stack-detection"
WORK_VAR = "WORK_DIRECTORY"
SERVICE_VAR = "STACK_SERVICE"
SERVICE_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")  # même forme que `required-parameters` (nom de stack)
STACK_FILE_SUFFIXES = (".yml", ".yaml")
SWEPT = ("terraform/swarm/<service>", "terraform/services/<service>", "docker/stacks/*/<service>.yml")


def locate(work: Path, service: str) -> list[tuple[str, str]]:
    """Retourne [(chemin relatif à `work`, type)] des artefacts trouvés. `service` est déjà validé."""
    found: list[tuple[str, str]] = []
    for sub, kind in (("terraform/swarm", "docker-swarm"), ("terraform/services", "proxmox")):
        if (work / sub / service).is_dir():
            found.append((f"{sub}/{service}", kind))
    stacks = work / "docker/stacks"
    if stacks.is_dir():
        for domain in sorted(p for p in stacks.iterdir() if p.is_dir() and not p.name.startswith(".")):
            for suffix in STACK_FILE_SUFFIXES:
                if (domain / f"{service}{suffix}").is_file():
                    found.append((f"docker/stacks/{domain.name}/{service}{suffix}", "compose"))
    return found


def detect(work_value: str | None, service_value: str | None) -> Result:
    work_raw = (work_value or "").strip()
    if not work_raw or not Path(work_raw).is_dir():
        return Result(ID, WORK_VAR, UNAVAILABLE,
                      f"indisponible : {WORK_VAR} non résolue (contrôle : sensor workspace-resolved)")
    service = (service_value or "").strip()
    if not SERVICE_RE.fullmatch(service):
        return Result(ID, SERVICE_VAR, UNAVAILABLE,
                      f"indisponible : {SERVICE_VAR} absent ou invalide (minuscules, chiffres et tirets)")
    found = locate(Path(work_raw), service)
    swept = [f"balayé : {s.replace('<service>', service)}" for s in SWEPT]
    if not found:
        return Result(ID, service, OK, "constat : stack nouvelle (aucun artefact trouvé)", swept)
    types = sorted({kind for _, kind in found})
    lines = [f"trouvé : {path} (type : {kind})" for path, kind in found]
    return Result(ID, service, OK, f"constat : stack existante, type {', '.join(types)}", lines + swept)


def run(ctx: Ctx) -> list[Result]:
    return [detect(os.environ.get(WORK_VAR), os.environ.get(SERVICE_VAR))]


if __name__ == "__main__":
    from sensorlib.standalone import main

    sys.exit(main(ID))
