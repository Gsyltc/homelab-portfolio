"""Groupes Authentik du workflow : décrits dans le stage `laya-preselection` (section « Référentiel »).

Lus depuis le bloc `regle.valeurs` du contrat de la décision D8 (aligné sur le stage par un test), sans dépendance à une skill.
"""

from __future__ import annotations

import json
from pathlib import Path

D8_CONTRACT = Path(__file__).resolve().parents[1] / "decisions" / "main-group-preselection" / "main-group-preselection.questions.json"
D8_NAME = D8_CONTRACT.name


def authentik_groups() -> set[str] | None:
    """Groupes autorisés pour `main_group` ; None si le contrat est illisible (jamais un vert, SG-2)."""
    try:
        values = json.loads(D8_CONTRACT.read_text(encoding="utf-8"))["regle"]["valeurs"]
        groups = {value for value in values.values() if isinstance(value, str) and value}
    except (OSError, ValueError, KeyError, AttributeError, TypeError):  # contrat absent, illisible ou invalide
        return None
    return groups or None
