#!/usr/bin/env python3
"""Tests du canal ombre D6 — réponse Laya factice, aucun réseau, aucune clé."""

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
import preselection_database as shadow  # noqa: E402


def answers(**values: float) -> dict:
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
            "postgres_disponible",
            "mysql_disponible",
            "mariadb_disponible",
            "mongodb_disponible",
            "stockage_embarque",
        ))
        contract = json.loads((HERE / "../../../../homelab/experiments/laya-shadow/decisions/database-preselection/database-preselection.questions.json").read_text())
        self.assertEqual(tuple(contract["questions"]), shadow.QUESTION_ORDER)

    def test_postgres_prioritaire(self):
        result = shadow.decide(all_answers(
            postgres_disponible=0.96, mysql_disponible=0.99, mongodb_disponible=0.99,
            stockage_embarque=0.99,
        ))
        self.assertEqual(result, {
            "database_type": "postgres", "route": "auto", "motif": "postgres_disponible",
        })

    def test_mysql_si_pas_de_postgres(self):
        result = shadow.decide(all_answers(mysql_disponible=0.9, stockage_embarque=0.9))
        self.assertEqual(result, {
            "database_type": "mysql", "route": "auto", "motif": "mysql_disponible",
        })

    def test_mariadb_si_pas_de_postgres_ni_mysql(self):
        result = shadow.decide(all_answers(mariadb_disponible=0.9))
        self.assertEqual(result["database_type"], "mariadb")

    def test_mongodb_si_pas_dautre_moteur(self):
        result = shadow.decide(all_answers(mongodb_disponible=0.9))
        self.assertEqual(result["database_type"], "mongodb")

    def test_none_si_stockage_embarque_seul(self):
        result = shadow.decide(all_answers(stockage_embarque=0.95))
        self.assertEqual(result, {
            "database_type": "none", "route": "auto", "motif": "stockage_embarque",
        })

    def test_aucun_mode_determine_va_a_lhumain(self):
        result = shadow.decide(all_answers())
        self.assertEqual(result, {
            "database_type": "humain", "route": "review", "motif": "aucun_mode_determine",
        })

    def test_abstention_sur_le_moteur_decisif_va_a_lhumain(self):
        data = all_answers(postgres_disponible=0.96)
        data["postgres_disponible"]["abstention"] = "abstained"
        self.assertEqual(
            shadow.decide(data)["motif"], "abstention_laya:postgres_disponible"
        )

    def test_abstention_sur_le_stockage_va_a_lhumain(self):
        data = all_answers(stockage_embarque=0.96)
        data["stockage_embarque"]["abstention"] = "unevaluated"
        self.assertEqual(shadow.decide(data)["database_type"], "humain")

    def test_abstention_en_aval_dun_oui_ne_bloque_pas(self):
        data = all_answers(postgres_disponible=0.96)
        data["mongodb_disponible"]["abstention"] = "abstained"
        data["stockage_embarque"]["abstention"] = "abstained"
        self.assertEqual(shadow.decide(data)["database_type"], "postgres")

    def test_reponses_incompletes_echec_ferme(self):
        data = all_answers()
        del data["mariadb_disponible"]
        with self.assertRaises(shadow.ShadowError):
            shadow.decide(data)

    def test_probabilite_invalide_echec_ferme(self):
        with self.assertRaises(shadow.ShadowError):
            shadow.decide(all_answers(postgres_disponible=1.2))

    def test_contract_drift_echec_ferme(self):
        contract = json.loads((HERE / "../../../../homelab/experiments/laya-shadow/decisions/database-preselection/database-preselection.questions.json").read_text())
        contract["questions"].pop("mongodb_disponible")
        with self.assertRaises(shadow.ShadowError):
            shadow.call_laya("doc", contract, "http://127.0.0.1:8000")

    def test_contract_order_drift_echec_ferme(self):
        contract = json.loads((HERE / "../../../../homelab/experiments/laya-shadow/decisions/database-preselection/database-preselection.questions.json").read_text())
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
            return FakeResponse(json.dumps({"answers": all_answers()}).encode())

        contract = json.loads((HERE / "../../../../homelab/experiments/laya-shadow/decisions/database-preselection/database-preselection.questions.json").read_text())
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

    def test_serveur_indisponible_fail_closed(self):
        contract = json.loads((HERE / "../../../../homelab/experiments/laya-shadow/decisions/database-preselection/database-preselection.questions.json").read_text())
        with mock.patch.object(shadow.urllib.request, "urlopen",
                               side_effect=urllib.error.URLError("refused")):
            result = shadow.build_result("doc", contract, "http://127.0.0.1:8000")
        self.assertEqual(result["decision"]["database_type"], "humain")
        self.assertEqual(result["decision"]["route"], "review")
        self.assertIn("erreur", result)


class CompareTests(unittest.TestCase):
    def test_accord_none(self):
        verdict, _ = compare.classify("none", "none", "auto", "keep", None)
        self.assertEqual(verdict, "accord")

    def test_vrai_positif_postgres(self):
        verdict, _ = compare.classify("none", "postgres", "auto", "modify", "postgres")
        self.assertEqual(verdict, "vrai_positif")

    def test_abstention_justifiee(self):
        verdict, _ = compare.classify("none", "humain", "review", "redo", "postgres")
        self.assertEqual(verdict, "abstention_justifiee")


if __name__ == "__main__":
    unittest.main()
