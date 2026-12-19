"""Flux des revues du workflow `core` : reviewers déclarés, gates humains, règles nommées, exclusion de la ronde de production.

Contrôle statique des fiches réelles de `core` : `python3 -m unittest discover -s scripts/tests`.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import stage_lint  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
CORE = REPO / "core"


def stages() -> dict[str, stage_lint.Stage]:
    found = {}
    for path in sorted((CORE / "common" / "stages").glob("*/*.md")):
        st = stage_lint.load_stage(path, REPO, "core")
        found[st.slug] = st
    return found


class CoreRevuesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stages = stages()

    def test_reviewers_declares_seulement_par_trois_stages(self):
        declared = {slug for slug, st in self.stages.items() if st.meta.get("reviewer")}
        self.assertEqual(declared, {"design-and-decisions", "security-consistency-check", "deployment-under-validation"})

    def test_stages_sans_revue_coherents(self):
        for slug in ("mockups", "requirements-analysis", "openspec-proposal"):
            meta = self.stages[slug].meta
            self.assertIsNone(meta.get("reviewer"), slug)
            self.assertEqual(meta.get("review_class"), "none", slug)
            self.assertNotIn("review_artifact", meta, slug)

    def test_plus_de_step_de_revue_de_coherence_sur_maquettes_et_besoins(self):
        for slug in ("mockups", "requirements-analysis"):
            body = "\n".join(text for _, text in self.stages[slug].body)
            self.assertNotIn("Reviewer de cohérence", body, slug)
            self.assertNotIn("Review artifact", body, slug)

    def test_gates_humains_inchanges(self):
        gates = {}
        for slug, st in self.stages.items():
            gates.setdefault(st.meta.get("human_gate"), set()).add(slug)
        self.assertEqual(gates["granular"], {"openspec-proposal", "design-and-decisions", "consolidation-handoff"})
        self.assertEqual(gates["light"], {"intent-scope-approval"})
        self.assertEqual(gates["explicit"], {"deployment-under-validation"})

    def test_design_declare_les_deux_appuis_et_le_reviewer_de_securite(self):
        meta = self.stages["design-and-decisions"].meta
        self.assertEqual(meta["reviewer"], "Reviewer de sécurité")
        self.assertEqual(meta["review_class"], "adversarial")
        for agent in ("Architecte Cybersécurité", "Reviewer de cohérence"):
            self.assertIn(agent, meta["support_agents"])

    def test_reviewers_exclus_de_la_ronde_de_production(self):
        body = "\n".join(text for _, text in self.stages["design-and-decisions"].body)
        self.assertIn("n'y entrent pas", body)
        self.assertIn("atteste dans son rapport n'avoir produit aucune partie de l'artefact", body)
        reviewer = (CORE / "common" / "protocols" / "reviewer.md").read_text(encoding="utf-8")
        self.assertIn("n'entre pas dans la ronde", reviewer)

    def test_impacts_de_securite_produits_avant_le_gate_de_la_proposition(self):
        proposal = self.stages["openspec-proposal"]
        self.assertIn("impacts_securite", proposal.produced())
        self.assertIn("Architecte de solution", proposal.meta["support_agents"])
        text = "\n".join(t for _, t in proposal.body)
        self.assertLess(text.index("### Step 4 — Impacts de sécurité"), text.index("### Step 7 — Gate granulaire"))
        self.assertIn("--avant-conception", text)
        self.assertIn("security_impact.py revue", text)
        self.assertIn("requise par défaut", text)

    def test_script_d_impacts_quitte_la_conception(self):
        design = "\n".join(t for _, t in self.stages["design-and-decisions"].body)
        self.assertNotIn("security_impact.py\" lancer", design)
        self.assertIn("openspec-proposal", design)

    def test_rule_ws_001_nomme_le_reviewer_de_securite(self):
        for rel in ("rules/workspace.md", "common/protocols/learning-loop.md"):
            text = (CORE / rel).read_text(encoding="utf-8")
            line = next(x for x in text.splitlines() if "RULE-WS-001" in x and "—" in x)
            self.assertIn("Reviewer de sécurité", line, rel)
            self.assertNotIn("Architecte cybersécurité", line, rel)

    def test_sg3_precise_dans_les_deux_protocoles(self):
        for rel in ("common/protocols/reviewer.md", "common/protocols/governance-security.md"):
            text = (CORE / rel).read_text(encoding="utf-8")
            self.assertIn("augmenter la profondeur", text, rel)

    def test_exceptions_du_reviewer_obligatoire(self):
        text = (CORE / "common" / "protocols" / "stage-definition.md").read_text(encoding="utf-8")
        self.assertIn("`openspec-proposal` déclare `reviewer: null`", text)
        self.assertIn("`design-and-decisions` déclare `reviewer: Reviewer de sécurité`", text)


if __name__ == "__main__":
    unittest.main()
