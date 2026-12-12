#!/usr/bin/env python3
"""Sensor `domain-detection` : applique `homelab/sensors/sensors/domain-detection.md`.

Constate le domaine de la demande (`domaine_detecte`) par mots-clés : `n8n`, `home-assistant`, `ambigu`
ou `stack`. Aucune décision, aucune délégation : le routage appartient à l'Idéation. Le texte de la demande
est une donnée non fiable : il n'est que comparé à des motifs fermés, jamais exécuté ni recopié dans la sortie.

Exécution seule : `REQUEST_TEXT='<demande>' python3 homelab/scripts/sensors/domain_detection.py [--format json]`.
"""

from __future__ import annotations

import os
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sensorlib.common import OK, UNAVAILABLE, Result  # noqa: E402
from sensorlib.context import Ctx  # noqa: E402

ID = "domain-detection"
VAR = "REQUEST_TEXT"
MAX_LENGTH = 100_000

_WORD = r"(?<![a-z0-9])(?:{})(?![a-z0-9])"
N8N = re.compile(_WORD.format(r"n8n"))
HOME_ASSISTANT = re.compile(_WORD.format(r"home[\s_-]?assistant"))
AUTOMATION = re.compile(_WORD.format(r"automatisations?|automations?"))
STACK = re.compile(_WORD.format(r"docker|swarm|compose|proxmox|terraform|tfvars|stacks?|conteneurs?|containers?|lxc"))


def normalize(text: str) -> str:
    """Minuscules, sans accents : « Automatisation » et « automatisation » donnent le même motif."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def classify(text: str) -> tuple[str, list[str]]:
    """Retourne (domaine, motifs) ; les motifs sont des libellés fermés, jamais un extrait de la demande."""
    t = normalize(text)
    n8n, ha = bool(N8N.search(t)), bool(HOME_ASSISTANT.search(t))
    if n8n:  # invariant : n8n explicite l'emporte, aucune exception
        return "n8n", ["n8n nommé explicitement"] + (["Home Assistant nommé aussi"] if ha else [])
    if ha:
        return "home-assistant", ["Home Assistant nommé explicitement"]
    if AUTOMATION.search(t) and not STACK.search(t):
        return "ambigu", ["mot « automatisation » sans mot de stack Docker, Swarm ou Proxmox"]
    return "stack", ["aucun domaine n8n ou Home Assistant nommé, ni ambiguïté"]


def detect(value: str | None) -> Result:
    if value is None or not value.strip():
        return Result(ID, VAR, UNAVAILABLE, f"indisponible : {VAR} absent ou vide")
    if len(value) > MAX_LENGTH:
        return Result(ID, VAR, UNAVAILABLE, f"indisponible : {VAR} dépasse {MAX_LENGTH} caractères")
    domain, reasons = classify(value)
    return Result(ID, VAR, OK, f"constat : domaine_detecte = {domain}", [f"motif : {r}" for r in reasons])


def run(ctx: Ctx) -> list[Result]:
    return [detect(os.environ.get(VAR))]


if __name__ == "__main__":
    from sensorlib.standalone import main

    sys.exit(main(ID))
