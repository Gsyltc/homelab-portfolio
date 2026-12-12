"""Tests de l'évaluation D8 : groupes déployés, rapport. Aucun réseau, aucun serveur Laya."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import group_eval as ge  # noqa: E402


def answer(noul=0.9, conf=0.9, proof=True):
    return {"noul": noul, "answer_confidence": conf, "preuve_trouvee": proof, "abstention": "passed"}


class DeployedGroupsTest(unittest.TestCase):
    def test_lit_la_seule_cle_main_group_et_normalise_la_casse(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for stack, text in (("a", 'name = "a"\nmain_group = "Gestion gaston"\ndb_password = "S3CRET"\n'),
                                ("b", 'name = "b"\n# main_group = "Canada"\n'),
                                ("c", 'name = "c"\nmain_group= "Développeurs"\n')):
                d = Path(tmp) / "terraform" / "swarm" / stack
                d.mkdir(parents=True)
                (d / "config.tfvars").write_text(text, encoding="utf-8")
            groups = ge.deployed_groups(Path(tmp))
        self.assertEqual(groups, {"a": "Gestion Gaston", "c": "Développeurs"})


class ReportTest(unittest.TestCase):
    def test_rapport(self) -> None:
        questions = list(ge.load_module(ge.SCRIPT).QUESTION_ORDER)
        rows = [
            {"stack": "a", "laya": "Canada", "motif": "usage_courant", "deploye": "Canada", "attendu": "Canada", "extrait": 900,
             "doc_ambigue": False, "pages_en_erreur": [], "reponses": {q: answer() for q in questions}},
            {"stack": "b", "laya": "humain", "motif": "aucun_groupe_determine", "deploye": None, "attendu": "Développeurs", "extrait": 50,
             "doc_ambigue": True, "pages_en_erreur": ["http://x : erreur"], "reponses": {q: answer(0.1, 0.9) for q in questions}},
        ]
        data = {"lignes": rows, "temoins": [{"temoin": "vide", "laya": "humain", "motif": "aucun_groupe_determine"}],
                "contrat": {"id": "main-group-preselection", "version": 1, "min_confidence": 0.8}}
        text = ge.report(data)
        self.assertIn("Évaluation de D8", text)
        self.assertIn("Stacks de référence : 2. Accord : 1.", text)
        self.assertIn("| `usage_courant` | 1 / 1 |", text)
        self.assertIn("Pages inaccessibles", text)


if __name__ == "__main__":
    unittest.main()
