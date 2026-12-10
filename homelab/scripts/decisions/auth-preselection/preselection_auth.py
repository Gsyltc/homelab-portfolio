#!/usr/bin/env python3
"""Canal Laya — pré-sélection du type d'authentification via laya-serve.

Produit ``auth_type_preselectionne_laya`` ; la fiche `auth-preselection-laya`
le traduit en ``auth_type_preselectionne``.

Règle de décision demandée (contrat v5) — ordre de priorité strict :
    1. OIDC / SSO / OAuth disponible                  -> oidc
    2. sinon, SAML disponible                         -> saml
    3. sinon, LDAP disponible                         -> ldap
    4. sinon, auth locale disponible                  -> local
    5. si auth locale disponible ET désactivable      -> forwardauth
    Aucun mode déterminé                              -> forwardauth (par défaut)
    Doute Laya (abstention sur la question décisive)  -> humain (fail closed).

Chaque « non » doit être une réponse Laya confiante : une abstention sur la
question en cours renvoie à l'humain. Dès qu'un « oui » a tranché, les questions
suivantes ne sont plus consultées.

NOTE : SAML et LDAP ne sont pas implémentés en aval (ADR-0024) : la fiche
`auth-preselection-laya` ne les recommande pas et renvoie à l'humain.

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
CONTRACT = HERE / "auth-preselection.questions.json"
MAX_STATE_CHARS = 50_000  # limite serveur Laya (state)
TIMEOUT_SECONDS = 120  # chargement à froid d'un checkpoint possible
YES_THRESHOLD = 0.5

HUMAIN = "humain"

# Contrat attendu (v5) : cinq questions, dans l'ordre de priorité imposé.
# Toute dérive du contrat — y compris l'ordre — échoue fermé : on ne décide
# jamais sur un jeu de questions dont on ne connaît pas la sémantique.
QUESTION_ORDER = (
    "oidc_disponible",
    "saml_disponible",
    "ldap_disponible",
    "auth_locale_disponible",
    "auth_locale_desactivable",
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
    """Clé facultative : secret Vault (_FILE) d'abord, variable directe ensuite.

    Aucune clé n'est écrite dans le code, les logs ou l'artefact de sortie.
    Si le serveur n'a pas défini LAYA_API_KEY, aucun en-tête n'est envoyé.
    """
    secret_file = os.environ.get("LAYA_API_KEY_FILE")
    if secret_file:
        try:
            return Path(secret_file).read_text(encoding="utf-8").strip() or None
        except OSError as exc:
            raise LayaError(f"LAYA_API_KEY_FILE illisible: {exc.strerror}") from exc
    return os.environ.get("LAYA_API_KEY") or None


def call_laya(state: str, contract: dict[str, Any], base_url: str) -> dict[str, Any]:
    """POST /v1/systemone sur laya-serve (loopback par défaut).

    ``urllib.request.Request`` construit la requête ; ``urlopen`` l'envoie et
    ``json.load`` décode la réponse. Rien ne quitte la machine : l'adresse par
    défaut est 127.0.0.1:8000, le service laya-serve déployé dans le homelab.
    """
    body: dict[str, Any] = {
        "state": {"documentation": state},
        "questions": contract["questions"],
        "min_confidence": contract["min_confidence"],
        # Sans max_len, le serveur tronque silencieusement la doc (usage.truncated).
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
    """Applique la chaîne de priorité du contrat v5 — Laya ne choisit jamais.

    Les cinq questions sont évaluées dans l'ordre imposé : oidc, saml, ldap,
    auth locale, puis désactivabilité de l'auth locale. Le type d'auth final
    est toujours produit par cette fonction, jamais par le modèle.
    """
    missing = REQUIRED_QUESTIONS - set(answers)
    if missing:
        raise LayaError(f"réponses Laya incomplètes: {sorted(missing)}")

    class _DouteLaya(Exception):
        """Abstention sur une question dont la décision dépend."""

        def __init__(self, name: str):
            self.name = name

    def is_yes(name: str) -> bool:
        """Oui/non confiant ; un doute sur cette question renvoie à l'humain."""
        answer = answers[name]
        gate = answer.get("abstention")
        if gate in ("abstained", "unevaluated") or answer.get("low_confidence") is True:
            raise _DouteLaya(name)
        value = answer["noul"]
        if not isinstance(value, (int, float)) or not 0.0 <= float(value) <= 1.0:
            raise LayaError(f"probabilité invalide pour {name}")
        return float(value) >= YES_THRESHOLD

    try:
        # 1. OIDC / SSO / OAuth — prioritaire, sans critère de gratuité.
        if is_yes("oidc_disponible"):
            return {"auth_type": "oidc", "route": "auto", "motif": "oidc_disponible"}
        # 2. SAML — uniquement si OIDC/SSO/OAuth non.
        if is_yes("saml_disponible"):
            return {"auth_type": "saml", "route": "auto", "motif": "saml_disponible"}
        # 3. LDAP — uniquement si OIDC/SSO/OAuth et SAML non.
        if is_yes("ldap_disponible"):
            return {"auth_type": "ldap", "route": "auto", "motif": "ldap_disponible"}
        # 4. Auth locale — uniquement si aucun mode fédéré n'est disponible.
        if is_yes("auth_locale_disponible"):
            # 5. ForwardAuth — priorité sur local si elle est désactivable.
            if is_yes("auth_locale_desactivable"):
                return {
                    "auth_type": "forwardauth",
                    "route": "auto",
                    "motif": "auth_locale_desactivable",
                }
            return {"auth_type": "local", "route": "auto", "motif": "auth_locale_disponible"}
        # Aucun mode trouvé : ForwardAuth par défaut (demande explicite).
        return {
            "auth_type": "forwardauth",
            "route": "auto",
            "motif": "defaut_forwardauth",
        }
    except _DouteLaya as doubt:
        return {
            "auth_type": HUMAIN,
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
        "artefact": "auth_type_preselectionne_laya",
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
            "auth_type": HUMAIN,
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
