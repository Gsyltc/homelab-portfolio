#!/usr/bin/env python3
"""Sensor `domain-existence` : applique `homelab/sensors/sensors/domain-existence.md`.

Classe en quatre cas (`n8n-seul`, `home-assistant-seul`, `deux-cotes`, `nulle-part`) les deux constats
d'existence du triage de domaine : `N8N_MATCH` et `HA_MATCH`, chacun `oui` ou `non`. Aucun appel MCP, aucune
décision, aucune délégation. Les valeurs sont comparées à des motifs fermés et jamais recopiées.

Exécution seule : `N8N_MATCH=oui HA_MATCH=non python3 homelab/scripts/sensors/domain_existence.py [--format json]`.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sensorlib.common import OK, UNAVAILABLE, Result  # noqa: E402
from sensorlib.context import Ctx  # noqa: E402

ID = "domain-existence"
VARS = ("N8N_MATCH", "HA_MATCH")
CASES = {
    ("oui", "non"): "n8n-seul",
    ("non", "oui"): "home-assistant-seul",
    ("oui", "oui"): "deux-cotes",
    ("non", "non"): "nulle-part",
}


def classify(n8n: str | None, ha: str | None) -> Result:
    target = ", ".join(VARS)
    values = tuple(v.strip().casefold() if v is not None else None for v in (n8n, ha))
    bad = [name for name, v in zip(VARS, values) if v not in ("oui", "non")]
    if bad:
        return Result(ID, target, UNAVAILABLE,
                      f"indisponible : {', '.join(bad)} absent, vide ou hors valeurs (oui, non)")
    return Result(ID, target, OK, f"constat : cas_triage = {CASES[values]}")


def run(ctx: Ctx) -> list[Result]:
    return [classify(*(os.environ.get(v) for v in VARS))]


if __name__ == "__main__":
    from sensorlib.standalone import main

    sys.exit(main(ID))
