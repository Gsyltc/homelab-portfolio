#!/usr/bin/env python3
"""Tests du canal ombre — réponse Laya factice, aucun réseau, aucune clé."""

from __future__ import annotations

import io
import json
import os
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import compare  # noqa: E402
import preselection_auth as shadow  # noqa: E402


def answers(**values: float) -> dict:
    """Construit des réponses noul gated, toutes 'passed'."""
    return {
        name: {"type": "noul", "noul": value, "abstention": "passed", "low_confidence": False}
        for name, value in values.items()
    }


def all_answers(**overrides: float) -> dict:
    base = {name: 0.05 for name in shadow.QUESTION_ORDER}
    base.update(overrides)
    return answers(**base)


class DecideTests(unittest.TestCase):
    def test_ordre_des_questions_du_contrat(self):
        self.assertEqual(shadow.QUESTION_ORDER, (
            "oidc_disponible",
            "saml_disponible",
            "ldap_disponible",
            "auth_locale_disponible",
            "auth_locale_desactivable",
        ))
        contract = json.loads((HERE / "../../../../homelab/experiments/laya-shadow/decisions/auth-preselection/auth-preselection.questions.json").read_text())
        self.assertEqual(tuple(contract["questions"]), shadow.QUESTION_ORDER)

    def test_oidc_prioritaire_sur_tous_les_autres(self):
        result = shadow.decide(all_answers(
            oidc_disponible=0.96, saml_disponible=0.99, ldap_disponible=0.99,
            auth_locale_disponible=0.99, auth_locale_desactivable=0.99,
        ))
        self.assertEqual(result, {
            "auth_type": "oidc", "route": "auto", "motif": "oidc_disponible",
        })

    def test_saml_si_oidc_non(self):
        result = shadow.decide(all_answers(saml_disponible=0.99, ldap_disponible=0.9))
        self.assertEqual(result, {
            "auth_type": "saml", "route": "auto", "motif": "saml_disponible",
        })

    def test_ldap_si_oidc_et_saml_non(self):
        result = shadow.decide(all_answers(ldap_disponible=0.9,
                                           auth_locale_disponible=0.9))
        self.assertEqual(result, {
            "auth_type": "ldap", "route": "auto", "motif": "ldap_disponible",
        })

    def test_local_si_aucun_mode_federe_et_auth_locale_disponible(self):
        result = shadow.decide(all_answers(auth_locale_disponible=0.9))
        self.assertEqual(result, {
            "auth_type": "local", "route": "auto", "motif": "auth_locale_disponible",
        })

    def test_forwardauth_si_local_et_desactivable(self):
        result = shadow.decide(all_answers(auth_locale_disponible=0.9,
                                           auth_locale_desactivable=0.8))
        self.assertEqual(result, {
            "auth_type": "forwardauth", "route": "auto",
            "motif": "auth_locale_desactivable",
        })

    def test_desactivable_seul_donne_forwardauth_par_defaut(self):
        result = shadow.decide(all_answers(auth_locale_desactivable=0.9))
        self.assertEqual(result["auth_type"], "forwardauth")
        self.assertEqual(result["motif"], "defaut_forwardauth")

    def test_aucun_mode_trouve_donne_forwardauth_par_defaut(self):
        result = shadow.decide(all_answers())
        self.assertEqual(result, {
            "auth_type": "forwardauth", "route": "auto", "motif": "defaut_forwardauth",
        })

    def test_defaut_forwardauth_si_tous_les_modes_sont_non(self):
        result = shadow.decide(all_answers(
            oidc_disponible=0.1, saml_disponible=0.1, ldap_disponible=0.1,
            auth_locale_disponible=0.1, auth_locale_desactivable=0.9,
        ))
        self.assertEqual(result["motif"], "defaut_forwardauth")

    def test_abstention_sur_la_question_decisive_va_a_lhumain(self):
        data = all_answers(oidc_disponible=0.96)
        data["oidc_disponible"]["abstention"] = "abstained"
        data["oidc_disponible"]["low_confidence"] = True
        self.assertEqual(
            shadow.decide(data)["motif"], "abstention_laya:oidc_disponible"
        )

    def test_abstention_sur_un_mode_federe_bloque(self):
        data = all_answers(saml_disponible=0.99)
        data["saml_disponible"]["abstention"] = "abstained"
        self.assertEqual(shadow.decide(data)["auth_type"], "humain")

    def test_abstention_sur_la_desactivabilite_bloque(self):
        data = all_answers(auth_locale_disponible=0.9)
        data["auth_locale_desactivable"]["abstention"] = "unevaluated"
        self.assertEqual(
            shadow.decide(data)["motif"], "abstention_laya:auth_locale_desactivable"
        )

    def test_abstention_en_aval_dun_oui_ne_bloque_pas(self):
        data = all_answers(oidc_disponible=0.96)
        data["saml_disponible"]["abstention"] = "abstained"
        data["ldap_disponible"]["abstention"] = "abstained"
        self.assertEqual(shadow.decide(data)["auth_type"], "oidc")

    def test_reponses_incompletes_echec_ferme(self):
        data = all_answers()
        del data["ldap_disponible"]
        with self.assertRaises(shadow.ShadowError):
            shadow.decide(data)

    def test_probabilite_invalide_echec_ferme(self):
        data = all_answers(oidc_disponible=1.2)
        with self.assertRaises(shadow.ShadowError):
            shadow.decide(data)

    def test_contract_drift_echec_ferme(self):
        contract = json.loads((HERE / "../../../../homelab/experiments/laya-shadow/decisions/auth-preselection/auth-preselection.questions.json").read_text())
        contract["questions"].pop("ldap_disponible")
        with self.assertRaises(shadow.ShadowError):
            shadow.call_laya("doc", contract, "http://127.0.0.1:8000")

    def test_contract_order_drift_echec_ferme(self):
        contract = json.loads((HERE / "../../../../homelab/experiments/laya-shadow/decisions/auth-preselection/auth-preselection.questions.json").read_text())
        contract["questions"] = dict(reversed(list(contract["questions"].items())))
        with self.assertRaises(shadow.ShadowError):
            shadow.call_laya("doc", contract, "http://127.0.0.1:8000")


class CallLayaTests(unittest.TestCase):
    def test_requete_post_loopback_sans_cle(self):
        captured = {}

        class FakeResponse(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        def fake_urlopen(request, timeout):
            captured["url"] = request.full_url
            captured["method"] = request.get_method()
            captured["headers"] = dict(request.header_items())
            captured["body"] = json.loads(request.data.decode("utf-8"))
            captured["timeout"] = timeout
            return FakeResponse(json.dumps({"answers": all_answers()}).encode())

        contract = json.loads((HERE / "../../../../homelab/experiments/laya-shadow/decisions/auth-preselection/auth-preselection.questions.json").read_text())
        with mock.patch.object(shadow.urllib.request, "urlopen", fake_urlopen), \
             mock.patch.dict(os.environ, {}, clear=True):
            shadow.call_laya("doc", contract, "http://127.0.0.1:8000")

        self.assertEqual(captured["url"], "http://127.0.0.1:8000/v1/systemone")
        self.assertEqual(captured["method"], "POST")
        self.assertEqual(captured["body"]["state"], {"documentation": "doc"})
        self.assertEqual(captured["body"]["min_confidence"], 0.8)
        self.assertEqual(captured["body"]["max_len"], 8192)
        self.assertEqual(len(captured["body"]["questions"]), 5)
        self.assertEqual(list(captured["body"]["questions"]), list(shadow.QUESTION_ORDER))
        self.assertFalse(any(k.lower() == "authorization" for k in captured["headers"]))

    def test_bearer_depuis_vault_file(self):
        secret = HERE / "fake-secret.txt"
        secret.write_text("cle-de-test\n", encoding="utf-8")
        captured = {}

        class FakeResponse(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        def fake_urlopen(request, timeout):
            captured["headers"] = dict(request.header_items())
            return FakeResponse(json.dumps({"answers": all_answers()}).encode())

        contract = json.loads((HERE / "../../../../homelab/experiments/laya-shadow/decisions/auth-preselection/auth-preselection.questions.json").read_text())
        try:
            with mock.patch.object(shadow.urllib.request, "urlopen", fake_urlopen), \
                 mock.patch.dict(os.environ, {"LAYA_API_KEY_FILE": str(secret)}, clear=True):
                shadow.call_laya("doc", contract, "http://127.0.0.1:8000")
        finally:
            secret.unlink(missing_ok=True)

        self.assertEqual(captured["headers"]["Authorization"], "Bearer cle-de-test")

    def test_serveur_indisponible_fail_closed(self):
        contract = json.loads((HERE / "../../../../homelab/experiments/laya-shadow/decisions/auth-preselection/auth-preselection.questions.json").read_text())
        with mock.patch.object(shadow.urllib.request, "urlopen",
                               side_effect=urllib.error.URLError("refused")):
            result = shadow.build_result("doc", contract, "http://127.0.0.1:8000")
        self.assertEqual(result["decision"]["auth_type"], "humain")
        self.assertEqual(result["decision"]["route"], "review")
        self.assertIn("erreur", result)
        self.assertNotIn("cle-de-test", json.dumps(result))


class CompareTests(unittest.TestCase):
    def test_accord_keep(self):
        verdict, _ = compare.classify("oidc", "oidc", "auto", "keep", None)
        self.assertEqual(verdict, "accord")

    def test_vrai_positif_saml(self):
        verdict, _ = compare.classify("oidc", "saml", "auto", "modify", "saml")
        self.assertEqual(verdict, "vrai_positif")

    def test_faux_positif(self):
        verdict, _ = compare.classify("oidc", "forwardauth", "auto", "modify", "local")
        self.assertEqual(verdict, "faux_positif")

    def test_abstention_justifiee(self):
        verdict, _ = compare.classify("oidc", "humain", "review", "redo", "local")
        self.assertEqual(verdict, "abstention_justifiee")


if __name__ == "__main__":
    unittest.main()
