#!/usr/bin/env python3
"""Canal Laya — pré-sélection du type d'authentification via laya-serve.

Produit ``auth_type_preselectionne_laya`` ; la fiche `auth-preselection-laya`
le traduit en ``auth_type_preselectionne``.

Règle de décision (contrat v6) — ordre de priorité strict :
    1. OIDC disponible, sinon OAuth 2.0 de connexion      -> oidc
       (exclu si l'extrait signale une édition payante)
    2. sinon, SAML ou LDAP disponible (hors édition payante) -> humain (non implémentés, ADR-0024)
    3. sinon, auth locale disponible                      -> local
    4. si auth locale disponible ET désactivable          -> forwardauth
    Aucun mode déterminé, avec ou sans information        -> forwardauth (par défaut)
    Doute Laya (abstention sur la question décisive)      -> humain (fail closed).

Chaque « non » doit être une réponse Laya confiante : une abstention sur la
question en cours renvoie à l'humain. Dès qu'un « oui » a tranché, les questions
suivantes ne sont plus consultées.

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
SKILL_SCRIPTS = HERE.parents[3] / "plugins" / "general-purpose-assistant" / "skills" / "laya" / "scripts"
sys.path.insert(0, str(SKILL_SCRIPTS))  # laya_extract (skill `laya`)
from laya_extract import build_extract  # noqa: E402
CONTRACT = HERE / "auth-preselection.questions.json"
MAX_STATE_CHARS = 50_000  # limite serveur Laya (state)
TIMEOUT_SECONDS = 120  # chargement à froid d'un checkpoint possible
YES_THRESHOLD = 0.5
MODEL = "multilingual"  # checkpoint imposé : les questions du contrat sont en français

HUMAIN = "humain"

# Contrat attendu (v6) : six questions, dans l'ordre de priorité imposé.
# Toute dérive du contrat — y compris l'ordre — échoue fermé : on ne décide
# jamais sur un jeu de questions dont on ne connaît pas la sémantique.
QUESTION_ORDER = (
    "oidc_disponible",
    "oauth_disponible",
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


def evidence_found(doc: str, question: dict[str, Any]) -> bool:
    """Vrai si l'extrait contient le terme propre à la question (champ `preuve` du contrat).

    Sans champ `preuve`, la question n'est pas soumise à la garde. Laya reconnaît un thème
    (authentification externe), pas la présence d'une fonctionnalité : un « oui » sans le
    terme de la question n'est pas retenu.
    """
    pattern = question.get("preuve")
    return True if not pattern else re.search(pattern, doc, re.IGNORECASE) is not None


def edition_payante(doc: str, contract: dict[str, Any]) -> dict[str, bool]:
    """Pour chaque mode fédéré (`oidc`, `saml`, `ldap`) : un signal d'offre payante figure-t-il près de son terme ?

    Règle du champ `exclusion_payante` : `termes` (un motif par mode), `signal`, `fenetre` (caractères de part
    et d'autre du terme). Laya ne distingue pas l'édition (« gratuit » et « réservé au payant » obtiennent tous
    deux plus de 0,9) : la lecture est lexicale. Sans champ : aucun mode n'est exclu.
    """
    rule = contract.get("exclusion_payante")
    if not rule:
        return {}
    signal, window = re.compile(rule["signal"], re.IGNORECASE), int(rule["fenetre"])
    return {
        mode: any(
            signal.search(doc[max(0, m.start() - window): m.end() + window]) is not None
            for m in re.finditer(terms, doc, re.IGNORECASE)
        )
        for mode, terms in rule["termes"].items()
    }


def call_laya(state: str, contract: dict[str, Any], base_url: str) -> dict[str, Any]:
    """POST /v1/systemone sur laya-serve (loopback par défaut).

    ``urllib.request.Request`` construit la requête ; ``urlopen`` l'envoie et
    ``json.load`` décode la réponse. Rien ne quitte la machine : l'adresse par
    défaut est 127.0.0.1:8000, le service laya-serve déployé dans le homelab.
    """
    body: dict[str, Any] = {
        "state": {"documentation": state},
        "questions": {
            name: {key: value for key, value in question.items() if key != "preuve"}
            for name, question in contract["questions"].items()
        },
        "min_confidence": contract["min_confidence"],
        # Sans max_len, le serveur tronque silencieusement la doc (usage.truncated).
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
    payant: dict[str, bool] | None = None,
) -> dict[str, Any]:
    """Applique la chaîne de priorité du contrat v6 — Laya ne choisit jamais.

    Les six questions sont évaluées dans l'ordre imposé : oidc, oauth, saml, ldap,
    auth locale, puis désactivabilité de l'auth locale. Le type d'auth final
    est toujours produit par cette fonction, jamais par le modèle.
    `payant` : modes (`oidc`, `saml`, `ldap`) que l'extrait signale en édition payante ; ils sont exclus
    (la chaîne continue) et l'exclusion est consignée dans `exclusions`.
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
        if evidence is not None and evidence.get(name) is False:
            return False  # terme absent de l'extrait : « non », quelle que soit la réponse de Laya
        answer = answers[name]
        gate = answer.get("abstention")
        if gate in ("abstained", "unevaluated") or answer.get("low_confidence") is True:
            raise _DouteLaya(name)
        # Seuil sur `answer_confidence` (probabilité de la réponse rendue), jamais sur `confidence`.
        certainty = answer.get("answer_confidence")
        if min_confidence is not None and isinstance(certainty, (int, float)) and certainty < min_confidence:
            raise _DouteLaya(name)
        value = answer["noul"]
        if not isinstance(value, (int, float)) or not 0.0 <= float(value) <= 1.0:
            raise LayaError(f"probabilité invalide pour {name}")
        return float(value) >= YES_THRESHOLD

    exclusions: list[str] = []
    payant = payant or {}

    def done(decision: dict[str, Any]) -> dict[str, Any]:
        return {**decision, "exclusions": exclusions} if exclusions else decision

    try:
        # 1. OIDC, sinon OAuth 2.0 de connexion — prioritaires, sauf édition payante (exclus).
        for question in ("oidc_disponible", "oauth_disponible"):
            if is_yes(question):
                if payant.get("oidc"):
                    exclusions.append("oidc_edition_payante")
                    break
                return done({"auth_type": "oidc", "route": "auto", "motif": question})
        # 2. SAML ou LDAP : non implémentés en aval (ADR-0024), jamais de choix implicite ; exclus si payants.
        for question in ("saml_disponible", "ldap_disponible"):
            mode = question.split("_")[0]
            if is_yes(question):
                if payant.get(mode):
                    exclusions.append(f"{mode}_edition_payante")
                    continue
                return done({"auth_type": HUMAIN, "route": "review", "motif": f"{mode}_non_implemente"})
        # 3. Auth locale — uniquement si aucun mode fédéré n'est retenu.
        if is_yes("auth_locale_disponible"):
            # 4. ForwardAuth — priorité sur local si elle est désactivable.
            if is_yes("auth_locale_desactivable"):
                return done({"auth_type": "forwardauth", "route": "auto", "motif": "auth_locale_desactivable"})
            return done({"auth_type": "local", "route": "auto", "motif": "auth_locale_disponible"})
        # Aucun mode trouvé : ForwardAuth par défaut (demande explicite).
        return done({"auth_type": "forwardauth", "route": "auto", "motif": "defaut_forwardauth"})
    except _DouteLaya as doubt:
        return done({
            "auth_type": HUMAIN,
            "route": "review",
            "motif": f"abstention_laya:{doubt.name}",
        })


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
            # Empreinte du contrat complet (libellés, preuves, seuil) : un réglage ne vaut que pour un contrat donné.
            "empreinte": hashlib.sha256(json.dumps(contract, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16] if contract else None,
        },
        "base_url": base_url,
    }
    try:
        if contract is None:
            raise LayaError(erreur or "contrat absent")
        sent = doc[:MAX_STATE_CHARS]  # ce que Laya lit : la preuve se cherche dans le même texte
        minimal = contract.get("information_minimale")
        if minimal and re.search(minimal, sent, re.IGNORECASE) is None:
            # Aucun terme d'authentification dans l'extrait : Laya n'est pas appelé, ForwardAuth par défaut
            # (ADR-0065). La justification du stage signale l'absence d'information.
            result["decision"] = {"auth_type": "forwardauth", "route": "auto", "motif": "defaut_forwardauth_sans_information"}
            result["preuve"] = {"min_confidence": contract["min_confidence"], "max_len": contract["max_len"],
                                "information_minimale": False, "reponses": {}}
            return result
        payload = call_laya(sent, contract, base_url)
        evidence = {name: evidence_found(sent, q) for name, q in contract["questions"].items()}
        payant = edition_payante(sent, contract)
        result["decision"] = decide(payload["answers"], evidence, contract["min_confidence"], payant)
        result["preuve"] = {
            "min_confidence": contract["min_confidence"],
            "max_len": contract["max_len"],
            "information_minimale": True,
            "edition_payante": payant,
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
            "auth_type": HUMAIN,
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
