#!/usr/bin/env python3
"""Compare la décision de référence (canal A) et la décision ombre (canal B) — D6.

ADVISORY : écrit un artefact de mesure ``livrable: false``. Ne modifie aucun
artefact du workflow, ne publie aucun message A2A, ne déclenche aucun gate.

Les labels Keep / Modify / Redo du gate léger existant servent de vérité terrain :
  Keep             -> la référence était juste ;
  Modify / Redo    -> la valeur corrigée (--correction) est la référence juste.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HUMAIN = "humain"


def load(path: Path) -> tuple[Any, str]:
    raw = path.read_text(encoding="utf-8")
    try:
        return json.loads(raw), hashlib.sha256(raw.encode("utf-8")).hexdigest()
    except json.JSONDecodeError:
        return raw.strip(), hashlib.sha256(raw.encode("utf-8")).hexdigest()


def database_of(value: Any, shadow: bool = False) -> str | None:
    if isinstance(value, str):
        return value.strip() or None
    if not isinstance(value, dict):
        return None
    if shadow:
        return (value.get("decision") or {}).get("database_type")
    for key in ("database_type", "type"):
        if value.get(key):
            return str(value[key])
    database = value.get("database")
    if isinstance(database, dict) and database.get("type"):
        return str(database["type"])
    if isinstance(database, str):
        return database
    return None


def classify(reference: str | None, shadow: str | None, route: str | None,
             label: str, correction: str | None) -> tuple[str, str]:
    reference_was_wrong = label in ("modify", "redo") and correction is not None
    expected = correction if reference_was_wrong else reference

    if shadow is None or shadow == HUMAIN or route != "auto":
        if reference_was_wrong:
            return "abstention_justifiee", "l'humain a corrigé la référence"
        return "abstention_conservatrice", "l'ombre s'est abstenue, l'humain a validé"

    if shadow == reference:
        if reference_was_wrong:
            return "accord_sur_reference_erronee", "les deux canaux ont manqué la correction"
        return "accord", "même type de base de données"

    if expected and shadow == expected:
        return "vrai_positif", "l'ombre a trouvé la valeur retenue par l'humain"
    if expected:
        return "faux_positif", "l'ombre diverge et n'a pas trouvé la valeur retenue"
    return "divergence", "divergence sans valeur corrigée renseignée"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, required=True, help="artefact du canal A")
    parser.add_argument("--shadow", type=Path, required=True, help="artefact du canal B")
    parser.add_argument("--label", choices=("keep", "modify", "redo"), default="keep")
    parser.add_argument("--correction", type=Path, help="fichier avec la valeur retenue si modify/redo")
    parser.add_argument("--out", type=Path, help="fichier de sortie ; défaut = stdout")
    args = parser.parse_args()

    ref_value, ref_sha = load(args.reference)
    shadow_value, shadow_sha = load(args.shadow)
    correction, correction_sha = (load(args.correction) if args.correction else (None, None))

    shadow_doc = shadow_value if isinstance(shadow_value, dict) else {}
    verdict, motif = classify(
        database_of(ref_value),
        database_of(shadow_value, shadow=True),
        (shadow_doc.get("decision") or {}).get("route"),
        args.label,
        database_of(correction),
    )
    result: dict[str, Any] = {
        "artefact": "shadow-comparison-database",
        "livrable": False,
        "horodatage": datetime.now(timezone.utc).isoformat(),
        "reference": {
            "sha256": ref_sha,
            "database_type": database_of(ref_value),
            "label_gate": args.label,
            "correction": database_of(correction) if correction is not None else None,
            "correction_sha256": correction_sha,
        },
        "ombre": {
            "sha256": shadow_sha,
            "run_id": shadow_doc.get("run_id"),
            "database_type": database_of(shadow_value, shadow=True),
            "route": (shadow_doc.get("decision") or {}).get("route"),
            "motif": (shadow_doc.get("decision") or {}).get("motif"),
            "erreur": shadow_doc.get("erreur"),
        },
        "verdict": verdict,
        "motif": motif,
    }
    rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0  # advisory


if __name__ == "__main__":
    raise SystemExit(main())
