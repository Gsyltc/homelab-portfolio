"""Tests de scripts/validate_skill_workflow.py : règle `## Workflow` des skills."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import validate_skill_workflow as v  # noqa: E402

OK = "# S\n\n## Workflow\n\n```\nProgress:\n- Step 1: Lire\n- Step 2: Faire\n```\n\n## Suite\n"


class CheckTest(unittest.TestCase):
    def test_conforme(self) -> None:
        self.assertIsNone(v.check(OK))

    def test_suffixe_lettre(self) -> None:
        self.assertIsNone(v.check("## Workflow\n- Step 6b: Matrice\n"))

    def test_section_absente(self) -> None:
        self.assertIn("absente", v.check("# S\n\n## Autre\n- Step 1: x\n"))

    def test_sans_etape(self) -> None:
        self.assertIn("sans étape", v.check("## Workflow\n\nTexte libre.\n"))

    def test_etape_hors_section(self) -> None:
        self.assertIn("sans étape", v.check("## Workflow\n\nTexte.\n\n## Suite\n- Step 1: x\n"))

    def test_titre_different_refuse(self) -> None:
        self.assertIn("absente", v.check("## Workflow obligatoire\n- Step 1: x\n"))
        self.assertIn("absente", v.check("### Workflow\n- Step 1: x\n"))

    def test_titre_dans_bloc_de_code_ignore(self) -> None:
        texte = "# S\n\n````markdown\n## Workflow\n\n```\n- Step 1: x\n```\n````\n"
        self.assertIn("absente", v.check(texte))

    def test_case_a_cocher_refusee_dans_workflow(self) -> None:
        self.assertIn("sans étape", v.check("## Workflow\n- [ ] Step 1: x\n"))

    def test_format_libre_refuse(self) -> None:
        self.assertIn("sans étape", v.check("## Workflow\n- Lire\n- Faire\n"))


class MainTest(unittest.TestCase):
    def _skill(self, d: str, name: str, body: str) -> Path:
        p = Path(d) / name
        p.mkdir()
        (p / "SKILL.md").write_text(body, encoding="utf-8")
        return p

    def test_codes_de_sortie(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            bon = self._skill(d, "bon", OK)
            mauvais = self._skill(d, "mauvais", "# S\n")
            self.assertEqual(v.main([str(bon)]), 0)
            self.assertEqual(v.main([str(mauvais)]), 0)  # informatif
            self.assertEqual(v.main(["--strict", str(bon)]), 0)
            self.assertEqual(v.main(["--strict", str(mauvais)]), 1)

    def test_skill_authoring_conforme(self) -> None:
        p = v.ROOT / "plugins/general-purpose-assistant/skills/skill-authoring"
        self.assertEqual(v.main(["--strict", str(p)]), 0)


if __name__ == "__main__":
    unittest.main()
