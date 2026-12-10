#!/usr/bin/env python3
"""Canal Laya — pré-sélection du type de base de données via laya-serve (D6).

Produit ``database_type_preselectionne_laya`` ; la fiche `database-preselection-laya`
le traduit en ``database_service_preselectionne``.

Règle de décision (contrat D6 v1) — ordre de priorité strict
(PostgreSQL mutualisé du Homelab, jamais recréé) :
    1. PostgreSQL disponible                              -> postgres
    2. sinon MySQL disponible                             -> mysql
    3. sinon MariaDB disponible                           -> mariadb
    4. sinon MongoDB disponible                           -> mongodb
    5. sinon stockage local / intégré annoncé             -> none
    Aucun mode déterminé, ou doute Laya sur la question
    décisive                                              -> humain (fail closed).

D6 suit la règle canonique du stage : contrairement à D5 (auth), il n'y a ici
aucune déviation à documenter.

Fail closed : si Laya est indisponible, ambigu ou renvoie une réponse invalide,
la décision est ``humain`` / ``route: review``. Python >= 3.9, stdlib uniquement.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
CONTRACT = HERE / "database-preselection.questions.json"
MAX_STATE_CHARS = 50_000  # limite serveur Laya (state)
TIMEOUT_SECONDS = 120  # chargement à froid d'un checkpoint possible
YES_THRESHOLD = 0.5

HUMAIN = "humain"

# Contrat attendu (D6 v1) : cinq questions, dans l'ordre de priorité du stage.
# Toute dérive — y compris l'ordre — échoue fermé.
QUESTION_ORDER = (
    "postgres_disponible",
    "mysql_disponible",
    "mariadb_disponible",
    "mongodb_disponible",
    "stockage_embarque",
)
REQUIRED_QUESTIONS = frozenset(QUESTION_ORDER)


class LayaError(RuntimeError):
    """Toute erreur du canal Laya doit se traduire par 'humain'."""


def load_contract(path: Path) -> dict[str, Any]:
    """Charge le contrat ; toute lecture ou structure invalide échoue fermé."""
    try:
        contract = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise LayaError(f"contrat illisible: {type(exc).__name__}") from exc
    keys = ("id", "version", "min_confidence", "max_len", "questions")
    if not isinstance(contract, dict) or any(key not in contract for key in keys):
        raise LayaError("contrat invalide: clés manquantes")
    if not isinstance(contract["questions"], dict):
        raise LayaError("contrat invalide: questions")
    return contract


def _api_key() -> str | None:
    """Clé facultative : secret Vault (_FILE) d'abord, variable directe ensuite."""
    secret_file = os.environ.get("LAYA_API_KEY_FILE")
    if secret_file:
        try:
            return Path(secret_file).read_text(encoding="utf-8").strip() or None
        except OSError as exc:
            raise LayaError(f"LAYA_API_KEY_FILE illisible: {exc.strerror}") from exc
    return os.environ.get("LAYA_API_KEY") or None


def call_laya(state: str, contract: dict[str, Any], base_url: str) -> dict[str, Any]:
    """POST /v1/systemone sur laya-serve (loopback par défaut)."""
    body: dict[str, Any] = {
        "state": {"documentation": state},
        "questions": contract["questions"],
        "min_confidence": contract["min_confidence"],
        "max_len": contract["max_len"],
    }
    headers = {"content-type": "application/json"}
    key = _api_key()
    if key:
        headers["authorization"] = f"Bearer {key}"

    request = urllib.request.Request(
        f"{base_url.rstrip('/')}/v1/systemone",
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            payload = json.load(response)
    except urllib.error.HTTPError as exc:
        raise LayaError(f"laya-serve HTTP {exc.code}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise LayaError("laya-serve indisponible") from exc
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise LayaError("réponse Laya non JSON") from exc

    if not isinstance(payload, dict) or not isinstance(payload.get("answers"), dict):
        raise LayaError("réponse Laya sans answers")
    answers = payload["answers"]
    expected = set(contract["questions"])
    if expected != REQUIRED_QUESTIONS:
        raise LayaError(
            "contrat inattendu (manquants=%s, supplémentaires=%s)"
            % (sorted(REQUIRED_QUESTIONS - expected), sorted(expected - REQUIRED_QUESTIONS))
        )
    if tuple(contract["questions"]) != QUESTION_ORDER:
        raise LayaError("ordre des questions inattendu")
    if expected - set(answers):
        raise LayaError("réponse Laya incomplète")
    for name in expected:
        answer = answers[name]
        if not isinstance(answer, dict) or answer.get("type") != "noul" or "noul" not in answer:
            raise LayaError(f"réponse Laya invalide pour {name}")
    return payload


def decide(answers: dict[str, dict[str, Any]]) -> dict[str, str]:
    """Applique la chaîne de priorité D6 — Laya ne choisit jamais."""
    missing = REQUIRED_QUESTIONS - set(answers)
    if missing:
        raise LayaError(f"réponses Laya incomplètes: {sorted(missing)}")

    class _DouteLaya(Exception):
        """Abstention sur une question dont la décision dépend."""

        def __init__(self, name: str):
            self.name = name

    def is_yes(name: str) -> bool:
        answer = answers[name]
        gate = answer.get("abstention")
        if gate in ("abstained", "unevaluated") or answer.get("low_confidence") is True:
            raise _DouteLaya(name)
        value = answer["noul"]
        if not isinstance(value, (int, float)) or not 0.0 <= float(value) <= 1.0:
            raise LayaError(f"probabilité invalide pour {name}")
        return float(value) >= YES_THRESHOLD

    try:
        # 1-4. Moteurs externes, dans l'ordre du stage.
        for name in QUESTION_ORDER[:4]:
            if is_yes(name):
                engine = name.removesuffix("_disponible")
                return {"database_type": engine, "route": "auto", "motif": name}
        # 5. Aucun moteur externe mais stockage intégré annoncé -> none.
        if is_yes("stockage_embarque"):
            return {
                "database_type": "none", "route": "auto", "motif": "stockage_embarque",
            }
        # Rien de déterminé : doute, pas de défaut implicite.
        return {
            "database_type": HUMAIN, "route": "review", "motif": "aucun_mode_determine",
        }
    except _DouteLaya as doubt:
        return {
            "database_type": HUMAIN,
            "route": "review",
            "motif": f"abstention_laya:{doubt.name}",
        }


def build_result(
    doc: str, contract: dict[str, Any] | None, base_url: str, erreur: str | None = None
) -> dict[str, Any]:
    """Construit l'artefact Laya, y compris en cas d'erreur (fail closed).

    ``contract`` absent (illisible) : ``erreur`` porte la cause, la décision est
    ``humain`` / ``review``.
    """
    truncated = len(doc) > MAX_STATE_CHARS
    result: dict[str, Any] = {
        "artefact": "database_type_preselectionne_laya",
        "run_id": str(uuid.uuid4()),
        "horodatage": datetime.now(timezone.utc).isoformat(),
        "source": {
            "sha256": hashlib.sha256(doc.encode("utf-8")).hexdigest(),
            "caracteres": len(doc),
            "tronquee": truncated,
        },
        "contrat": {
            "id": contract["id"] if contract else None,
            "version": contract["version"] if contract else None,
        },
        "base_url": base_url,
    }
    try:
        if contract is None:
            raise LayaError(erreur or "contrat absent")
        payload = call_laya(doc[:MAX_STATE_CHARS], contract, base_url)
        result["decision"] = decide(payload["answers"])
        result["preuve"] = {
            "min_confidence": contract["min_confidence"],
            "max_len": contract["max_len"],
            "reponses": {
                name: {
                    "noul": answer["noul"],
                    "abstention": answer.get("abstention"),
                    "low_confidence": answer.get("low_confidence", False),
                }
                for name, answer in payload["answers"].items()
            },
            "routing_model": payload.get("routing", {}).get("model"),
            "usage": payload.get("usage", {}),
        }
    except LayaError as exc:
        result["decision"] = {
            "database_type": HUMAIN,
            "route": "review",
            "motif": "echec_canal_laya",
        }
        result["erreur"] = str(exc)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--doc", required=True, help="extrait de la doc officielle, ou '-' pour stdin")
    parser.add_argument("--contract", type=Path, default=CONTRACT, help="contrat de questions (JSON)")
    parser.add_argument("--url", default=os.environ.get("LAYA_BASE_URL", "http://127.0.0.1:8000"))
    parser.add_argument("--out", type=Path, help="fichier de sortie ; défaut = stdout")
    args = parser.parse_args()

    doc = sys.stdin.read() if args.doc == "-" else Path(args.doc).read_text(encoding="utf-8")
    try:
        contract, erreur = load_contract(args.contract), None
    except LayaError as exc:
        contract, erreur = None, str(exc)
    result = build_result(doc, contract, args.url, erreur)
    rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0  # l'échec du canal Laya ne bloque pas le workflow : décision `humain`


if __name__ == "__main__":
    raise SystemExit(main())
