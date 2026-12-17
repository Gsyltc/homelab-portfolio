#!/usr/bin/env python3
"""Tests de laya_measure : réponses de serveur simulées, aucun réseau, aucune clé. Contrats génériques."""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import laya_call  # noqa: E402
import laya_measure as measure  # noqa: E402

URL = "http://127.0.0.1:8000"
NAMES = ("a", "b", "c")
RULE = {"type": "premier_oui", "artefact": "exemple_laya", "cle": "valeur", "motif_aucun": "rien",
        "valeurs": {"a": "VA", "b": "VB", "c": "VC"}}
CONTRACT = {
    "id": "exemple", "version": 3, "min_confidence": 0.8, "max_len": 8192, "model": "multilingual",
    "questions": {
        "a": {"type": "noul", "instructions": "Texte A ?", "preuve": "alpha"},
        "b": {"type": "noul", "instructions": "Texte B ?", "preuve": "beta"},
        "c": {"type": "noul", "instructions": "Texte C ?"},
    },
    "regle": RULE,
}


def contract(**changes) -> dict:
    return json.loads(json.dumps({**CONTRACT, **changes}))


def answers(**values: float) -> dict:
    base = {name: 0.05 for name in NAMES}
    base.update(values)
    return {n: {"type": "noul", "noul": v, "abstention": "passed", "low_confidence": False, "answer_confidence": 0.95}
            for n, v in base.items()}


class FakeServer:
    """Remplace ``urlopen`` : capture la requête, rend la charge donnée."""

    def __init__(self, payload=None, error: Exception | None = None):
        self.payload = {"answers": answers(), "routing": {"model": "m"}, "usage": {}} if payload is None else payload
        self.error = error
        self.seen: dict = {}

    def __call__(self, request, timeout):
        if self.error:
            raise self.error
        self.seen = {"url": request.full_url, "method": request.get_method(), "headers": dict(request.header_items()),
                     "body": json.loads(request.data.decode("utf-8"))}
        return io.BytesIO(json.dumps(self.payload).encode("utf-8"))

    def run(self, doc: str, contract_: dict | None, **kwargs) -> dict:
        with mock.patch.object(laya_call.urllib.request, "urlopen", self), mock.patch.dict(os.environ, {}, clear=True):
            return measure.build_result(doc, contract_, URL, **kwargs)


class RequestTests(unittest.TestCase):
    def test_requete_post_loopback_sans_cle(self):
        server = FakeServer()
        server.run("doc", contract())
        seen = server.seen
        self.assertEqual((seen["url"], seen["method"]), (f"{URL}/v1/systemone", "POST"))
        self.assertFalse(any(key.lower() == "authorization" for key in seen["headers"]))
        body = seen["body"]
        self.assertEqual(body["state"], {"documentation": "doc"})
        self.assertEqual((body["min_confidence"], body["max_len"], body["model"]), (0.8, 8192, "multilingual"))
        self.assertEqual(list(body["questions"]), list(NAMES))

    def test_champ_preuve_et_regle_non_envoyes(self):
        server = FakeServer()
        server.run("doc", contract())
        self.assertTrue(all("preuve" not in question for question in server.seen["body"]["questions"].values()))
        self.assertNotIn("regle", server.seen["body"])
        self.assertEqual(server.seen["body"]["questions"]["a"], {"type": "noul", "instructions": "Texte A ?"})

    def test_sans_champ_model_aucun_modele_impose(self):
        server = FakeServer()
        no_model = contract()
        del no_model["model"]
        server.run("doc", no_model)
        self.assertNotIn("model", server.seen["body"])

    def test_document_tronque_a_la_limite_du_serveur(self):
        server = FakeServer()
        result = server.run("x" * (laya_call.MAX_STATE_CHARS + 5), contract())
        self.assertEqual(len(server.seen["body"]["state"]["documentation"]), laya_call.MAX_STATE_CHARS)
        self.assertTrue(result["source"]["tronquee"])

    def test_cle_lue_dans_le_fichier_jamais_dans_l_artefact(self):
        with tempfile.TemporaryDirectory() as tmp:
            key = Path(tmp) / "key"
            key.write_text("secret-value\n", encoding="utf-8")
            server = FakeServer()
            with mock.patch.object(laya_call.urllib.request, "urlopen", server), \
                 mock.patch.dict(os.environ, {"LAYA_API_KEY_FILE": str(key)}, clear=True):
                result = measure.build_result("doc", contract(), URL)
        self.assertEqual(server.seen["headers"]["Authorization"], "Bearer secret-value")
        self.assertNotIn("secret-value", json.dumps(result))


class ArtefactTests(unittest.TestCase):
    def test_artefact_normalise(self):
        server = FakeServer({"answers": answers(b=0.97), "routing": {"model": "multilingual"}, "usage": {"tokens": 12}})
        result = server.run("Texte avec beta.", contract())
        self.assertEqual(result["artefact"], "exemple_laya")
        self.assertEqual(result["decision"], {"valeur": "VB", "route": "auto", "motif": "b"})
        self.assertEqual(result["contrat"]["id"], "exemple")
        self.assertEqual(result["contrat"]["version"], 3)
        self.assertEqual(result["base_url"], URL)
        self.assertEqual(result["source"]["caracteres"], len("Texte avec beta."))
        self.assertEqual(len(result["source"]["sha256"]), 64)
        proof = result["preuve"]
        self.assertEqual((proof["min_confidence"], proof["max_len"], proof["routing_model"]), (0.8, 8192, "multilingual"))
        self.assertEqual(proof["usage"], {"tokens": 12})
        self.assertEqual(proof["reponses"]["b"], {"noul": 0.97, "abstention": "passed", "low_confidence": False,
                                                  "answer_confidence": 0.95, "preuve_trouvee": True})
        self.assertEqual(proof["reponses"]["a"]["preuve_trouvee"], False)
        self.assertTrue(proof["reponses"]["c"]["preuve_trouvee"])  # sans champ `preuve` : pas de garde
        self.assertNotIn("erreur", result)
        self.assertNotIn("information_minimale", proof)  # champs facultatifs du contrat : absents sans eux
        self.assertNotIn("edition_payante", proof)

    def test_empreinte_suit_les_questions_pas_la_regle_ni_le_modele(self):
        base = measure.fingerprint(contract())
        other_rule = contract(regle={**RULE, "type": "plus_fort_score", "marge": 0.1})
        other_model = contract(model="autre")
        self.assertEqual(measure.fingerprint(other_rule), base)
        self.assertEqual(measure.fingerprint(other_model), base)
        changed = contract()
        changed["questions"]["a"]["instructions"] = "Texte A modifié ?"
        self.assertNotEqual(measure.fingerprint(changed), base)
        self.assertNotEqual(measure.fingerprint(contract(min_confidence=0.9)), base)
        self.assertEqual(FakeServer().run("doc", contract())["contrat"]["empreinte"], base)

    def test_garde_de_preuve_un_oui_sans_terme_n_est_pas_retenu(self):
        server = FakeServer({"answers": answers(a=0.99, c=0.1), "routing": {}, "usage": {}})
        result = server.run("Texte sans le terme.", contract())
        self.assertFalse(result["preuve"]["reponses"]["a"]["preuve_trouvee"])
        self.assertEqual(result["decision"], {"valeur": "humain", "route": "review", "motif": "rien"})

    def test_garde_de_preuve_un_oui_avec_terme_est_retenu(self):
        result = FakeServer({"answers": answers(a=0.99), "routing": {}, "usage": {}}).run("ALPHA est supporté.", contract())
        self.assertEqual(result["decision"]["valeur"], "VA")

    def test_regle_plus_fort_score_et_secondaires(self):
        rule = {**RULE, "type": "plus_fort_score", "marge": 0.05, "secondaires": "autres"}
        server = FakeServer({"answers": answers(a=0.97, c=0.99), "routing": {}, "usage": {}})
        result = server.run("alpha", contract(regle=rule))
        self.assertEqual(result["decision"], {"valeur": "VA", "route": "auto", "motif": "a", "autres": ["VC"]})


class TousLesOuiTests(unittest.TestCase):
    RULE = {"type": "tous_les_oui", "artefact": "etiquettes_laya", "cle": "etiquettes", "motif_aucun": "rien",
            "valeurs": {"a": "VA", "b": "VB", "c": "VC"}}

    def run_all(self, payload_answers: dict, doc: str = "alpha beta") -> dict:
        return FakeServer({"answers": payload_answers, "routing": {}, "usage": {}}).run(doc, contract(regle=self.RULE))

    def test_artefact_liste_des_oui_et_doutes(self):
        result = self.run_all(answers(a=0.97, c=0.99))
        self.assertEqual(result["artefact"], "etiquettes_laya")
        self.assertEqual(result["decision"], {"etiquettes": ["VA", "VC"], "doutes": [], "route": "auto", "motif": "a,c"})
        self.assertEqual(set(result["preuve"]["reponses"]), set(NAMES))
        self.assertNotIn("erreur", result)

    def test_doute_renvoie_a_l_humain_avec_les_oui(self):
        data = answers(a=0.97, c=0.99)
        data["c"]["abstention"] = "abstained"
        result = self.run_all(data)
        self.assertEqual(result["decision"], {"etiquettes": ["VA"], "doutes": ["c"], "route": "review", "motif": "abstention_laya:c"})

    def test_garde_de_preuve_applicable(self):
        result = self.run_all(answers(a=0.99, b=0.99), doc="beta seulement")
        self.assertEqual(result["decision"]["etiquettes"], ["VB"])

    def test_echec_de_canal_cle_humain_et_route_review(self):
        result = FakeServer(error=urllib.error.URLError("x")).run("doc", contract(regle=self.RULE))
        self.assertEqual(result["decision"], {"etiquettes": "humain", "route": "review", "motif": "echec_canal_laya"})
        self.assertIn("erreur", result)

    def test_contrat_invalide_echec_ferme(self):
        bad = {**self.RULE, "marge": 0.1}
        result = FakeServer().run("doc", contract(regle=bad))
        self.assertEqual((result["decision"]["route"], result["decision"]["motif"]), ("review", "echec_canal_laya"))
        self.assertIn("erreur", result)


class FailClosedTests(unittest.TestCase):
    def assertRefused(self, result: dict, **expected) -> None:
        self.assertEqual(result["decision"]["route"], "review")
        self.assertEqual(result["decision"]["motif"], "echec_canal_laya")
        self.assertEqual(result["decision"]["valeur"], "humain")
        self.assertIn("erreur", result)
        self.assertNotIn("preuve", result)
        for key, value in expected.items():
            self.assertIn(value, result[key])

    def test_serveur_indisponible(self):
        result = FakeServer(error=urllib.error.URLError("refused")).run("doc", contract())
        self.assertRefused(result, erreur="indisponible")
        self.assertEqual(result["artefact"], "exemple_laya")

    def test_cle_secondaires_vide_en_echec(self):
        result = FakeServer(error=urllib.error.URLError("x")).run(
            "doc", contract(regle={**RULE, "type": "plus_fort_score", "secondaires": "autres"}))
        self.assertEqual(result["decision"]["autres"], [])

    def test_erreur_http(self):
        error = urllib.error.HTTPError(URL, 500, "boom", {}, None)  # type: ignore[arg-type]
        self.assertRefused(FakeServer(error=error).run("doc", contract()), erreur="HTTP 500")

    def test_reponse_incomplete_ou_invalide(self):
        partial = {"answers": {"a": answers()["a"]}}
        self.assertRefused(FakeServer(partial).run("doc", contract()), erreur="incomplète")
        self.assertRefused(FakeServer({"autre": 1}).run("doc", contract()), erreur="incomplète")
        wrong = answers()
        wrong["b"]["type"] = "choice"
        self.assertRefused(FakeServer({"answers": wrong}).run("doc", contract()), erreur="invalide pour b")
        missing = answers()
        del missing["c"]["noul"]
        self.assertRefused(FakeServer({"answers": missing}).run("doc", contract()), erreur="invalide pour c")

    def test_texte_tronque_par_le_serveur(self):
        for usage in ({"truncated": True}, {"state_tokens_dropped": 3}, {"truncated_questions": ["a"]}):
            with self.subTest(usage=usage):
                self.assertRefused(FakeServer({"answers": answers(), "usage": usage}).run("doc", contract()), erreur="tronqué")

    def test_probabilite_invalide(self):
        self.assertRefused(FakeServer({"answers": answers(a=1.2)}).run("alpha", contract()), erreur="probabilité invalide")

    def test_regle_derivee_des_questions(self):
        drift = contract()
        del drift["questions"]["c"]
        result = FakeServer().run("doc", drift)
        self.assertRefused(result, erreur="diffère des questions")
        self.assertEqual((result["artefact"], list(result["decision"])[0]), ("laya_mesure", "valeur"))
        reordered = contract()
        reordered["questions"] = dict(reversed(list(reordered["questions"].items())))
        self.assertRefused(FakeServer().run("doc", reordered), erreur="diffère des questions")

    def test_regle_absente(self):
        no_rule = contract()
        del no_rule["regle"]
        self.assertRefused(FakeServer().run("doc", no_rule), erreur="regle absente")

    def test_contrat_absent_avec_cause(self):
        result = FakeServer().run("doc", None, erreur="contrat illisible: FileNotFoundError")
        self.assertRefused(result, erreur="contrat illisible")
        self.assertEqual(result["contrat"], {"id": None, "version": None, "empreinte": None})


STEPS_CONTRACT = {
    "id": "etapes", "version": 1, "min_confidence": 0.8, "max_len": 8192, "model": "multilingual",
    "information_minimale": "mot|terme",
    "exclusion_payante": {"signal": "premium", "fenetre": 30, "termes": {"m": "alpha"}},
    "regle": {"type": "etapes", "artefact": "etapes_laya", "cle": "choix",
              "defaut": {"valeur": "Z", "motif": "defaut_z"},
              "sans_information": {"valeur": "Z", "motif": "defaut_z_sans_information"},
              "etapes": [{"questions": ["p"], "valeur": "P", "exclusion": "m"}, {"questions": ["q"], "valeur": "Q"}]},
    "questions": {"p": {"type": "noul", "instructions": "P ?", "preuve": "alpha"}, "q": {"type": "noul", "instructions": "Q ?"}},
}


class InformationMinimaleEtEditionTests(unittest.TestCase):
    def answers(self, **values: float) -> dict:
        base = {"p": 0.05, "q": 0.05, **values}
        return {n: {"type": "noul", "noul": v, "abstention": "passed", "low_confidence": False} for n, v in base.items()}

    def test_extrait_sans_information_aucun_appel(self):
        server = FakeServer()
        result = server.run("Un lecteur de musique portable.", json.loads(json.dumps(STEPS_CONTRACT)))
        self.assertEqual(server.seen, {})
        self.assertEqual(result["decision"], {"choix": "Z", "route": "auto", "motif": "defaut_z_sans_information"})
        self.assertEqual(result["preuve"], {"min_confidence": 0.8, "max_len": 8192, "information_minimale": False, "reponses": {}})
        self.assertEqual(result["artefact"], "etapes_laya")

    def test_extrait_avec_information_suit_la_regle(self):
        server = FakeServer({"answers": self.answers(q=0.9), "routing": {}, "usage": {}})
        result = server.run("Le mot est ici.", json.loads(json.dumps(STEPS_CONTRACT)))
        self.assertEqual(result["decision"], {"choix": "Q", "route": "auto", "motif": "q"})
        self.assertEqual(result["preuve"]["information_minimale"], True)
        self.assertEqual(result["preuve"]["edition_payante"], {"m": False})

    def test_edition_payante_excluse_et_consignee(self):
        server = FakeServer({"answers": self.answers(p=0.95), "routing": {}, "usage": {}})
        result = server.run("Alpha est premium. Le mot est ici.", json.loads(json.dumps(STEPS_CONTRACT)))
        self.assertEqual(result["decision"], {"choix": "Z", "route": "auto", "motif": "defaut_z", "exclusions": ["m_edition_payante"]})
        self.assertEqual(result["preuve"]["edition_payante"], {"m": True})

    def test_echec_ferme_garde_la_cle_de_la_regle(self):
        result = FakeServer(error=urllib.error.URLError("x")).run("Le mot est ici.", json.loads(json.dumps(STEPS_CONTRACT)))
        self.assertEqual(result["decision"], {"choix": "humain", "route": "review", "motif": "echec_canal_laya"})

    def test_expression_de_preuve_invalide_echec_ferme(self):
        broken = json.loads(json.dumps(STEPS_CONTRACT))
        broken["questions"]["p"]["preuve"] = "("
        result = FakeServer({"answers": self.answers(), "routing": {}, "usage": {}}).run("Le mot est ici.", broken)
        self.assertEqual(result["decision"]["motif"], "echec_canal_laya")
        self.assertIn("expression régulière", result["erreur"])


class CliTests(unittest.TestCase):
    def run_main(self, contract_text: str | None, *args: str, page: str | None = None) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            path, out = Path(tmp) / "contrat.json", Path(tmp) / "out.json"
            if contract_text is not None:
                path.write_text(contract_text, encoding="utf-8")
            argv = ["--contract", str(path), "--out", str(out), *args]
            if page is not None:
                (Path(tmp) / "page.txt").write_text(page, encoding="utf-8")
                argv += ["--page", str(Path(tmp) / "page.txt")]
            with mock.patch.dict(os.environ, {}, clear=True):
                self.assertEqual(measure.main(argv), 0)
            return json.loads(out.read_text(encoding="utf-8"))

    def test_contrat_absent_illisible_ou_incomplet(self):
        for text, cause in ((None, "contrat illisible"), ("{", "contrat illisible"), ("{}", "contrat invalide"),
                            ('{"questions": {}, "min_confidence": 1, "max_len": 1}', "contrat invalide")):
            with self.subTest(text=text):
                result = self.run_main(text, "--doc", __file__)
                self.assertEqual((result["decision"]["valeur"], result["decision"]["route"]), ("humain", "review"))
                self.assertIn(cause, result["erreur"])
                self.assertEqual(result["artefact"], "laya_mesure")

    def test_contrat_sans_identifiant(self):
        no_id = contract()
        del no_id["id"]
        result = self.run_main(json.dumps(no_id), "--doc", __file__)
        self.assertIn("contrat invalide", result["erreur"])

    def test_extrait_construit_depuis_la_page(self):
        padding = "Texte sans rapport. " * 400
        server = FakeServer({"answers": answers(a=0.97), "routing": {}, "usage": {}})
        with mock.patch.object(laya_call.urllib.request, "urlopen", server):
            result = self.run_main(json.dumps(contract()), page=padding + "Alpha est supporté ici. " + padding)
        sent = server.seen["body"]["state"]["documentation"]
        self.assertIn("Alpha", sent)
        self.assertLess(len(sent), 10_000)
        self.assertEqual(result["source"]["caracteres"], len(sent))
        self.assertEqual(result["decision"]["valeur"], "VA")

    def test_page_sans_terme_extrait_vide_renvoi_humain(self):
        server = FakeServer({"answers": answers(a=0.97, b=0.97), "routing": {}, "usage": {}})
        with mock.patch.object(laya_call.urllib.request, "urlopen", server):
            result = self.run_main(json.dumps(contract()), page="Un lecteur de musique portable.")
        self.assertEqual(result["source"]["caracteres"], 0)
        self.assertEqual(result["decision"], {"valeur": "humain", "route": "review", "motif": "rien"})  # « oui » sans preuve

    def test_contrat_illisible_avec_page_texte_brut_echec_ferme(self):
        result = self.run_main("{", page="Texte quelconque")
        self.assertEqual(result["source"]["caracteres"], len("Texte quelconque"))
        self.assertIn("contrat illisible", result["erreur"])

    def test_doc_et_page_exclusifs_et_obligatoires(self):
        with self.assertRaises(SystemExit):
            measure.main(["--contract", "c.json", "--doc", "a.txt", "--page", "b.txt"])
        with self.assertRaises(SystemExit):
            measure.main(["--contract", "c.json"])

    def test_doc_sur_stdin(self):
        server = FakeServer({"answers": answers(c=0.9), "routing": {}, "usage": {}})
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "contrat.json"
            path.write_text(json.dumps(contract()), encoding="utf-8")
            with mock.patch.object(laya_call.urllib.request, "urlopen", server), \
                 mock.patch("sys.stdin", io.StringIO("texte")), mock.patch("sys.stdout", io.StringIO()) as stdout, \
                 mock.patch.dict(os.environ, {}, clear=True):
                self.assertEqual(measure.main(["--contract", str(path), "--doc", "-"]), 0)
        self.assertEqual(json.loads(stdout.getvalue())["decision"]["valeur"], "VC")


if __name__ == "__main__":
    unittest.main()
