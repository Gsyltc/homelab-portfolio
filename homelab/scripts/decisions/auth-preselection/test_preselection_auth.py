#!/usr/bin/env python3
"""Tests du canal Laya — réponse Laya factice, aucun réseau, aucune clé."""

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

import preselection_auth as laya  # noqa: E402


def answers(**values: float) -> dict:
    """Construit des réponses noul gated, toutes 'passed'."""
    return {
        name: {"type": "noul", "noul": value, "abstention": "passed", "low_confidence": False}
        for name, value in values.items()
    }


def all_answers(**overrides: float) -> dict:
    base = {name: 0.05 for name in laya.QUESTION_ORDER}
    base.update(overrides)
    return answers(**base)


class DecideTests(unittest.TestCase):
    def test_ordre_des_questions_du_contrat(self):
        self.assertEqual(laya.QUESTION_ORDER, (
            "oidc_disponible",
            "oauth_disponible",
            "saml_disponible",
            "ldap_disponible",
            "auth_locale_disponible",
            "auth_locale_desactivable",
        ))
        contract = json.loads((HERE / "auth-preselection.questions.json").read_text())
        self.assertEqual(tuple(contract["questions"]), laya.QUESTION_ORDER)

    def test_oidc_prioritaire_sur_tous_les_autres(self):
        result = laya.decide(all_answers(
            oidc_disponible=0.96, saml_disponible=0.99, ldap_disponible=0.99,
            auth_locale_disponible=0.99, auth_locale_desactivable=0.99,
        ))
        self.assertEqual(result, {
            "auth_type": "oidc", "route": "auto", "motif": "oidc_disponible",
        })

    def test_oauth_si_oidc_non_donne_oidc(self):
        result = laya.decide(all_answers(oauth_disponible=0.96, saml_disponible=0.99))
        self.assertEqual(result, {
            "auth_type": "oidc", "route": "auto", "motif": "oauth_disponible",
        })

    def test_saml_renvoye_a_l_humain(self):
        result = laya.decide(all_answers(saml_disponible=0.99, ldap_disponible=0.9,
                                           auth_locale_disponible=0.9))
        self.assertEqual(result, {
            "auth_type": "humain", "route": "review", "motif": "saml_non_implemente",
        })

    def test_ldap_renvoye_a_l_humain(self):
        result = laya.decide(all_answers(ldap_disponible=0.9,
                                           auth_locale_disponible=0.9))
        self.assertEqual(result, {
            "auth_type": "humain", "route": "review", "motif": "ldap_non_implemente",
        })

    def test_oidc_payant_exclu_la_chaine_continue(self):
        result = laya.decide(all_answers(oidc_disponible=0.97, auth_locale_disponible=0.9), payant={"oidc": True})
        self.assertEqual(result, {
            "auth_type": "local", "route": "auto", "motif": "auth_locale_disponible",
            "exclusions": ["oidc_edition_payante"],
        })

    def test_oidc_payant_exclu_oauth_aussi(self):
        result = laya.decide(all_answers(oauth_disponible=0.97), payant={"oidc": True})
        self.assertEqual(result["motif"], "defaut_forwardauth")
        self.assertEqual(result["exclusions"], ["oidc_edition_payante"])

    def test_oidc_payant_puis_saml_va_a_l_humain(self):
        result = laya.decide(all_answers(oidc_disponible=0.97, saml_disponible=0.97), payant={"oidc": True})
        self.assertEqual(result["motif"], "saml_non_implemente")
        self.assertEqual(result["exclusions"], ["oidc_edition_payante"])

    def test_payant_sans_oidc_n_exclut_rien(self):
        result = laya.decide(all_answers(auth_locale_disponible=0.9), payant={"oidc": True, "saml": True, "ldap": True})
        self.assertNotIn("exclusions", result)

    def test_abstention_oauth_apres_oidc_non_va_a_l_humain(self):
        data = all_answers()
        data["oauth_disponible"]["abstention"] = "abstained"
        self.assertEqual(laya.decide(data)["motif"], "abstention_laya:oauth_disponible")

    def test_local_si_aucun_mode_federe_et_auth_locale_disponible(self):
        result = laya.decide(all_answers(auth_locale_disponible=0.9))
        self.assertEqual(result, {
            "auth_type": "local", "route": "auto", "motif": "auth_locale_disponible",
        })

    def test_forwardauth_si_local_et_desactivable(self):
        result = laya.decide(all_answers(auth_locale_disponible=0.9,
                                           auth_locale_desactivable=0.8))
        self.assertEqual(result, {
            "auth_type": "forwardauth", "route": "auto",
            "motif": "auth_locale_desactivable",
        })

    def test_desactivable_seul_donne_forwardauth_par_defaut(self):
        result = laya.decide(all_answers(auth_locale_desactivable=0.9))
        self.assertEqual(result["auth_type"], "forwardauth")
        self.assertEqual(result["motif"], "defaut_forwardauth")

    def test_aucun_mode_trouve_donne_forwardauth_par_defaut(self):
        result = laya.decide(all_answers())
        self.assertEqual(result, {
            "auth_type": "forwardauth", "route": "auto", "motif": "defaut_forwardauth",
        })

    def test_defaut_forwardauth_si_tous_les_modes_sont_non(self):
        result = laya.decide(all_answers(
            oidc_disponible=0.1, saml_disponible=0.1, ldap_disponible=0.1,
            auth_locale_disponible=0.1, auth_locale_desactivable=0.9,
        ))
        self.assertEqual(result["motif"], "defaut_forwardauth")

    def test_abstention_sur_la_question_decisive_va_a_lhumain(self):
        data = all_answers(oidc_disponible=0.96)
        data["oidc_disponible"]["abstention"] = "abstained"
        data["oidc_disponible"]["low_confidence"] = True
        self.assertEqual(
            laya.decide(data)["motif"], "abstention_laya:oidc_disponible"
        )

    def test_abstention_sur_un_mode_federe_bloque(self):
        data = all_answers(saml_disponible=0.99)
        data["saml_disponible"]["abstention"] = "abstained"
        self.assertEqual(laya.decide(data)["motif"], "abstention_laya:saml_disponible")

    def test_abstention_sur_la_desactivabilite_bloque(self):
        data = all_answers(auth_locale_disponible=0.9)
        data["auth_locale_desactivable"]["abstention"] = "unevaluated"
        self.assertEqual(
            laya.decide(data)["motif"], "abstention_laya:auth_locale_desactivable"
        )

    def test_abstention_en_aval_dun_oui_ne_bloque_pas(self):
        data = all_answers(oidc_disponible=0.96)
        data["saml_disponible"]["abstention"] = "abstained"
        data["ldap_disponible"]["abstention"] = "abstained"
        self.assertEqual(laya.decide(data)["auth_type"], "oidc")

    def test_reponses_incompletes_echec_ferme(self):
        data = all_answers()
        del data["ldap_disponible"]
        with self.assertRaises(laya.LayaError):
            laya.decide(data)

    def test_probabilite_invalide_echec_ferme(self):
        data = all_answers(oidc_disponible=1.2)
        with self.assertRaises(laya.LayaError):
            laya.decide(data)

    def test_contract_drift_echec_ferme(self):
        contract = json.loads((HERE / "auth-preselection.questions.json").read_text())
        contract["questions"].pop("ldap_disponible")
        with self.assertRaises(laya.LayaError):
            laya.call_laya("doc", contract, "http://127.0.0.1:8000")

    def test_contract_order_drift_echec_ferme(self):
        contract = json.loads((HERE / "auth-preselection.questions.json").read_text())
        contract["questions"] = dict(reversed(list(contract["questions"].items())))
        with self.assertRaises(laya.LayaError):
            laya.call_laya("doc", contract, "http://127.0.0.1:8000")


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

        contract = json.loads((HERE / "auth-preselection.questions.json").read_text())
        with mock.patch.object(laya.urllib.request, "urlopen", fake_urlopen), \
             mock.patch.dict(os.environ, {}, clear=True):
            laya.call_laya("doc", contract, "http://127.0.0.1:8000")

        self.assertEqual(captured["url"], "http://127.0.0.1:8000/v1/systemone")
        self.assertEqual(captured["method"], "POST")
        self.assertEqual(captured["body"]["state"], {"documentation": "doc"})
        self.assertEqual(captured["body"]["min_confidence"], 0.8)
        self.assertEqual(captured["body"]["max_len"], 8192)
        self.assertEqual(captured["body"]["model"], "multilingual")
        self.assertEqual(len(captured["body"]["questions"]), 6)
        self.assertEqual(list(captured["body"]["questions"]), list(laya.QUESTION_ORDER))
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

        contract = json.loads((HERE / "auth-preselection.questions.json").read_text())
        try:
            with mock.patch.object(laya.urllib.request, "urlopen", fake_urlopen), \
                 mock.patch.dict(os.environ, {"LAYA_API_KEY_FILE": str(secret)}, clear=True):
                laya.call_laya("doc", contract, "http://127.0.0.1:8000")
        finally:
            secret.unlink(missing_ok=True)

        self.assertEqual(captured["headers"]["Authorization"], "Bearer cle-de-test")

    def test_serveur_indisponible_fail_closed(self):
        contract = json.loads((HERE / "auth-preselection.questions.json").read_text())
        with mock.patch.object(laya.urllib.request, "urlopen",
                               side_effect=urllib.error.URLError("refused")):
            result = laya.build_result("Login with a password.", contract, "http://127.0.0.1:8000")
        self.assertEqual(result["decision"]["auth_type"], "humain")
        self.assertEqual(result["decision"]["route"], "review")
        self.assertIn("erreur", result)
        self.assertNotIn("cle-de-test", json.dumps(result))


class ContratIllisibleTests(unittest.TestCase):
    """Échec fermé : l'artefact est écrit même si le contrat est inutilisable."""

    def run_main(self, contract_path: Path) -> dict:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            doc, out = Path(tmp) / "doc.txt", Path(tmp) / "out.json"
            doc.write_text("extrait", encoding="utf-8")
            argv = ["x", "--doc", str(doc), "--contract", str(contract_path), "--out", str(out)]
            with mock.patch.object(sys, "argv", argv):
                self.assertEqual(laya.main(), 0)
            return json.loads(out.read_text(encoding="utf-8"))

    def test_contrat_absent(self):
        result = self.run_main(HERE / "absent.json")
        self.assertEqual(result["decision"]["auth_type"], "humain")
        self.assertEqual(result["decision"]["route"], "review")
        self.assertIn("contrat illisible", result["erreur"])

    def test_contrat_json_invalide(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text("{", encoding="utf-8")
            result = self.run_main(bad)
        self.assertEqual(result["decision"]["auth_type"], "humain")
        self.assertEqual(result["decision"]["route"], "review")

    def test_contrat_incomplet(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text("{}", encoding="utf-8")
            result = self.run_main(bad)
        self.assertEqual(result["decision"]["auth_type"], "humain")
        self.assertIn("contrat invalide", result["erreur"])


class EvidenceTests(unittest.TestCase):
    """Garde de preuve : Laya reconnaît un thème, le terme de la question doit figurer dans l'extrait."""

    PROXY = "Use an authentication proxy for single sign-on. Firefly III keeps a keypair for OAuth tokens."

    def contract(self):
        return laya.load_contract(laya.CONTRACT)

    def test_contrat_porte_les_preuves_federees(self):
        questions = self.contract()["questions"]
        self.assertEqual(questions["oidc_disponible"]["preuve"], "oidc|openid")
        self.assertNotIn("preuve", questions["auth_locale_disponible"])

    def test_terme_absent_oui_de_laya_non_retenu(self):
        evidence = {name: laya.evidence_found(self.PROXY, q) for name, q in self.contract()["questions"].items()}
        self.assertFalse(evidence["oidc_disponible"])
        result = laya.decide(all_answers(oidc_disponible=0.99), evidence)
        self.assertNotEqual(result["auth_type"], "oidc")

    def test_terme_present_oui_de_laya_retenu(self):
        doc = "security.oidc : OpenID Connect configuration"
        evidence = {name: laya.evidence_found(doc, q) for name, q in self.contract()["questions"].items()}
        self.assertEqual(laya.decide(all_answers(oidc_disponible=0.99), evidence)["auth_type"], "oidc")

    def test_abstention_sans_preuve_ne_bloque_pas(self):
        data = all_answers()
        data["oidc_disponible"] = {"type": "noul", "noul": 0.6, "abstention": "abstained", "low_confidence": True}
        result = laya.decide(data, {"oidc_disponible": False, "saml_disponible": False, "ldap_disponible": False})
        self.assertEqual(result["motif"], "defaut_forwardauth")

    def test_champ_preuve_non_envoye_au_serveur(self):
        captured = {}

        def fake_urlopen(request, timeout):
            captured["body"] = json.loads(request.data.decode("utf-8"))
            return io.BytesIO(json.dumps({"answers": all_answers()}).encode("utf-8"))

        with mock.patch.object(laya.urllib.request, "urlopen", fake_urlopen):
            laya.call_laya("doc", self.contract(), "http://127.0.0.1:8000")
        self.assertTrue(all("preuve" not in q for q in captured["body"]["questions"].values()))
        self.assertEqual(captured["body"]["questions"]["oidc_disponible"]["type"], "noul")

    def test_artefact_consigne_la_preuve(self):
        payload = {"answers": all_answers(oidc_disponible=0.99), "routing": {}, "usage": {}}
        with mock.patch.object(laya, "call_laya", return_value=payload):
            result = laya.build_result(self.PROXY, self.contract(), "http://127.0.0.1:8000")
        self.assertFalse(result["preuve"]["reponses"]["oidc_disponible"]["preuve_trouvee"])
        self.assertNotEqual(result["decision"]["auth_type"], "oidc")


class PiegesLayaTests(unittest.TestCase):
    """Pièges documentés de Laya : troncature, seuil sur `answer_confidence`."""

    def _call(self, payload):
        def fake_urlopen(request, timeout):
            return io.BytesIO(json.dumps(payload).encode("utf-8"))

        with mock.patch.object(laya.urllib.request, "urlopen", fake_urlopen):
            return laya.call_laya("doc", laya.load_contract(laya.CONTRACT), "http://127.0.0.1:8000")

    def test_extrait_tronque_echec_ferme(self):
        for usage in ({"truncated": True}, {"state_tokens_dropped": 12}, {"truncated_questions": ["oidc_disponible"]}):
            with self.assertRaises(laya.LayaError):
                self._call({"answers": all_answers(), "usage": usage})

    def test_usage_sain_accepte(self):
        payload = self._call({"answers": all_answers(), "usage": {"truncated": False, "state_tokens_dropped": 0}})
        self.assertIn("answers", payload)

    def test_seuil_sur_answer_confidence(self):
        data = all_answers(oidc_disponible=0.96)
        data["oidc_disponible"]["answer_confidence"] = 0.7
        result = laya.decide(data, None, 0.8)
        self.assertEqual(result["motif"], "abstention_laya:oidc_disponible")

    def test_answer_confidence_suffisante_ne_bloque_pas(self):
        data = all_answers(oidc_disponible=0.96)
        data["oidc_disponible"]["answer_confidence"] = 0.96
        self.assertEqual(laya.decide(data, None, 0.8)["auth_type"], "oidc")

    def test_non_confiant_est_un_non(self):
        data = all_answers(oidc_disponible=0.0026)
        data["oidc_disponible"]["answer_confidence"] = 0.9974
        self.assertNotEqual(laya.decide(data, None, 0.8)["auth_type"], "oidc")

    def test_answer_confidence_consignee_dans_l_artefact(self):
        data = all_answers(oidc_disponible=0.96)
        data["oidc_disponible"]["answer_confidence"] = 0.96
        with mock.patch.object(laya, "call_laya", return_value={"answers": data, "routing": {}, "usage": {}}):
            result = laya.build_result("OpenID Connect", laya.load_contract(laya.CONTRACT), "http://127.0.0.1:8000")
        self.assertEqual(result["preuve"]["reponses"]["oidc_disponible"]["answer_confidence"], 0.96)


class InformationMinimaleTests(unittest.TestCase):
    """Aucun terme d'authentification dans l'extrait : renvoi à l'humain, jamais la règle par défaut."""

    def contract(self):
        return laya.load_contract(laya.CONTRACT)

    def test_contrat_porte_le_motif(self):
        self.assertIn("oidc", self.contract()["information_minimale"])

    def test_extrait_sans_information_forwardauth_sans_appel(self):
        with mock.patch.object(laya, "call_laya", side_effect=AssertionError("Laya ne doit pas être appelé")):
            for doc in ("", "Ce guide décrit un lecteur de musique portable : batterie, écran, boîtier."):
                result = laya.build_result(doc, self.contract(), "http://127.0.0.1:8000")
                self.assertEqual(result["decision"], {"auth_type": "forwardauth", "route": "auto",
                                                      "motif": "defaut_forwardauth_sans_information"})
                self.assertFalse(result["preuve"]["information_minimale"])

    def test_extrait_avec_information_suit_la_chaine(self):
        payload = {"answers": all_answers(), "routing": {}, "usage": {}}
        with mock.patch.object(laya, "call_laya", return_value=payload):
            result = laya.build_result("Use an authentication proxy and a password.", self.contract(), "http://127.0.0.1:8000")
        self.assertEqual(result["decision"]["motif"], "defaut_forwardauth")
        self.assertTrue(result["preuve"]["information_minimale"])

    def test_contrat_sans_champ_conserve_le_comportement(self):
        contract = self.contract()
        contract.pop("information_minimale")
        payload = {"answers": all_answers(), "routing": {}, "usage": {}}
        with mock.patch.object(laya, "call_laya", return_value=payload):
            result = laya.build_result("rien", contract, "http://127.0.0.1:8000")
        self.assertEqual(result["decision"]["motif"], "defaut_forwardauth")


class OauthEtEditionTests(unittest.TestCase):
    """v6 : OAuth 2.0 de connexion (preuve étroite) et exclusion d'OIDC en édition payante."""

    def contract(self):
        return laya.load_contract(laya.CONTRACT)

    def preuve(self, doc):
        return laya.evidence_found(doc, self.contract()["questions"]["oauth_disponible"])

    def test_version_du_contrat(self):
        self.assertEqual(self.contract()["version"], 6)

    def test_preuve_oauth_de_connexion(self):
        for doc in ("Log in with OAuth 2.0 provider settings", "You can sign in using OAuth2",
                    "OAuth SSO is supported", "Authentification OAuth 2.0 activée", "OAuth 2.0 login"):
            self.assertTrue(self.preuve(doc), doc)

    def test_preuve_oauth_refuse_les_jetons_d_api(self):
        # Cas mesurés (HOM-366) : jetons d'API d'un service, fournisseur d'identité lui-même.
        for doc in ("Use an authentication proxy for single sign-on. The app keeps a keypair for OAuth tokens.",
                    "Create an OAuth client to call the API with personal tokens",
                    "oauth"):
            self.assertFalse(self.preuve(doc), doc)

    def test_edition_payante_pres_d_oidc(self):
        contract = self.contract()
        self.assertTrue(laya.edition_payante("SSO (OIDC): Not included in the free edition, Enterprise only.", contract)["oidc"])
        self.assertTrue(laya.edition_payante("OpenID Connect requires a license key.", contract)["oidc"])

    def test_edition_payante_par_mode(self):
        doc = "SSO: OAuth2, OIDC, LDAP are Enterprise features." + " Texte neutre." * 40 + " SAML is available to everyone."
        modes = laya.edition_payante(doc, self.contract())
        self.assertEqual(modes, {"oidc": True, "saml": False, "ldap": True})

    def test_edition_payante_loin_d_oidc_ignoree(self):
        contract = self.contract()
        doc = "OIDC is supported for every user." + " Texte neutre." * 40 + " Support Enterprise disponible."
        self.assertFalse(laya.edition_payante(doc, contract)["oidc"])

    def test_edition_sans_terme_ignoree(self):
        self.assertEqual(laya.edition_payante("Enterprise plan with a password login.", self.contract()),
                         {"oidc": False, "saml": False, "ldap": False})

    def test_contrat_sans_champ_jamais_exclu(self):
        contract = self.contract()
        contract.pop("exclusion_payante")
        self.assertEqual(laya.edition_payante("OIDC: Enterprise only", contract), {})

    def test_ldap_payant_exclu_la_chaine_continue(self):
        result = laya.decide(all_answers(ldap_disponible=0.97, auth_locale_disponible=0.9), payant={"ldap": True})
        self.assertEqual(result, {"auth_type": "local", "route": "auto", "motif": "auth_locale_disponible",
                                  "exclusions": ["ldap_edition_payante"]})

    def test_saml_payant_exclu_puis_ldap_gratuit_va_a_l_humain(self):
        result = laya.decide(all_answers(saml_disponible=0.97, ldap_disponible=0.97), payant={"saml": True})
        self.assertEqual(result["motif"], "ldap_non_implemente")
        self.assertEqual(result["exclusions"], ["saml_edition_payante"])

    def test_tarifs_oidc_et_ldap_payants_donnent_la_regle_locale(self):
        data = all_answers(oidc_disponible=0.99, oauth_disponible=0.99, ldap_disponible=0.99,
                           auth_locale_disponible=0.99, auth_locale_desactivable=0.99)
        doc = "SSO: OAuth2, OIDC, LDAP are Enterprise only. Local login with a password is available."
        payload = {"answers": data, "routing": {}, "usage": {}}
        with mock.patch.object(laya, "call_laya", return_value=payload):
            result = laya.build_result(doc, self.contract(), "http://127.0.0.1:8000")
        self.assertEqual(result["decision"]["auth_type"], "forwardauth")
        self.assertEqual(result["decision"]["exclusions"], ["oidc_edition_payante", "ldap_edition_payante"])

    def test_artefact_consigne_l_exclusion(self):
        data = all_answers(oidc_disponible=0.97, auth_locale_disponible=0.9)
        payload = {"answers": data, "routing": {}, "usage": {}}
        doc = "OIDC single sign-on is an Enterprise feature. Local password login is available."
        with mock.patch.object(laya, "call_laya", return_value=payload):
            result = laya.build_result(doc, self.contract(), "http://127.0.0.1:8000")
        self.assertEqual(result["decision"]["auth_type"], "local")
        self.assertEqual(result["decision"]["exclusions"], ["oidc_edition_payante"])
        self.assertTrue(result["preuve"]["edition_payante"]["oidc"])


class PageOptionTests(unittest.TestCase):
    """`--page` : le script construit lui-même l'extrait ciblé ; `--doc` reste accepté."""

    def run_main(self, text, *extra):
        import tempfile  # noqa: PLC0415

        with tempfile.TemporaryDirectory() as tmp:
            page, out = Path(tmp) / "page.txt", Path(tmp) / "out.json"
            page.write_text(text, encoding="utf-8")
            with mock.patch.object(laya, "call_laya", return_value={"answers": all_answers(oidc_disponible=0.97), "routing": {}, "usage": {}}) as call:
                code = laya.main(["--page", str(page), "--out", str(out), *extra])
            return code, json.loads(out.read_text(encoding="utf-8")), call

    def test_extrait_construit_depuis_la_page(self):
        padding = "Texte sans rapport. " * 400
        code, result, call = self.run_main(padding + "OpenID Connect est supporté ici. " + padding)
        self.assertEqual(code, 0)
        sent = call.call_args.args[0]
        self.assertIn("OpenID Connect", sent)
        self.assertLess(len(sent), 10_000)
        self.assertEqual(result["source"]["caracteres"], len(sent))

    def test_page_sans_terme_extrait_vide(self):
        code, result, _ = self.run_main("Un lecteur de musique portable.")
        self.assertEqual(code, 0)
        self.assertEqual(result["decision"]["motif"], "defaut_forwardauth_sans_information")

    def test_doc_et_page_exclusifs(self):
        with self.assertRaises(SystemExit):
            laya.main(["--doc", "a.txt", "--page", "b.txt"])


if __name__ == "__main__":
    unittest.main()
