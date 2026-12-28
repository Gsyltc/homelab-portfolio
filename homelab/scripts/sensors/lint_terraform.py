#!/usr/bin/env python3
"""Sensor `lint-terraform` — applique `homelab/sensors/sensors/lint-terraform.md`."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sensorlib import lint_sensor  # noqa: E402
from sensorlib.common import Result  # noqa: E402
from sensorlib.context import Ctx  # noqa: E402

ID = "lint-terraform"


def run(ctx: Ctx) -> list[Result]:
    return lint_sensor.check(ID, "terraform", ctx)


if __name__ == "__main__":
    from sensorlib.standalone import main

    sys.exit(main(ID))
