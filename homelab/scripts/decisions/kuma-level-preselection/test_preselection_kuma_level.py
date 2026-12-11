#!/usr/bin/env python3
"""Tests du canal Laya D7 (criticité Uptime Kuma) — réponse Laya factice, aucun réseau, aucune clé."""

from __future__ import annotations

import io
import json
import os
import re
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import preselection_kuma_level as laya  # noqa: E402

CONTRACT_FILE = HERE / "kuma-level-preselection.questions.json"
STAGE = HERE.parents[2] / "common" / "stages" / "initialisation" / "kuma-level-preselection-laya.md"


def answers(**values: float) -> dict:
    return {
        name: {"type": "noul", "noul": value, "abstention": "passed", "low_confidence": False}
        for name, value in values.items()
    }


def all_answers(**overrides: float) -> dict:
    base = {name: 0.05 for name in laya.QUESTION_ORDER}
    base.update(overrides)
    return answers(**base)


def contract() -> dict:
    return json.loads(CONTRACT_FILE.read_text(encoding="utf-8"))


class DecideTests(unittest.TestCase):
    def test_ordre_et_niveaux_du_contrat(self):
        self.assertEqual(tuple(contract()["questions"]), laya.QUESTION_ORDER)
        self.assertEqual(laya.QUESTION_ORDER, (
            "dependance_multiple", "domotique_critique", "securite_reseau_alertes", "automatisation",
            "sauvegarde", "administration", "developpement", "application",
        ))
        self.assertEqual([laya.LEVELS[n] for n in laya.QUESTION_ORDER],
                         ["FATAL", "FATAL", "ERROR", "ERROR", "WARN", "WARN", "INFO", "INFO"])

    def test_types_et_niveaux_du_stage_correspondent_au_script(self):
        rows = re.findall(r"^\| \d \| `([a-z_]+)` \| [^|]+ \| `([A-Z]+)` \|", STAGE.read_text(encoding="utf-8"), re.M)
        self.assertEqual(dict(rows), laya.LEVELS)
        self.assertEqual([q for q, _ in rows], list(laya.QUESTION_ORDER))

    def test_chaque_question_donne_son_niveau(self):
        for name, level in laya.LEVELS.items():
            with self.subTest(name=name):
                self.assertEqual(laya.decide(all_answers(**{name: 0.9})),
                                 {"kuma_level": level, "route": "auto", "motif": name})

    def test_plus_fort_score_l_emporte(self):
        result = laya.decide(all_answers(dependance_multiple=0.85, sauvegarde=0.99, application=0.9))
        self.assertEqual(result, {"kuma_level": "WARN", "route": "auto", "motif": "sauvegarde"})

    def test_egalite_de_score_criticite_la_plus_haute(self):
        result = laya.decide(all_answers(automatisation=0.9, sauvegarde=0.9, application=0.9))
        self.assertEqual(result["motif"], "automatisation")

    def test_aucun_oui_va_a_l_humain(self):
        self.assertEqual(laya.decide(all_answers()),
                         {"kuma_level": "humain", "route": "review", "motif": "aucun_niveau_determine"})

    def test_question_en_doute_ecartee_si_un_oui_existe(self):
        data = all_answers(sauvegarde=0.9)
        data["securite_reseau_alertes"]["abstention"] = "abstained"
        data["application"]["low_confidence"] = True
        self.assertEqual(laya.decide(data)["motif"], "sauvegarde")

    def test_doute_sans_oui_va_a_l_humain(self):
        data = all_answers()
        data["securite_reseau_alertes"]["abstention"] = "abstained"
        result = laya.decide(data)
        self.assertEqual(result["kuma_level"], "humain")
        self.assertEqual(result["motif"], "abstention_laya:securite_reseau_alertes")

    def test_reponses_incompletes_echec_ferme(self):
        data = all_answers()
        del data["sauvegarde"]
        with self.assertRaises(laya.LayaError):
            laya.decide(data)

    def test_probabilite_invalide_echec_ferme(self):
        with self.assertRaises(laya.LayaError):
            laya.decide(all_answers(dependance_multiple=1.2))

    def test_contrat_derive_echec_ferme(self):
        c = contract()
        c["questions"].pop("sauvegarde")
        with self.assertRaises(laya.LayaError):
            laya.call_laya("doc", c, "http://127.0.0.1:8000")

    def test_ordre_derive_echec_ferme(self):
        c = contract()
        c["questions"] = dict(reversed(list(c["questions"].items())))
        with self.assertRaises(laya.LayaError):
            laya.call_laya("doc", c, "http://127.0.0.1:8000")


class CallLayaTests(unittest.TestCase):
    def test_requete_post_loopback_sans_cle(self):
        captured = {}

        def fake_urlopen(request, timeout):
            captured["url"] = request.full_url
            captured["headers"] = dict(request.header_items())
            captured["body"] = json.loads(request.data.decode("utf-8"))
            return io.BytesIO(json.dumps({"answers": all_answers()}).encode())

        with mock.patch.object(laya.urllib.request, "urlopen", fake_urlopen), \
             mock.patch.dict(os.environ, {}, clear=True):
            laya.call_laya("doc", contract(), "http://127.0.0.1:8000")
        self.assertEqual(captured["url"], "http://127.0.0.1:8000/v1/systemone")
        self.assertEqual(captured["body"]["model"], "multilingual")
        self.assertEqual(list(captured["body"]["questions"]), list(laya.QUESTION_ORDER))
        self.assertTrue(all("preuve" not in q for q in captured["body"]["questions"].values()))
        self.assertFalse(any(k.lower() == "authorization" for k in captured["headers"]))

    def test_serveur_indisponible_fail_closed(self):
        with mock.patch.object(laya.urllib.request, "urlopen", side_effect=urllib.error.URLError("refused")):
            result = laya.build_result("doc", contract(), "http://127.0.0.1:8000")
        self.assertEqual(result["decision"]["kuma_level"], "humain")
        self.assertEqual(result["decision"]["route"], "review")
        self.assertIn("erreur", result)

    def test_extrait_tronque_echec_ferme(self):
        def fake_urlopen(request, timeout):
            return io.BytesIO(json.dumps({"answers": all_answers(), "usage": {"truncated": True}}).encode())

        with mock.patch.object(laya.urllib.request, "urlopen", fake_urlopen), self.assertRaises(laya.LayaError):
            laya.call_laya("doc", contract(), "http://127.0.0.1:8000")

    def test_seuil_sur_answer_confidence(self):
        data = all_answers(dependance_multiple=0.96)
        data["dependance_multiple"]["answer_confidence"] = 0.7
        self.assertEqual(laya.decide(data, None, 0.8)["motif"], "abstention_laya:dependance_multiple")


class EvidenceTests(unittest.TestCase):
    NEUTRAL = "A portable music player. Charge the battery, then press the central button."

    def evidence(self, doc):
        return {name: laya.evidence_found(doc, q) for name, q in contract()["questions"].items()}

    def test_chaque_question_porte_une_preuve(self):
        self.assertTrue(all(q.get("preuve") for q in contract()["questions"].values()))

    def test_terme_absent_oui_de_laya_non_retenu(self):
        evidence = self.evidence(self.NEUTRAL)
        result = laya.decide(all_answers(dependance_multiple=0.99, sauvegarde=0.99), evidence)
        self.assertEqual(result["motif"], "aucun_niveau_determine")

    def test_terme_present_oui_retenu(self):
        evidence = self.evidence("Backup server with scheduled snapshots.")
        self.assertEqual(laya.decide(all_answers(sauvegarde=0.9), evidence)["kuma_level"], "WARN")

    def test_application_exige_un_terme(self):
        self.assertFalse(self.evidence(self.NEUTRAL)["application"])
        self.assertTrue(self.evidence("A self-hosted web app for your documents.")["application"])

    def test_artefact_consigne_la_preuve(self):
        payload = {"answers": all_answers(dependance_multiple=0.99), "routing": {}, "usage": {}}
        with mock.patch.object(laya, "call_laya", return_value=payload):
            result = laya.build_result(self.NEUTRAL, contract(), "http://127.0.0.1:8000")
        self.assertFalse(result["preuve"]["reponses"]["dependance_multiple"]["preuve_trouvee"])
        self.assertEqual(result["artefact"], "kuma_level_preselectionne_laya")
        self.assertEqual(result["decision"]["kuma_level"], "humain")


class MainTests(unittest.TestCase):
    def run_main(self, *argv, text="extrait"):
        with tempfile.TemporaryDirectory() as tmp:
            page, out = Path(tmp) / "page.txt", Path(tmp) / "out.json"
            page.write_text(text, encoding="utf-8")
            args = [a.replace("PAGE", str(page)) for a in argv]
            code = laya.main([*args, "--out", str(out)])
            return code, json.loads(out.read_text(encoding="utf-8"))

    def test_contrat_absent_echec_ferme(self):
        code, result = self.run_main("--doc", "PAGE", "--contract", str(HERE / "absent.json"))
        self.assertEqual(code, 0)
        self.assertEqual(result["decision"]["kuma_level"], "humain")
        self.assertIn("contrat illisible", result["erreur"])

    def test_page_construit_l_extrait(self):
        payload = {"answers": all_answers(sauvegarde=0.97), "routing": {}, "usage": {}}
        padding = "Texte sans rapport. " * 400
        with mock.patch.object(laya, "call_laya", return_value=payload) as call:
            code, result = self.run_main("--page", "PAGE", text=padding + "Backup of your data. " + padding)
        self.assertEqual(code, 0)
        self.assertIn("Backup", call.call_args.args[0])
        self.assertLess(len(call.call_args.args[0]), 10_000)
        self.assertEqual(result["decision"]["kuma_level"], "WARN")

    def test_doc_et_page_exclusifs(self):
        with self.assertRaises(SystemExit):
            laya.main(["--doc", "a.txt", "--page", "b.txt"])

    def test_schema_decrit_l_artefact(self):
        schema = json.loads((HERE / "laya.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(schema["properties"]["artefact"], {"const": "kuma_level_preselectionne_laya"})
        self.assertEqual(schema["properties"]["decision"]["required"], ["kuma_level", "route", "motif"])


if __name__ == "__main__":
    unittest.main()
