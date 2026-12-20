"""Gates d'Inception sous `poc` et `express`, contrôle final toujours produit : fiches réelles de `core`.

Contrôle statique : `python3 -m unittest discover -s scripts/tests`.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import stage_lint  # noqa: E402
import workflow_map  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
CORE = REPO / "core"
SCOPES = ["standard", "feature", "infra", "security-patch", "mvp", "poc", "express", "enterprise"]


def stages() -> dict[str, stage_lint.Stage]:
    found = {}
    for path in sorted((CORE / "common" / "stages").glob("*/*.md")):
        st = stage_lint.load_stage(path, REPO, "core")
        found[st.slug] = st
    return found


def body(st: stage_lint.Stage) -> str:
    return "\n".join(text for _, text in st.body)


def read(rel: str) -> str:
    return (CORE / rel).read_text(encoding="utf-8")


class CoreGatesPocExpressTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.stages = stages()

    def test_gate_de_la_proposition_absent_sous_poc_et_express(self):
        st = self.stages["openspec-proposal"]
        self.assertEqual(st.meta["human_gate"], "granular")
        self.assertEqual(st.gate_par_scope(), {"poc": "none", "express": "none"})
        for scope in ("poc", "express"):
            self.assertEqual(st.gate_under(scope), "none")
        self.assertEqual(st.gate_under("standard"), "granular")

    def test_gate_de_la_conception_conditionnel_sous_poc_et_express(self):
        st = self.stages["design-and-decisions"]
        self.assertEqual(st.gate_par_scope(), {"poc": "conditional", "express": "conditional"})
        self.assertIn("gate seulement avec ADR", st.meta["outputs"])

    def test_lignes_de_la_specification_portees_par_le_gate_de_l_adr_ou_de_construction(self):
        proposal = body(self.stages["openspec-proposal"])
        self.assertIn("**avec ADR**", proposal)
        self.assertIn("**sans ADR**", proposal)
        design = body(self.stages["design-and-decisions"])
        self.assertIn("ce gate n'existe **que s'il y a une ADR**", design)
        handoff = body(self.stages["consolidation-handoff"])
        self.assertIn("**sans ADR** (aucun gate d'Inception)", handoff)
        self.assertIn("**Avec ADR**, ces lignes ont déjà été validées au gate de l'ADR", handoff)

    def test_controle_final_toujours_execute(self):
        st = self.stages["security-consistency-check"]
        self.assertEqual(st.meta["execution"], "ALWAYS")
        self.assertIn("Step 0", body(st))
        self.assertIn("sans objet : plancher OWASP / STRIDE actif", body(st))
        self.assertIn("sans objet : aucune ADR", body(st))
        self.assertIn("controle_securite_coherence", st.produced())

    def test_consolidation_ne_consomme_que_des_artefacts_produits_sous_tous_les_scopes(self):
        handoff = self.stages["consolidation-handoff"]
        self.assertEqual(handoff.meta["requires_stage"], ["security-consistency-check"])
        check = self.stages["security-consistency-check"]
        self.assertTrue(check.active_under("poc") and check.active_under("express"))
        self.assertEqual(check.meta["execution"], "ALWAYS")

    def test_interventions_humaines_par_scope(self):
        listed = list(self.stages.values())
        expected = {"poc": 3, "express": 4, **{s: 5 for s in SCOPES if s not in ("poc", "express")}}
        for scope, total in expected.items():
            with self.subTest(scope=scope):
                self.assertEqual(workflow_map.interventions(listed, scope)[0], total)
        _, _, cond_poc = workflow_map.interventions(listed, "poc")
        self.assertEqual(cond_poc, ["design-and-decisions"])
        _, _, cond_express = workflow_map.interventions(listed, "express")
        self.assertEqual(cond_express, ["design-and-decisions", "deployment-under-validation"])

    def test_gate_par_scope_borne_aux_deux_stages_d_inception(self):
        declared = {slug for slug, st in self.stages.items() if "gate_par_scope" in st.meta}
        self.assertEqual(declared, {"openspec-proposal", "design-and-decisions"})

    def test_matrice_et_definition_documentent_le_champ(self):
        scopes = read("common/protocols/scopes-and-axes.md")
        self.assertIn("## Gates d'Inception sous `poc` et `express`", scopes)
        self.assertNotIn("validée au gate unique de Construction)", scopes)
        self.assertIn("gate_par_scope", read("common/protocols/stage-definition.md"))

    def test_aucun_renvoi_residuel_au_gate_unique_seul_sous_poc_et_express(self):
        for rel in ("common/stages/inception/requirements-analysis.md", "common/protocols/reviewer.md"):
            with self.subTest(rel=rel):
                text = read(rel)
                self.assertIn("gate de l'ADR s'il y en a une", text)

    def test_lien_inter_workflow_retire_de_la_fiche_de_l_agent_coordinateur(self):
        text = read("agents/architecture-solution-integration-agent.md")
        self.assertNotIn("homelab/common", text)
        self.assertIn("tu n'engages JAMAIS le workflow Homelab", text)


if __name__ == "__main__":
    unittest.main()
