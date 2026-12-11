#!/usr/bin/env python3
"""Tests du canal Laya D6 — réponse Laya factice, aucun réseau, aucune clé."""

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

import preselection_database as laya  # noqa: E402


def answers(**values: float) -> dict:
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
            "postgres_disponible",
            "mysql_disponible",
            "mariadb_disponible",
            "mongodb_disponible",
            "stockage_embarque",
        ))
        contract = json.loads((HERE / "database-preselection.questions.json").read_text())
        self.assertEqual(tuple(contract["questions"]), laya.QUESTION_ORDER)

    def test_postgres_prioritaire(self):
        result = laya.decide(all_answers(
            postgres_disponible=0.96, mysql_disponible=0.99, mongodb_disponible=0.99,
            stockage_embarque=0.99,
        ))
        self.assertEqual(result, {
            "database_type": "postgres", "route": "auto", "motif": "postgres_disponible",
        })

    def test_mysql_si_pas_de_postgres(self):
        result = laya.decide(all_answers(mysql_disponible=0.9, stockage_embarque=0.9))
        self.assertEqual(result, {
            "database_type": "mysql", "route": "auto", "motif": "mysql_disponible",
        })

    def test_mariadb_si_pas_de_postgres_ni_mysql(self):
        result = laya.decide(all_answers(mariadb_disponible=0.9))
        self.assertEqual(result["database_type"], "mariadb")

    def test_mongodb_si_pas_dautre_moteur(self):
        result = laya.decide(all_answers(mongodb_disponible=0.9))
        self.assertEqual(result["database_type"], "mongodb")

    def test_none_si_stockage_embarque_seul(self):
        result = laya.decide(all_answers(stockage_embarque=0.95))
        self.assertEqual(result, {
            "database_type": "none", "route": "auto", "motif": "stockage_embarque",
        })

    def test_aucun_mode_determine_va_a_lhumain(self):
        result = laya.decide(all_answers())
        self.assertEqual(result, {
            "database_type": "humain", "route": "review", "motif": "aucun_mode_determine",
        })

    def test_abstention_sur_le_moteur_decisif_va_a_lhumain(self):
        data = all_answers(postgres_disponible=0.96)
        data["postgres_disponible"]["abstention"] = "abstained"
        self.assertEqual(
            laya.decide(data)["motif"], "abstention_laya:postgres_disponible"
        )

    def test_abstention_sur_le_stockage_va_a_lhumain(self):
        data = all_answers(stockage_embarque=0.96)
        data["stockage_embarque"]["abstention"] = "unevaluated"
        self.assertEqual(laya.decide(data)["database_type"], "humain")

    def test_abstention_en_aval_dun_oui_ne_bloque_pas(self):
        data = all_answers(postgres_disponible=0.96)
        data["mongodb_disponible"]["abstention"] = "abstained"
        data["stockage_embarque"]["abstention"] = "abstained"
        self.assertEqual(laya.decide(data)["database_type"], "postgres")

    def test_reponses_incompletes_echec_ferme(self):
        data = all_answers()
        del data["mariadb_disponible"]
        with self.assertRaises(laya.LayaError):
            laya.decide(data)

    def test_probabilite_invalide_echec_ferme(self):
        with self.assertRaises(laya.LayaError):
            laya.decide(all_answers(postgres_disponible=1.2))

    def test_contract_drift_echec_ferme(self):
        contract = json.loads((HERE / "database-preselection.questions.json").read_text())
        contract["questions"].pop("mongodb_disponible")
        with self.assertRaises(laya.LayaError):
            laya.call_laya("doc", contract, "http://127.0.0.1:8000")

    def test_contract_order_drift_echec_ferme(self):
        contract = json.loads((HERE / "database-preselection.questions.json").read_text())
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
            return FakeResponse(json.dumps({"answers": all_answers()}).encode())

        contract = json.loads((HERE / "database-preselection.questions.json").read_text())
        with mock.patch.object(laya.urllib.request, "urlopen", fake_urlopen), \
             mock.patch.dict(os.environ, {}, clear=True):
            laya.call_laya("doc", contract, "http://127.0.0.1:8000")

        self.assertEqual(captured["url"], "http://127.0.0.1:8000/v1/systemone")
        self.assertEqual(captured["method"], "POST")
        self.assertEqual(captured["body"]["state"], {"documentation": "doc"})
        self.assertEqual(captured["body"]["min_confidence"], 0.8)
        self.assertEqual(captured["body"]["max_len"], 8192)
        self.assertEqual(captured["body"]["model"], "multilingual")
        self.assertEqual(len(captured["body"]["questions"]), 5)
        self.assertEqual(list(captured["body"]["questions"]), list(laya.QUESTION_ORDER))
        self.assertFalse(any(k.lower() == "authorization" for k in captured["headers"]))

    def test_serveur_indisponible_fail_closed(self):
        contract = json.loads((HERE / "database-preselection.questions.json").read_text())
        with mock.patch.object(laya.urllib.request, "urlopen",
                               side_effect=urllib.error.URLError("refused")):
            result = laya.build_result("doc", contract, "http://127.0.0.1:8000")
        self.assertEqual(result["decision"]["database_type"], "humain")
        self.assertEqual(result["decision"]["route"], "review")
        self.assertIn("erreur", result)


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
        self.assertEqual(result["decision"]["database_type"], "humain")
        self.assertEqual(result["decision"]["route"], "review")
        self.assertIn("contrat illisible", result["erreur"])

    def test_contrat_json_invalide(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text("{", encoding="utf-8")
            result = self.run_main(bad)
        self.assertEqual(result["decision"]["database_type"], "humain")
        self.assertEqual(result["decision"]["route"], "review")

    def test_contrat_incomplet(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text("{}", encoding="utf-8")
            result = self.run_main(bad)
        self.assertEqual(result["decision"]["database_type"], "humain")
        self.assertIn("contrat invalide", result["erreur"])


class PiegesLayaTests(unittest.TestCase):
    """Pièges documentés de Laya : troncature, seuil sur `answer_confidence`."""

    def test_extrait_tronque_echec_ferme(self):
        def fake_urlopen(request, timeout):
            return io.BytesIO(json.dumps({"answers": all_answers(), "usage": {"truncated": True}}).encode("utf-8"))

        with mock.patch.object(laya.urllib.request, "urlopen", fake_urlopen), self.assertRaises(laya.LayaError):
            laya.call_laya("doc", laya.load_contract(laya.CONTRACT), "http://127.0.0.1:8000")

    def test_seuil_sur_answer_confidence(self):
        data = all_answers(postgres_disponible=0.96)
        data["postgres_disponible"]["answer_confidence"] = 0.7
        self.assertEqual(laya.decide(data, None, 0.8)["motif"], "abstention_laya:postgres_disponible")

    def test_answer_confidence_suffisante_ne_bloque_pas(self):
        data = all_answers(postgres_disponible=0.96)
        data["postgres_disponible"]["answer_confidence"] = 0.96
        self.assertEqual(laya.decide(data, None, 0.8)["database_type"], "postgres")


class EvidenceTests(unittest.TestCase):
    """Garde de preuve : Laya reconnaît le thème « base de données », le moteur doit figurer dans l'extrait."""

    TEXT = "The application stores its data in a database. Configure the connection string and credentials."

    def contract(self):
        return laya.load_contract(laya.CONTRACT)

    def evidence(self, doc):
        return {name: laya.evidence_found(doc, q) for name, q in self.contract()["questions"].items()}

    def test_contrat_porte_une_preuve_par_question(self):
        questions = self.contract()["questions"]
        self.assertTrue(all(q.get("preuve") for q in questions.values()))

    def test_moteur_absent_oui_de_laya_non_retenu(self):
        evidence = self.evidence(self.TEXT)
        self.assertFalse(any(evidence.values()))
        result = laya.decide(all_answers(postgres_disponible=0.99, stockage_embarque=0.99), evidence)
        self.assertEqual(result["motif"], "aucun_mode_determine")

    def test_moteur_present_oui_retenu(self):
        evidence = self.evidence("Supported databases: PostgreSQL 15 and later.")
        self.assertEqual(laya.decide(all_answers(postgres_disponible=0.96), evidence)["database_type"], "postgres")

    def test_stockage_embarque_exige_un_terme(self):
        self.assertTrue(self.evidence("Data is kept in an embedded SQLite file.")["stockage_embarque"])
        self.assertFalse(self.evidence(self.TEXT)["stockage_embarque"])

    def test_abstention_sans_preuve_ne_bloque_pas(self):
        data = all_answers(stockage_embarque=0.99)
        data["postgres_disponible"] = {"type": "noul", "noul": 0.6, "abstention": "abstained", "low_confidence": True}
        evidence = self.evidence("Data is kept in an embedded SQLite file.")
        self.assertEqual(laya.decide(data, evidence)["database_type"], "none")

    def test_champ_preuve_non_envoye_au_serveur(self):
        captured = {}

        def fake_urlopen(request, timeout):
            captured["body"] = json.loads(request.data.decode("utf-8"))
            return io.BytesIO(json.dumps({"answers": all_answers()}).encode("utf-8"))

        with mock.patch.object(laya.urllib.request, "urlopen", fake_urlopen):
            laya.call_laya("doc", self.contract(), "http://127.0.0.1:8000")
        self.assertTrue(all("preuve" not in q for q in captured["body"]["questions"].values()))

    def test_artefact_consigne_la_preuve(self):
        payload = {"answers": all_answers(postgres_disponible=0.99), "routing": {}, "usage": {}}
        with mock.patch.object(laya, "call_laya", return_value=payload):
            result = laya.build_result(self.TEXT, self.contract(), "http://127.0.0.1:8000")
        self.assertFalse(result["preuve"]["reponses"]["postgres_disponible"]["preuve_trouvee"])
        self.assertEqual(result["decision"]["database_type"], "humain")


class PageOptionTests(unittest.TestCase):
    """`--page` : le script construit lui-même l'extrait ciblé ; `--doc` reste accepté."""

    def run_main(self, text, *extra):
        import tempfile  # noqa: PLC0415

        with tempfile.TemporaryDirectory() as tmp:
            page, out = Path(tmp) / "page.txt", Path(tmp) / "out.json"
            page.write_text(text, encoding="utf-8")
            with mock.patch.object(laya, "call_laya", return_value={"answers": all_answers(postgres_disponible=0.97), "routing": {}, "usage": {}}) as call:
                code = laya.main(["--page", str(page), "--out", str(out), *extra])
            return code, json.loads(out.read_text(encoding="utf-8")), call

    def test_extrait_construit_depuis_la_page(self):
        padding = "Texte sans rapport. " * 400
        code, result, call = self.run_main(padding + "PostgreSQL est supporté ici. " + padding)
        self.assertEqual(code, 0)
        sent = call.call_args.args[0]
        self.assertIn("PostgreSQL", sent)
        self.assertLess(len(sent), 10_000)
        self.assertEqual(result["source"]["caracteres"], len(sent))

    def test_page_sans_terme_extrait_vide(self):
        code, result, _ = self.run_main("Un lecteur de musique portable.")
        self.assertEqual(code, 0)
        self.assertEqual(result["decision"]["route"], "review")

    def test_doc_et_page_exclusifs(self):
        with self.assertRaises(SystemExit):
            laya.main(["--doc", "a.txt", "--page", "b.txt"])


if __name__ == "__main__":
    unittest.main()
