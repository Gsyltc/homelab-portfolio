#!/usr/bin/env python3
"""Canal Laya — pré-sélection de la criticité Uptime Kuma (`kuma_level`) via laya-serve (D7).

Produit ``kuma_level_preselectionne_laya`` : une proposition, que l'humain peut ajuster.

Règle de décision (contrat D7) — le « oui » de plus fort score donne le niveau ; à égalité,
la criticité la plus haute (ordre ci-dessous) :
    1. dépendance de plusieurs services (fichiers, base, proxy, authentification)  -> FATAL
    2. domotique critique (serveur domotique, d'équipements, MQ)                    -> FATAL
    3. sécurité, réseau, alertes                                                    -> ERROR
    4. serveur d'automatisation                                                     -> ERROR
    5. serveur de sauvegarde                                                        -> WARN
    6. serveur d'administration                                                     -> WARN
    7. outil de développement                                                       -> INFO
    8. application d'usage courant                                                  -> INFO
    Aucun « oui » (doute Laya ou non)                                               -> humain (fail closed).

Fail closed : si Laya est indisponible, ambigu ou renvoie une réponse invalide,
la décision est ``humain`` / ``route: review``. Python >= 3.9, stdlib uniquement.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))  # laya_extract (module partagé D5 / D6 / D7)
from laya_extract import build_extract  # noqa: E402
CONTRACT = HERE / "kuma-level-preselection.questions.json"
MAX_STATE_CHARS = 50_000  # limite serveur Laya (state)
TIMEOUT_SECONDS = 120  # chargement à froid d'un checkpoint possible
YES_THRESHOLD = 0.5
MODEL = "multilingual"  # checkpoint imposé : les questions du contrat sont en français

HUMAIN = "humain"

# Contrat attendu (D7 v1) : huit questions, de la criticité la plus haute à la plus basse.
# Toute dérive — y compris l'ordre — échoue fermé.
LEVELS = {
    "dependance_multiple": "FATAL",
    "domotique_critique": "FATAL",
    "securite_reseau_alertes": "ERROR",
    "automatisation": "ERROR",
    "sauvegarde": "WARN",
    "administration": "WARN",
    "developpement": "INFO",
    "application": "INFO",
}
QUESTION_ORDER = tuple(LEVELS)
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


def evidence_found(doc: str, question: dict[str, Any]) -> bool:
    """Vrai si l'extrait contient le terme propre à la question (champ `preuve` du contrat).

    Sans champ `preuve`, la question n'est pas soumise à la garde. Un « oui » de Laya sans
    aucun terme de preuve dans l'extrait n'est pas retenu.
    """
    pattern = question.get("preuve")
    return True if not pattern else re.search(pattern, doc, re.IGNORECASE) is not None


def call_laya(state: str, contract: dict[str, Any], base_url: str) -> dict[str, Any]:
    """POST /v1/systemone sur laya-serve (loopback par défaut)."""
    body: dict[str, Any] = {
        "state": {"documentation": state},
        "questions": {
            name: {key: value for key, value in question.items() if key != "preuve"}
            for name, question in contract["questions"].items()
        },
        "min_confidence": contract["min_confidence"],
        "max_len": contract["max_len"],
        # Sans `model`, le serveur route selon la langue du document (anglais) et ignore
        # que les questions sont en français : confiance basse, abstentions en excès.
        "model": MODEL,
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
    usage = payload.get("usage") or {}
    if usage.get("truncated") or usage.get("state_tokens_dropped") or usage.get("truncated_questions"):
        # Un extrait coupé par le serveur peut perdre la phrase décisive : jamais de décision sur un texte partiel.
        raise LayaError("extrait tronqué par le serveur")
    return payload


def decide(
    answers: dict[str, dict[str, Any]],
    evidence: dict[str, bool] | None = None,
    min_confidence: float | None = None,
) -> dict[str, str]:
    """Retient le « oui » de plus fort score — Laya ne choisit jamais.

    Égalité de score : la criticité la plus haute (ordre du contrat). Une question en doute
    (abstention, confiance basse) est écartée ; sans aucun « oui », le doute renvoie à l'humain.
    """
    missing = REQUIRED_QUESTIONS - set(answers)
    if missing:
        raise LayaError(f"réponses Laya incomplètes: {sorted(missing)}")

    yes: list[tuple[float, str]] = []
    doubts: list[str] = []
    for name in QUESTION_ORDER:
        if evidence is not None and evidence.get(name) is False:
            continue  # terme de preuve absent de l'extrait : « non », quel que soit le score de Laya
        answer = answers[name]
        value = answer["noul"]
        if not isinstance(value, (int, float)) or not 0.0 <= float(value) <= 1.0:
            raise LayaError(f"probabilité invalide pour {name}")
        certainty = answer.get("answer_confidence")  # seuil sur `answer_confidence`, jamais sur `confidence`
        if (answer.get("abstention") in ("abstained", "unevaluated") or answer.get("low_confidence") is True
                or (min_confidence is not None and isinstance(certainty, (int, float)) and certainty < min_confidence)):
            doubts.append(name)
        elif float(value) >= YES_THRESHOLD:
            yes.append((float(value), name))
    if yes:
        best = max(yes, key=lambda item: (item[0], -QUESTION_ORDER.index(item[1])))[1]
        return {"kuma_level": LEVELS[best], "route": "auto", "motif": best}
    if doubts:
        return {"kuma_level": HUMAIN, "route": "review", "motif": f"abstention_laya:{doubts[0]}"}
    return {"kuma_level": HUMAIN, "route": "review", "motif": "aucun_niveau_determine"}


def build_result(
    doc: str, contract: dict[str, Any] | None, base_url: str, erreur: str | None = None
) -> dict[str, Any]:
    """Construit l'artefact Laya, y compris en cas d'erreur (fail closed).

    ``contract`` absent (illisible) : ``erreur`` porte la cause, la décision est
    ``humain`` / ``review``.
    """
    truncated = len(doc) > MAX_STATE_CHARS
    result: dict[str, Any] = {
        "artefact": "kuma_level_preselectionne_laya",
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
            # Empreinte du contrat complet (libellés, preuves, seuil) : un réglage ne vaut que pour un contrat donné.
            "empreinte": hashlib.sha256(json.dumps(contract, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16] if contract else None,
        },
        "base_url": base_url,
    }
    try:
        if contract is None:
            raise LayaError(erreur or "contrat absent")
        sent = doc[:MAX_STATE_CHARS]  # ce que Laya lit : la preuve se cherche dans le même texte
        payload = call_laya(sent, contract, base_url)
        evidence = {name: evidence_found(sent, q) for name, q in contract["questions"].items()}
        result["decision"] = decide(payload["answers"], evidence, contract["min_confidence"])
        result["preuve"] = {
            "min_confidence": contract["min_confidence"],
            "max_len": contract["max_len"],
            "reponses": {
                name: {
                    "noul": answer["noul"],
                    "abstention": answer.get("abstention"),
                    "low_confidence": answer.get("low_confidence", False),
                    "answer_confidence": answer.get("answer_confidence"),
                    "preuve_trouvee": evidence[name],
                }
                for name, answer in payload["answers"].items()
            },
            "routing_model": payload.get("routing", {}).get("model"),
            "usage": payload.get("usage", {}),
        }
    except LayaError as exc:
        result["decision"] = {
            "kuma_level": HUMAIN,
            "route": "review",
            "motif": "echec_canal_laya",
        }
        result["erreur"] = str(exc)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--doc", help="extrait déjà préparé, ou '-' pour stdin")
    source.add_argument("--page", type=Path, action="append",
                        help="texte d'une page de la documentation officielle (répétable) : l'extrait est construit par le script")
    parser.add_argument("--contract", type=Path, default=CONTRACT, help="contrat de questions (JSON)")
    parser.add_argument("--url", default=os.environ.get("LAYA_BASE_URL", "http://127.0.0.1:8000"))
    parser.add_argument("--out", type=Path, help="fichier de sortie ; défaut = stdout")
    args = parser.parse_args(argv)

    try:
        contract, erreur = load_contract(args.contract), None
    except LayaError as exc:
        contract, erreur = None, str(exc)
    if args.page:
        text = "\n\n".join(page.read_text(encoding="utf-8") for page in args.page)
        # Extrait ciblé sur les termes de preuve du contrat ; contrat illisible : texte brut, l'échec fermé suit.
        doc = build_extract(contract, text) if contract else text[:MAX_STATE_CHARS]
    else:
        doc = sys.stdin.read() if args.doc == "-" else Path(args.doc).read_text(encoding="utf-8")
    result = build_result(doc, contract, args.url, erreur)
    rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0  # l'échec du canal Laya ne bloque pas le workflow : décision `humain`


if __name__ == "__main__":
    raise SystemExit(main())
