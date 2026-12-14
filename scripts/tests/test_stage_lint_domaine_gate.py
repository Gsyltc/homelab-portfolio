"""Domaine à arbitrer : ordre du gate léger, documentation et détection du scope après la réponse (Homelab)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import stage_lint  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
IDEATION = REPO / "homelab" / "common" / "stages" / "ideation"
DOCS = ("n8n-documentation", "home-assistant-documentation")


class DomaineGateLegerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        stages, cls.devs, cls.unavailable = stage_lint.lint(REPO, ["homelab"])
        cls.stages = {s.slug: s for s in stages}

    def test_homelab_sans_ecart_strict(self) -> None:
        self.assertEqual(self.unavailable, [])
        self.assertEqual(self.devs, [])

    def test_reponse_humaine_produit_le_domaine_decide(self) -> None:
        self.assertIn("routage_domaine_decide", self.stages["intent-scope-approval"].produced())
        self.assertIn("routage_domaine_decide", self.stages["domain-triage"].produced())

    def test_documentation_consomme_le_domaine_decide(self) -> None:
        for slug in DOCS:
            with self.subTest(stage=slug):
                self.assertIn(("routage_domaine_decide", True), self.stages[slug].consumed())

    def test_aucune_fiche_ne_place_la_documentation_apres_le_gate_sans_seconde_presentation(self) -> None:
        for path in IDEATION.glob("*.md"):
            with self.subTest(fiche=path.name):
                self.assertNotRegex(path.read_text(encoding="utf-8"), r"s'exécute après ce gate")

    def test_intent_scope_approval_decrit_deux_presentations_dans_un_gate(self) -> None:
        text = (IDEATION / "intent-scope-approval.md").read_text(encoding="utf-8")
        self.assertRegex(text, r"(?s)Domaine à arbitrer : deux présentations, un seul gate.*seconde présentation")
        self.assertRegex(text, r"scope-detection.*Step 2.*n8n-documentation.*home-assistant-documentation")

    def test_exception_de_graphe_ecrite_dans_la_fiche(self) -> None:
        text = (IDEATION / "intent-scope-approval.md").read_text(encoding="utf-8")
        self.assertRegex(text, r"Exception de graphe.*ordre nominal.*seule exception")
        self.assertNotRegex(text, r"ADR-0\d{3}")

    def test_routage_domaine_decide_a_deux_producteurs_declares(self) -> None:
        producers = sorted(s for s, st in self.stages.items() if "routage_domaine_decide" in st.produced())
        self.assertEqual(producers, ["domain-triage", "intent-scope-approval"])

    def test_scope_detection_ne_produit_rien_avant_la_reponse(self) -> None:
        text = (IDEATION / "scope-detection.md").read_text(encoding="utf-8")
        self.assertRegex(text, r"Ne produire ni scope ni axes")


if __name__ == "__main__":
    unittest.main()
