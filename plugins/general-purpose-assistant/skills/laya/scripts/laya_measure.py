#!/usr/bin/env python3
"""Mesure Laya : contrat JSON (questions + bloc `regle`) + pages de documentation -> artefact de décision.

Enchaîne : extrait ciblé (``laya_extract``), appel ``/v1/systemone`` (``laya_call``), garde de preuve, règle
(``laya_rules``), échec fermé, réponses normalisées. Le contrat vient de l'appelant ; ce script ne porte ni règle
ni valeur. Laya ne choisit jamais : la règle du contrat tranche sur les scores.

Sortie (JSON, stdout ou ``--out``) : ``artefact``, ``run_id``, ``horodatage``, ``source``, ``contrat``, ``base_url``,
``decision`` (clé nommée par ``regle.cle``, ``route``, ``motif``), ``preuve`` ou ``erreur``.
Champs facultatifs du contrat : ``information_minimale`` (expression : absente de l'extrait, aucun appel, décision
``regle.sans_information``) et ``exclusion_payante`` (signal d'exclusion lu par la règle ``etapes``).
Code 0 même en échec du canal : la décision est alors ``humain`` / ``review`` et ``erreur`` porte la cause.
Clé facultative : ``LAYA_API_KEY_FILE`` (prioritaire) ou ``LAYA_API_KEY`` ; jamais en argument.

Python >= 3.9, stdlib uniquement.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import laya_call  # noqa: E402
from laya_extract import build_extract  # noqa: E402
from laya_rules import LayaError, outcome, check_rule, decide, evidence_found, paid_signals, refuse  # noqa: E402

FAILURE = (LayaError, laya_call.CallError)
FALLBACK_ARTEFACT = "laya_mesure"  # contrat ou règle inutilisable : le nom de l'artefact est inconnu
FALLBACK_RULE = {"cle": "valeur", "valeurs": {}}
FINGERPRINT_EXCLUDED = ("regle", "model")  # la règle et le modèle se consignent ailleurs : l'empreinte suit les questions


def load_contract(path: Path) -> dict[str, Any]:
    """Charge le contrat ; toute lecture ou structure invalide échoue fermé."""
    contract = laya_call.load_contract(path)
    if "id" not in contract or "version" not in contract:
        raise LayaError("contrat invalide: clés manquantes")
    return contract


def fingerprint(contract: dict[str, Any]) -> str:
    """Empreinte des questions du contrat (libellés, preuves, seuil) : un réglage ne vaut que pour un contrat donné."""
    core = {key: value for key, value in contract.items() if key not in FINGERPRINT_EXCLUDED}
    return hashlib.sha256(json.dumps(core, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def _check_answers(answers: dict[str, Any], contract: dict[str, Any]) -> None:
    for name in contract["questions"]:
        answer = answers[name]
        if not isinstance(answer, dict) or answer.get("type") != "noul" or "noul" not in answer:
            raise LayaError(f"réponse Laya invalide pour {name}")


def build_result(doc: str, contract: dict[str, Any] | None, base_url: str, erreur: str | None = None) -> dict[str, Any]:
    """Construit l'artefact, y compris en cas d'erreur (échec fermé).

    ``contract`` absent (illisible) : ``erreur`` porte la cause, la décision est ``humain`` / ``review``.
    """
    rule: dict[str, Any] | None = None
    failure = erreur or "contrat absent"
    if contract is not None:
        try:
            rule, failure = check_rule(contract), ""
        except LayaError as exc:
            failure = str(exc)
    result: dict[str, Any] = {
        "artefact": rule["artefact"] if rule else FALLBACK_ARTEFACT,
        "run_id": str(uuid.uuid4()),
        "horodatage": datetime.now(timezone.utc).isoformat(),
        "source": {
            "sha256": hashlib.sha256(doc.encode("utf-8")).hexdigest(),
            "caracteres": len(doc),
            "tronquee": len(doc) > laya_call.MAX_STATE_CHARS,
        },
        "contrat": {
            "id": contract.get("id") if contract else None,
            "version": contract.get("version") if contract else None,
            "empreinte": fingerprint(contract) if contract else None,
        },
        "base_url": base_url,
    }
    try:
        if rule is None or contract is None:
            raise LayaError(failure)
        sent = doc[:laya_call.MAX_STATE_CHARS]  # ce que Laya lit : la preuve se cherche dans le même texte
        minimal = contract.get("information_minimale")
        if minimal and re.search(minimal, sent, re.IGNORECASE) is None:
            # Aucun terme du sujet dans l'extrait : Laya n'est pas appelé, la règle donne la valeur sans information.
            without = rule["sans_information"]
            result["decision"] = outcome(rule, without["valeur"], "auto", without["motif"])
            result["preuve"] = {"min_confidence": contract["min_confidence"], "max_len": contract["max_len"],
                                "information_minimale": False, "reponses": {}}
            return result
        payload = laya_call.call(sent, contract, base_url)
        _check_answers(payload["answers"], contract)
        evidence = {name: evidence_found(sent, question) for name, question in contract["questions"].items()}
        paid = paid_signals(sent, contract)
        result["decision"] = decide(rule, payload["answers"], evidence, contract["min_confidence"], paid)
        result["preuve"] = {
            "min_confidence": contract["min_confidence"],
            "max_len": contract["max_len"],
            **({"information_minimale": True} if minimal else {}),
            **({"edition_payante": paid} if "exclusion_payante" in contract else {}),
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
    except FAILURE as exc:
        result["decision"] = refuse(rule or FALLBACK_RULE, "echec_canal_laya")
        result["erreur"] = str(exc)[:200]
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--doc", help="extrait déjà préparé, ou '-' pour stdin")
    source.add_argument("--page", type=Path, action="append",
                        help="texte d'une page de documentation (répétable) : l'extrait est construit par le script")
    parser.add_argument("--contract", type=Path, required=True, help="contrat de questions et règle (JSON)")
    parser.add_argument("--url", default=os.environ.get("LAYA_BASE_URL", laya_call.DEFAULT_URL))
    parser.add_argument("--out", type=Path, help="fichier de sortie ; défaut = stdout")
    args = parser.parse_args(argv)

    try:
        contract, erreur = load_contract(args.contract), None
    except FAILURE as exc:
        contract, erreur = None, str(exc)[:200]
    if args.page:
        text = "\n\n".join(page.read_text(encoding="utf-8") for page in args.page)
        # Extrait ciblé sur les termes de preuve du contrat ; contrat illisible : texte brut, l'échec fermé suit.
        doc = build_extract(contract, text) if contract else text[:laya_call.MAX_STATE_CHARS]
    else:
        doc = sys.stdin.read() if args.doc == "-" else Path(args.doc).read_text(encoding="utf-8")
    rendered = json.dumps(build_result(doc, contract, args.url, erreur), ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0  # l'échec du canal Laya ne bloque pas l'appelant : décision `humain`


if __name__ == "__main__":
    raise SystemExit(main())
