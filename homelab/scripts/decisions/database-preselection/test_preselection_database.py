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


if __name__ == "__main__":
    unittest.main()
