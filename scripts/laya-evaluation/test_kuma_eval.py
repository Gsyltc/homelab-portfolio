"""Tests de l'évaluation D7 : pages, niveaux déployés, seuils, rapport. Aucun réseau, aucun serveur Laya."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import kuma_eval as ke  # noqa: E402


def answer(noul=0.9, conf=0.9, proof=True, abstention="passed"):
    return {"noul": noul, "answer_confidence": conf, "preuve_trouvee": proof, "abstention": abstention}


class ServiceUrlsTest(unittest.TestCase):
    def test_readme_brut_conserve_et_page_de_doc_remplacee_par_la_racine(self) -> None:
        urls = ["https://raw.githubusercontent.com/o/r/HEAD/README.md", "https://docs.x.io/auth/oidc/", "https://docs.x.io/install/"]
        self.assertEqual(ke.service_urls(urls), [urls[0], "https://docs.x.io/"])


class DeployedLevelsTest(unittest.TestCase):
    def test_lit_la_seule_cle_kuma_level(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for stack, text in (("a", 'name = "a"\nkuma_level= "warn"\ndb_password = "S3CRET"\n'),
                                ("b", 'name = "b"\n# kuma_level = "FATAL"\n')):
                d = Path(tmp) / "terraform" / "swarm" / stack
                d.mkdir(parents=True)
                (d / "config.tfvars").write_text(text, encoding="utf-8")
            levels = ke.deployed_levels(Path(tmp))
        self.assertEqual(levels, {"a": "WARN"})


class YesAtTest(unittest.TestCase):
    def test_seuil_et_garde(self) -> None:
        self.assertTrue(ke.yes_at(answer(), 0.8, True))
        self.assertFalse(ke.yes_at(answer(conf=0.7), 0.8, False))
        self.assertFalse(ke.yes_at(answer(proof=False), 0.5, True))
        self.assertTrue(ke.yes_at(answer(proof=False), 0.5, False))
        self.assertFalse(ke.yes_at(answer(noul=0.3), 0.5, False))


class ReportTest(unittest.TestCase):
    def test_rapport(self) -> None:
        questions = list(ke.load_module(ke.SCRIPT).QUESTION_ORDER)
        rows = [
            {"stack": "a", "laya": "FATAL", "motif": "dependance_multiple", "deploye": "FATAL", "attendu": "FATAL", "extrait": 900,
             "doc_ambigue": False, "pages_en_erreur": [], "reponses": {q: answer() for q in questions}},
            {"stack": "b", "laya": "humain", "motif": "aucun_niveau_determine", "deploye": None, "attendu": "INFO", "extrait": 50,
             "doc_ambigue": True, "pages_en_erreur": ["http://x : erreur"], "reponses": {q: answer(0.1, 0.9) for q in questions}},
        ]
        data = {"lignes": rows, "temoins": [{"temoin": "vide", "laya": "humain", "motif": "aucun_niveau_determine"}],
                "contrat": {"id": "kuma-level-preselection", "version": 2, "min_confidence": 0.8}}
        text = ke.report(data)
        self.assertIn("Stacks de référence : 2. Accord : 1. Niveau différent : 0. Renvoi humain : 1.", text)
        self.assertIn("| `dependance_multiple` | 1 / 1 |", text)
        self.assertIn("Pages inaccessibles", text)


if __name__ == "__main__":
    unittest.main()
