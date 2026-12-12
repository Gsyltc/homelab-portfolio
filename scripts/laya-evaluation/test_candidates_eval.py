"""Tests de l'évaluation des décisions candidates : références, dépôts, rapport. Aucun réseau, aucun serveur Laya."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import candidates_eval as ce  # noqa: E402


def answer(noul=0.9, conf=0.9, proof=True, abstention="passed"):
    return {"noul": noul, "answer_confidence": conf, "preuve_trouvee": proof, "abstention": abstention}


class ReferenceTests(unittest.TestCase):
    def test_valkey_ignore_les_commentaires(self) -> None:
        self.assertEqual(ce.valkey_reference("env:\n  REDIS_URL: x\n"), "true")
        self.assertEqual(ce.valkey_reference("# redis plus utilisé\nimage: app\n"), "false")


class ChangelogTests(unittest.TestCase):
    LOG = "# Changelog\n\n## [2.0.0] - 2026-01-01\n### Breaking\n- API retirée\n\n## [1.9.0]\n- correctif\n\n## 1.0.0\n"

    def test_section_de_la_version_visee(self) -> None:
        section = ce.changelog_section(self.LOG, "v2.0.0")
        self.assertIn("API retirée", section)
        self.assertNotIn("correctif", section)

    def test_version_absente_ou_sous_chaine(self) -> None:
        self.assertEqual(ce.changelog_section(self.LOG, "v2.0"), "")
        self.assertEqual(ce.changelog_section(self.LOG, "v3.0.0"), "")
        self.assertIn("correctif", ce.changelog_section(self.LOG, "1.9.0"))


class RepoTests(unittest.TestCase):
    def test_depots_github_uniques(self) -> None:
        urls = ["https://raw.githubusercontent.com/o/r/HEAD/README.md", "https://raw.githubusercontent.com/o/r/main/x.md",
                "https://docs.x.io/a"]
        self.assertEqual(ce.github_repos(urls), ["o/r"])


class ContractTests(unittest.TestCase):
    def test_contrats_presents(self) -> None:
        self.assertTrue(all(ce.contract_path(d).exists() for d in ce.CANDIDATES))


class ReportTests(unittest.TestCase):
    def test_rapport(self) -> None:
        rows = [{"cas": "a", "laya": "true", "motif": "q", "signaux": [], "reference": "true", "erreur": None, "extrait": 900,
                 "doc_ambigue": False, "reponses": {"q": answer()}},
                {"cas": "b", "laya": "true", "motif": "q", "signaux": [], "reference": "false", "erreur": None, "extrait": 50,
                 "doc_ambigue": True, "reponses": {"q": answer(proof=False)}},
                {"cas": "c", "laya": "humain", "motif": "aucun", "signaux": [], "reference": "true", "erreur": None, "extrait": 900,
                 "doc_ambigue": False, "reponses": {"q": answer(0.1)}}]
        data = {"decision": "valkey", "lignes": rows, "temoins": [{"temoin": "vide", "laya": "humain", "motif": "aucun"}],
                "pages_en_erreur": ["x : erreur"], "questions": ["q"],
                "contrat": {"id": "valkey-need-preselection", "version": 2, "min_confidence": 0.8}}
        text = ce.report(data)
        self.assertIn("Cas de référence : 3. Accord : 1. Valeur différente (faux positifs) : 1. Renvoi humain : 1.", text)
        self.assertIn("| `q` | 2 | 1 | 1 | 1 | 0 |", text)
        self.assertIn("`auto` sur texte ambigu (< 200 caractères) : 1", text)


if __name__ == "__main__":
    unittest.main()
