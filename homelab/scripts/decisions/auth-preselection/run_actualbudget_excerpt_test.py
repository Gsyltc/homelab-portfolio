#!/usr/bin/env python3
"""Test réel : documentation Actual Budget (HOM-324) vs contrat v5, en local.

Trois variantes sur le même contrat de 5 questions `noul`, checkpoint
`multilingual` chargé depuis le cache HuggingFace local (aucun appel réseau
pour les poids). La règle déterministe est celle du contrat (bloc `regle`), appliquée
par le moteur de la skill `laya` : même évaluateur, pas une copie.

  A  doc entière (bruit de navigation inclus) -> max_len=8192
  B  extrait compact (passages décisifs)      -> max_len=8192
  C  extrait ciblé PAR QUESTION               -> max_len=8192

Aucun effet de bord sur le workflow existant.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "plugins" / "general-purpose-assistant" / "skills" / "laya" / "scripts"))
import laya_measure  # noqa: E402
import laya_rules  # noqa: E402
DOC = HERE / "actualbudget-oauth-doc.txt"
CONTRACT = HERE / "auth-preselection.questions.json"
MODEL = os.environ.get(
    "LAYA_MODEL_PATH",
    "/root/.cache/huggingface/hub/models--convaiinnovations--laya/snapshots/"
    "fd4f9dbcf4fde222fd43174bdd4c3b08b789e4e1/multilingual",
)
MAX_LEN = 8192
RULE = laya_rules.check_rule(laya_measure.load_contract(CONTRACT))


def decide(scores: dict) -> dict:
    return laya_rules.decide(RULE, scores)

EXTRAIT_COMPACT = """Authenticating with an OpenID Provider.
This feature requires use of Actual Server. If you require a more robust \
authentication method than a server password, it is recommended to use an \
OpenID provider. To enable this feature, you can use a configuration file \
config.json on the Actual server, or use the UI.
"openId": { "discoveryURL": "...", "client_id": "...", "client_secret": "...", \
"server_hostname": "...", "authMethod": "openid" // or "oauth2" }
ACTUAL_OPENID_AUTH_METHOD — Tells the server whether it should use the OpenID \
(OIDC) or a more general OAuth2 flow. Possible Values: openid (default), oauth2.
ACTUAL_OPENID_ENFORCE — Forces OpenID/OAuth2 authentication as the only allowed \
login method when set to true. Example Value: true or false (default is false).
Navigate into any Budget file, then in the Settings, click on Start using OpenID."""

NEUTRE = "Actual Budget server authentication configuration."

EXTRAITS_PAR_QUESTION = {
    "oidc_disponible": (
        "It is recommended to use an OpenID provider. To enable this feature, "
        "you can use a configuration file config.json on the Actual server, or "
        "use the UI. Click on Start using OpenID. authMethod: openid."
    ),
    "saml_disponible": NEUTRE,
    "ldap_disponible": NEUTRE,
    "auth_locale_disponible": (
        "If you require a more robust authentication method than a server "
        "password, it is recommended to use an OpenID provider."
    ),
    "auth_locale_desactivable": (
        "ACTUAL_OPENID_ENFORCE — Forces OpenID/OAuth2 authentication as the only "
        "allowed login method when set to true."
    ),
}


def scores_from(out: dict, names: list[str]) -> dict:
    return {
        name: {
            "noul": round(float(out["answers"][name]["noul"]), 4),
            "abstention": out["answers"][name].get("abstention"),
            "low_confidence": out["answers"][name].get("low_confidence", False),
        }
        for name in names
    }


def summarize(out: dict, names: list[str], scores: dict) -> dict:
    return {
        "tokens": out["usage"]["state_tokens"],
        "dropped": out["usage"]["state_tokens_dropped"],
        "truncated": out["usage"]["truncated"],
        "scores": scores,
        "decision": decide(scores),  # importé : implémentation réelle du canal Laya
    }


def main() -> int:
    import laya

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--doc", type=Path, default=DOC,
                        help="doc entière ; défaut = fichier actualbudget-oauth-doc.txt")
    parser.add_argument("--out", type=Path, default=HERE / "actualbudget-excerpt-results.json")
    args = parser.parse_args()

    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    questions = contract["questions"]
    names = list(questions)
    # Le corpus brut peut ne pas être présent dans un jeu de tests (résultats
    # purgés) : on retombe alors sur l'extrait compact, déjà embarqué.
    doc = (args.doc.read_text(encoding="utf-8")
           if args.doc.is_file() else EXTRAIT_COMPACT)
    agent = laya.Agent(MODEL)
    results: dict = {}

    out_a = agent.predict(doc, questions, max_len=MAX_LEN,
                          min_confidence=contract["min_confidence"])
    results["A_doc_entiere"] = summarize(
        out_a, names, scores_from(out_a, names))

    out_b = agent.predict(EXTRAIT_COMPACT, questions, max_len=MAX_LEN,
                          min_confidence=contract["min_confidence"])
    results["B_extrait_compact"] = summarize(
        out_b, names, scores_from(out_b, names))

    scores_c: dict = {}
    tokens_c = dropped_c = 0
    for name in names:
        out_c = agent.predict(
            EXTRAITS_PAR_QUESTION[name], {name: questions[name]},
            max_len=MAX_LEN, min_confidence=contract["min_confidence"],
        )
        scores_c.update(scores_from(out_c, [name]))
        tokens_c += out_c["usage"]["state_tokens"]
        dropped_c += out_c["usage"]["state_tokens_dropped"]
    results["C_extraits_cibles"] = {
        "tokens": tokens_c,
        "dropped": dropped_c,
        "truncated": False,
        "scores": scores_c,
        "decision": decide(scores_c),
    }

    results["reference_hom324"] = {
        "auth_type": "oidc",
        "source": "Proposition D5 du Tech Lead, HOM-324 (gate pas encore repondu)",
    }
    rendered = json.dumps(results, ensure_ascii=False, indent=2) + "\n"
    args.out.write_text(rendered, encoding="utf-8")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
