#!/usr/bin/env python3
"""Appelle `POST /v1/systemone` de `laya-serve` avec un contrat de questions fourni par l'appelant.

Le contrat (JSON) vient du workflow appelant ; ce script ne porte aucune décision.
Contrat attendu : ``questions`` (objet), ``min_confidence``, ``max_len``, ``model`` (facultatif).
Le champ ``preuve`` d'une question est propre au contrat (garde de preuve de ``laya_measure``) : jamais envoyé au serveur.
Sortie : la réponse JSON du serveur, inchangée (stdout ou ``--out``).
Codes : 0 réponse valide ; 4 échec (serveur, réponse ou contrat invalide).
Clé facultative : ``LAYA_API_KEY_FILE`` (prioritaire) ou ``LAYA_API_KEY`` ; jamais en argument.

Python >= 3.9, stdlib uniquement.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_URL = "http://127.0.0.1:8000"
MAX_STATE_CHARS = 50_000  # limite serveur sur `state`
TIMEOUT_SECONDS = 120  # chargement à froid d'un checkpoint possible
EXIT_FAILURE = 4
CONTRACT_ONLY_FIELDS = ("preuve",)  # champs d'une question lus par l'appelant, inconnus du serveur


class CallError(RuntimeError):
    """Appel impossible ou réponse inutilisable."""


def api_key() -> str | None:
    """Clé facultative : fichier (secret monté) d'abord, variable directe ensuite."""
    secret_file = os.environ.get("LAYA_API_KEY_FILE")
    if secret_file:
        try:
            return Path(secret_file).read_text(encoding="utf-8").strip() or None
        except OSError as exc:
            raise CallError(f"LAYA_API_KEY_FILE illisible: {exc.strerror}") from exc
    return os.environ.get("LAYA_API_KEY") or None


def load_contract(path: Path) -> dict[str, Any]:
    try:
        contract = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise CallError(f"contrat illisible: {type(exc).__name__}") from exc
    keys = ("questions", "min_confidence", "max_len")
    if not isinstance(contract, dict) or any(key not in contract for key in keys):
        raise CallError("contrat invalide: clés manquantes")
    if not isinstance(contract["questions"], dict) or not contract["questions"]:
        raise CallError("contrat invalide: questions")
    return contract


def call(doc: str, contract: dict[str, Any], base_url: str) -> dict[str, Any]:
    """Envoie le document (tronqué à la limite serveur) et retourne la réponse validée."""
    body = {
        "state": {"documentation": doc[:MAX_STATE_CHARS]},
        "questions": {
            name: {key: value for key, value in question.items() if key not in CONTRACT_ONLY_FIELDS}
            if isinstance(question, dict) else question
            for name, question in contract["questions"].items()
        },
        "min_confidence": contract["min_confidence"],
        # Sans max_len, le serveur tronque silencieusement le document.
        "max_len": contract["max_len"],
    }
    if contract.get("model"):
        # Texte non anglais ou questions non anglaises : imposer le checkpoint, sinon le serveur route
        # selon la langue du document.
        body["model"] = contract["model"]
    headers = {"content-type": "application/json"}
    key = api_key()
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
        raise CallError(f"laya-serve HTTP {exc.code}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise CallError("laya-serve indisponible") from exc
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise CallError("réponse Laya non JSON") from exc
    answers = payload.get("answers") if isinstance(payload, dict) else None
    if not isinstance(answers, dict) or set(contract["questions"]) - set(answers):
        raise CallError("réponse Laya incomplète")
    usage = payload.get("usage") or {}
    if usage.get("truncated") or usage.get("state_tokens_dropped") or usage.get("truncated_questions"):
        raise CallError("document tronqué par le serveur : réduire ou cibler l'extrait")
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--contract", type=Path, required=True, help="contrat de questions (JSON)")
    parser.add_argument("--doc", required=True, help="document source, ou '-' pour stdin")
    parser.add_argument("--url", default=os.environ.get("LAYA_BASE_URL", DEFAULT_URL))
    parser.add_argument("--out", type=Path, help="fichier de sortie ; défaut = stdout")
    args = parser.parse_args(argv)
    try:
        doc = sys.stdin.read() if args.doc == "-" else Path(args.doc).read_text(encoding="utf-8")
        payload = call(doc, load_contract(args.contract), args.url)
    except (CallError, OSError, UnicodeDecodeError) as exc:
        sys.stderr.write(f"laya_call: {exc}\n")
        return EXIT_FAILURE
    rendered = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
