#!/usr/bin/env python3
"""Sensor `domain-existence` : applique `homelab/sensors/sensors/domain-existence.md`.

Classe en deux cas (`home-assistant`, `hors-home-assistant`) le constat d'existence d'une automatisation Home
Assistant du triage de domaine : `HA_MATCH`, `oui` ou `non`. Aucun appel MCP, aucune décision, aucune
délégation. La valeur est comparée à des motifs fermés et jamais recopiée.

Exécution seule : `HA_MATCH=oui python3 homelab/scripts/sensors/domain_existence.py [--format json]`.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sensorlib.common import OK, UNAVAILABLE, Result  # noqa: E402
from sensorlib.context import Ctx  # noqa: E402

ID = "domain-existence"
VAR = "HA_MATCH"
CASES = {"oui": "home-assistant", "non": "hors-home-assistant"}


def classify(ha: str | None) -> Result:
    value = ha.strip().casefold() if ha is not None else None
    if value not in CASES:
        return Result(ID, VAR, UNAVAILABLE, f"indisponible : {VAR} absent, vide ou hors valeurs (oui, non)")
    return Result(ID, VAR, OK, f"constat : cas_triage = {CASES[value]}")


def run(ctx: Ctx) -> list[Result]:
    return [classify(os.environ.get(VAR))]


if __name__ == "__main__":
    from sensorlib.standalone import main

    sys.exit(main(ID))
