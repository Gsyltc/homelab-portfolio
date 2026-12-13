"""Lignes `[candidat-règle]` produites par `gate.py parse` à chaque Modify ou Redo (ADR-0081).

Bibliothèque standard uniquement. `looks_secret` est fourni par l'appelant (détection de secret de `gate.py`).
"""

from __future__ import annotations

import re

SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
CANDIDATE_TAG = "[candidat-règle]"
CANDIDATE_MAX = 120  # longueur maximale d'une valeur recopiée dans un candidat


def neutralize(text: str) -> str:
    """Valeur humaine -> fragment sur une seule ligne, sans balise ni lien, de longueur plafonnée."""
    text = re.sub(r"[\x00-\x1f\x7f\u2028\u2029]+", " ", text)
    text = re.sub(r"[\[\]<>`]", "", text)
    text = re.sub(r"(?i)mention:", "mention ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= CANDIDATE_MAX else text[: CANDIDATE_MAX - 1].rstrip() + "…"


def candidate_value(dec: dict, value: str, looks_secret) -> str:
    """Valeur recopiable dans un candidat. Champ secret ou doute : valeur omise, le champ reste nommé."""
    if not value:
        return "—"
    probe = f"{dec.get('signature', '')}={value}"
    if dec.get("secret") or looks_secret(probe) or looks_secret(value):
        return "(omise, champ secret)"
    return neutralize(value) or "—"


def candidate_line(dec: dict, answer: dict, stamp: str, looks_secret) -> str:
    proposed = re.sub(r"^\s*(?:✅|💬|❌)\s*", "", dec["proposition"])
    return (f"{CANDIDATE_TAG} {stamp} signature={dec.get('signature', 'non-declaree')} stage={dec.get('stage', 'inconnu')} decision={dec['id']} "
            f"reponse={answer['reponse']} proposee={candidate_value(dec, proposed, looks_secret)} "
            f"retenue={candidate_value(dec, answer['valeur'], looks_secret)}")
