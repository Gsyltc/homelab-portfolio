"""Valeurs des décisions de pré-sélection, lues dans le bloc `regle` de leur contrat, sans dépendance à une skill."""

from __future__ import annotations

import json
from pathlib import Path

DECISIONS_DIR = Path(__file__).resolve().parents[1] / "decisions"


def contract_name(decision: str) -> str:
    return f"{decision}.questions.json"


def contract_values(decision: str) -> set[str] | None:
    """Valeurs que la règle peut recommander (renvois à l'humain exclus) ; None si le contrat est illisible (SG-2)."""
    try:
        rule = json.loads((DECISIONS_DIR / decision / contract_name(decision)).read_text(encoding="utf-8"))["regle"]
        if rule["type"] == "etapes":
            steps = [step for step in rule["etapes"] if "renvoi" not in step]
            values = [step["valeur"] for step in steps]
            values += [step["affinage"]["valeur"] for step in steps if "affinage" in step]
            values += [rule["defaut"]["valeur"]] if "defaut" in rule else []
        else:
            values = list(rule["valeurs"].values())
    except (OSError, ValueError, KeyError, AttributeError, TypeError):  # contrat absent, illisible ou invalide
        return None
    if not values or not all(isinstance(value, str) and value for value in values):
        return None
    return set(values)
