#!/usr/bin/env python3
"""Tests du contrat D5 (authentification), règle `etapes` du moteur de la skill `laya`.

Réponses de Laya simulées, aucun réseau. Les décisions attendues sont celles de l'ancien script de D5.
"""

from __future__ import annotations

import io
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "plugins" / "general-purpose-assistant" / "skills" / "laya" / "scripts"))

import laya_call  # noqa: E402
import laya_measure as measure  # noqa: E402
import laya_rules as rules  # noqa: E402

URL = "http://127.0.0.1:8000"
DIRECTORY = HERE / "auth-preselection"
CONTRACT = measure.load_contract(DIRECTORY / "auth-preselection.questions.json")
RULE = rules.check_rule(CONTRACT)
ORDER = ("oidc_disponible", "oauth_disponible", "saml_disponible", "ldap_disponible",
         "auth_locale_disponible", "auth_locale_desactivable")


def answers(**overrides: float) -> dict:
    base = {name: 0.05 for name in CONTRACT["questions"]}
    base.update(overrides)
    return {n: {"type": "noul", "noul": v, "abstention": "passed", "low_confidence": False} for n, v in base.items()}


def decide(data: dict, evidence=None, min_confidence=None, paid=None) -> dict:
    return rules.decide(RULE, data, evidence, min_confidence, paid)


def run(doc: str, data: dict) -> dict:
    """Mesure complète sur un serveur simulé."""
    payload = {"answers": data, "routing": {}, "usage": {}}
    with mock.patch.object(laya_call.urllib.request, "urlopen", lambda request, timeout: io.BytesIO(json.dumps(payload).encode())), \
         mock.patch.dict("os.environ", {}, clear=True):
        return measure.build_result(doc, CONTRACT, URL)


class ContractTests(unittest.TestCase):
    def test_ordre_des_questions_et_version(self):
        self.assertEqual(tuple(CONTRACT["questions"]), ORDER)
        self.assertEqual(CONTRACT["version"], 6)
        self.assertEqual((CONTRACT["model"], CONTRACT["regle"]["type"]), ("multilingual", "etapes"))

    def test_schema_decrit_l_artefact(self):
        schema = json.loads((DIRECTORY / "laya.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(schema["properties"]["artefact"], {"const": RULE["artefact"]})
        decision = schema["properties"]["decision"]
        self.assertEqual(decision["required"], [RULE["cle"], "route", "motif"])
        self.assertEqual(set(decision["properties"][RULE["cle"]]["enum"]),
                         {step["valeur"] for step in RULE["etapes"]} | {RULE["defaut"]["valeur"], "humain"})

    def test_journal_aligne_sur_le_contrat(self):
        sys.path.insert(0, str(HERE))
        import laya_journal  # noqa: PLC0415

        spec = laya_journal.DECISIONS["auth"]
        self.assertEqual((spec["key"], spec["artefact"]), (RULE["cle"], RULE["artefact"]))
        self.assertEqual(set(spec["values"]), {step["valeur"] for step in RULE["etapes"]} | {RULE["defaut"]["valeur"]})

    def test_contrat_derive_echec_ferme(self):
        for mutate in (lambda c: c["questions"].pop("ldap_disponible"),
                       lambda c: c.update(questions=dict(reversed(list(c["questions"].items()))))):
            contract = json.loads(json.dumps(CONTRACT))
            mutate(contract)
            with self.assertRaises(rules.LayaError):
                rules.check_rule(contract)
            self.assertEqual(measure.build_result("login", contract, URL)["decision"]["motif"], "echec_canal_laya")


class DecideTests(unittest.TestCase):
    def test_oidc_prioritaire_sur_tous_les_autres(self):
        result = decide(answers(oidc_disponible=0.96, saml_disponible=0.99, ldap_disponible=0.99,
                                auth_locale_disponible=0.99, auth_locale_desactivable=0.99))
        self.assertEqual(result, {"auth_type": "oidc", "route": "auto", "motif": "oidc_disponible"})

    def test_oauth_si_oidc_non_donne_oidc(self):
        result = decide(answers(oauth_disponible=0.96, saml_disponible=0.99))
        self.assertEqual(result, {"auth_type": "oidc", "route": "auto", "motif": "oauth_disponible"})

    def test_saml_et_ldap_renvoyes_a_l_humain(self):
        self.assertEqual(decide(answers(saml_disponible=0.99, ldap_disponible=0.9, auth_locale_disponible=0.9)),
                         {"auth_type": "humain", "route": "review", "motif": "saml_non_implemente"})
        self.assertEqual(decide(answers(ldap_disponible=0.9, auth_locale_disponible=0.9)),
                         {"auth_type": "humain", "route": "review", "motif": "ldap_non_implemente"})

    def test_oidc_payant_exclu_la_chaine_continue(self):
        result = decide(answers(oidc_disponible=0.97, auth_locale_disponible=0.9), paid={"oidc": True})
        self.assertEqual(result, {"auth_type": "local", "route": "auto", "motif": "auth_locale_disponible",
                                  "exclusions": ["oidc_edition_payante"]})

    def test_oidc_payant_exclu_oauth_aussi(self):
        result = decide(answers(oauth_disponible=0.97), paid={"oidc": True})
        self.assertEqual((result["motif"], result["exclusions"]), ("defaut_forwardauth", ["oidc_edition_payante"]))

    def test_oidc_payant_puis_saml_va_a_l_humain(self):
        result = decide(answers(oidc_disponible=0.97, saml_disponible=0.97), paid={"oidc": True})
        self.assertEqual((result["motif"], result["exclusions"]), ("saml_non_implemente", ["oidc_edition_payante"]))

    def test_payant_sans_oui_n_exclut_rien(self):
        result = decide(answers(auth_locale_disponible=0.9), paid={"oidc": True, "saml": True, "ldap": True})
        self.assertNotIn("exclusions", result)

    def test_ldap_payant_exclu_la_chaine_continue(self):
        result = decide(answers(ldap_disponible=0.97, auth_locale_disponible=0.9), paid={"ldap": True})
        self.assertEqual(result, {"auth_type": "local", "route": "auto", "motif": "auth_locale_disponible",
                                  "exclusions": ["ldap_edition_payante"]})

    def test_saml_payant_exclu_puis_ldap_gratuit_va_a_l_humain(self):
        result = decide(answers(saml_disponible=0.97, ldap_disponible=0.97), paid={"saml": True})
        self.assertEqual((result["motif"], result["exclusions"]), ("ldap_non_implemente", ["saml_edition_payante"]))

    def test_local_si_aucun_mode_federe(self):
        self.assertEqual(decide(answers(auth_locale_disponible=0.9)),
                         {"auth_type": "local", "route": "auto", "motif": "auth_locale_disponible"})

    def test_forwardauth_si_local_et_desactivable(self):
        self.assertEqual(decide(answers(auth_locale_disponible=0.9, auth_locale_desactivable=0.8)),
                         {"auth_type": "forwardauth", "route": "auto", "motif": "auth_locale_desactivable"})

    def test_forwardauth_par_defaut(self):
        default = {"auth_type": "forwardauth", "route": "auto", "motif": "defaut_forwardauth"}
        self.assertEqual(decide(answers()), default)
        self.assertEqual(decide(answers(auth_locale_desactivable=0.9)), default)
        self.assertEqual(decide(answers(oidc_disponible=0.1, saml_disponible=0.1, ldap_disponible=0.1,
                                        auth_locale_disponible=0.1, auth_locale_desactivable=0.9)), default)

    def test_abstention_bloque_jusqu_au_premier_oui(self):
        data = answers(oidc_disponible=0.96)
        data["oidc_disponible"].update(abstention="abstained", low_confidence=True)
        self.assertEqual(decide(data)["motif"], "abstention_laya:oidc_disponible")
        data = answers()
        data["oauth_disponible"]["abstention"] = "abstained"
        self.assertEqual(decide(data)["motif"], "abstention_laya:oauth_disponible")
        data = answers(saml_disponible=0.99)
        data["saml_disponible"]["abstention"] = "abstained"
        self.assertEqual(decide(data)["motif"], "abstention_laya:saml_disponible")
        data = answers(auth_locale_disponible=0.9)
        data["auth_locale_desactivable"]["abstention"] = "unevaluated"
        self.assertEqual(decide(data)["motif"], "abstention_laya:auth_locale_desactivable")

    def test_abstention_en_aval_dun_oui_ne_bloque_pas(self):
        data = answers(oidc_disponible=0.96)
        data["saml_disponible"]["abstention"] = "abstained"
        data["ldap_disponible"]["abstention"] = "abstained"
        self.assertEqual(decide(data)["auth_type"], "oidc")

    def test_reponses_incompletes_et_probabilite_invalide_echec_ferme(self):
        data = answers()
        del data["ldap_disponible"]
        with self.assertRaises(rules.LayaError):
            decide(data)
        with self.assertRaises(rules.LayaError):
            decide(answers(oidc_disponible=1.2))

    def test_seuil_sur_answer_confidence(self):
        data = answers(oidc_disponible=0.96)
        data["oidc_disponible"]["answer_confidence"] = 0.7
        self.assertEqual(decide(data, None, 0.8)["motif"], "abstention_laya:oidc_disponible")
        data["oidc_disponible"]["answer_confidence"] = 0.96
        self.assertEqual(decide(data, None, 0.8)["auth_type"], "oidc")


class EvidenceTests(unittest.TestCase):
    PROXY = "Use an authentication proxy for single sign-on. Firefly III keeps a keypair for OAuth tokens."

    def evidence(self, doc: str) -> dict:
        return {name: rules.evidence_found(doc, q) for name, q in CONTRACT["questions"].items()}

    def test_contrat_porte_les_preuves_federees(self):
        questions = CONTRACT["questions"]
        self.assertEqual(questions["oidc_disponible"]["preuve"], "oidc|openid")
        self.assertNotIn("preuve", questions["auth_locale_disponible"])

    def test_terme_absent_oui_de_laya_non_retenu(self):
        evidence = self.evidence(self.PROXY)
        self.assertFalse(evidence["oidc_disponible"])
        self.assertNotEqual(decide(answers(oidc_disponible=0.99), evidence)["auth_type"], "oidc")

    def test_terme_present_oui_de_laya_retenu(self):
        evidence = self.evidence("security.oidc : OpenID Connect configuration")
        self.assertEqual(decide(answers(oidc_disponible=0.99), evidence)["auth_type"], "oidc")

    def test_abstention_sans_preuve_ne_bloque_pas(self):
        data = answers()
        data["oidc_disponible"] = {"type": "noul", "noul": 0.6, "abstention": "abstained", "low_confidence": True}
        result = decide(data, {"oidc_disponible": False, "saml_disponible": False, "ldap_disponible": False})
        self.assertEqual(result["motif"], "defaut_forwardauth")

    def test_artefact_consigne_la_preuve_et_la_confiance(self):
        data = answers(oidc_disponible=0.99)
        data["oidc_disponible"]["answer_confidence"] = 0.96
        result = run(self.PROXY, data)
        proof = result["preuve"]["reponses"]["oidc_disponible"]
        self.assertEqual((proof["preuve_trouvee"], proof["answer_confidence"]), (False, 0.96))
        self.assertNotEqual(result["decision"]["auth_type"], "oidc")
        self.assertEqual(result["artefact"], "auth_type_preselectionne_laya")

    def test_preuve_oauth_de_connexion(self):
        for doc in ("Log in with OAuth 2.0 provider settings", "You can sign in using OAuth2",
                    "OAuth SSO is supported", "Authentification OAuth 2.0 activée", "OAuth 2.0 login"):
            self.assertTrue(self.evidence(doc)["oauth_disponible"], doc)

    def test_preuve_oauth_refuse_les_jetons_d_api(self):
        for doc in ("Use an authentication proxy for single sign-on. The app keeps a keypair for OAuth tokens.",
                    "Create an OAuth client to call the API with personal tokens", "oauth"):
            self.assertFalse(self.evidence(doc)["oauth_disponible"], doc)


class InformationMinimaleTests(unittest.TestCase):
    def test_extrait_sans_information_forwardauth_sans_appel(self):
        with mock.patch.object(laya_call.urllib.request, "urlopen", side_effect=AssertionError("Laya ne doit pas être appelé")):
            for doc in ("", "Ce guide décrit un lecteur de musique portable : batterie, écran, boîtier."):
                result = measure.build_result(doc, CONTRACT, URL)
                self.assertEqual(result["decision"], {"auth_type": "forwardauth", "route": "auto",
                                                      "motif": "defaut_forwardauth_sans_information"})
                self.assertFalse(result["preuve"]["information_minimale"])

    def test_extrait_avec_information_suit_la_regle(self):
        result = run("Use an authentication proxy and a password.", answers())
        self.assertEqual(result["decision"]["motif"], "defaut_forwardauth")
        self.assertTrue(result["preuve"]["information_minimale"])


class EditionPayanteTests(unittest.TestCase):
    def modes(self, doc: str) -> dict:
        return rules.paid_signals(doc, CONTRACT)

    def test_edition_payante_pres_d_oidc(self):
        self.assertTrue(self.modes("SSO (OIDC): Not included in the free edition, Enterprise only.")["oidc"])
        self.assertTrue(self.modes("OpenID Connect requires a license key.")["oidc"])

    def test_edition_payante_par_mode(self):
        doc = "SSO: OAuth2, OIDC, LDAP are Enterprise features." + " Texte neutre." * 40 + " SAML is available to everyone."
        self.assertEqual(self.modes(doc), {"oidc": True, "saml": False, "ldap": True})

    def test_signal_loin_du_terme_ignore(self):
        doc = "OIDC is supported for every user." + " Texte neutre." * 40 + " Support Enterprise disponible."
        self.assertFalse(self.modes(doc)["oidc"])
        self.assertEqual(self.modes("Enterprise plan with a password login."), {"oidc": False, "saml": False, "ldap": False})

    def test_tarifs_oidc_et_ldap_payants_donnent_la_regle_locale(self):
        data = answers(oidc_disponible=0.99, oauth_disponible=0.99, ldap_disponible=0.99,
                       auth_locale_disponible=0.99, auth_locale_desactivable=0.99)
        result = run("SSO: OAuth2, OIDC, LDAP are Enterprise only. Local login with a password is available.", data)
        self.assertEqual(result["decision"]["auth_type"], "forwardauth")
        self.assertEqual(result["decision"]["exclusions"], ["oidc_edition_payante", "ldap_edition_payante"])

    def test_artefact_consigne_l_exclusion(self):
        result = run("OIDC single sign-on is an Enterprise feature. Local password login is available.",
                     answers(oidc_disponible=0.97, auth_locale_disponible=0.9))
        self.assertEqual(result["decision"]["auth_type"], "local")
        self.assertEqual(result["decision"]["exclusions"], ["oidc_edition_payante"])
        self.assertTrue(result["preuve"]["edition_payante"]["oidc"])


class ArtefactTests(unittest.TestCase):
    def test_requete_et_empreinte(self):
        seen: dict = {}

        def fake_urlopen(request, timeout):
            seen.update(json.loads(request.data.decode("utf-8")))
            return io.BytesIO(json.dumps({"answers": answers()}).encode())

        with mock.patch.object(laya_call.urllib.request, "urlopen", fake_urlopen), mock.patch.dict("os.environ", {}, clear=True):
            result = measure.build_result("login with a password", CONTRACT, URL)
        self.assertEqual((seen["model"], list(seen["questions"])), ("multilingual", list(ORDER)))
        self.assertTrue(all("preuve" not in q for q in seen["questions"].values()))
        self.assertNotIn("regle", seen)
        self.assertEqual(result["contrat"]["empreinte"], "b799ee4902b799b9")  # empreinte inchangée : journal continu

    def test_serveur_indisponible_echec_ferme(self):
        with mock.patch.object(laya_call.urllib.request, "urlopen", side_effect=OSError("refused")):
            result = measure.build_result("login", CONTRACT, URL)
        self.assertEqual(result["decision"], {"auth_type": "humain", "route": "review", "motif": "echec_canal_laya"})
        self.assertIn("erreur", result)


if __name__ == "__main__":
    unittest.main()
