"""Tests de stage_lint.py sur le flux n8n (ADR-0108) : scopes `n8n-ecriture` / `n8n-lecture`, voies, stages n8n."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import stage_lint  # noqa: E402
from test_stage_lint_scopes import ScopesCase, stage  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
HOMELAB = REPO / "homelab"
ECR, LEC = "n8n-ecriture", "n8n-lecture"
BOTH = [ECR, LEC]

CONFIG = {
    "route_scopes": {"standard": ["stack-update"], ECR: [ECR], LEC: [LEC]},
    "gate_ceilings": {"ideation": "light", "cadrage": "granular", "production": "granular",
                      "validation": "explicit", "deploiement": "none"},
}


def flux(**changes) -> dict:
    """Chaîne n8n minimale : documentation → cadrage → production → validation → application → clôture."""
    files = {
        "initialisation/observe.md": stage("observe", "initialisation", BOTH, produces=["fait"]),
        "ideation/scope-detection.md": stage(
            "scope-detection", "ideation", BOTH, produces=["scope_propose"],
            consumes=[("fait", True)], requires=["observe"]),
        "ideation/n8n-documentation.md": stage(
            "n8n-documentation", "ideation", BOTH, produces=["documentation_flux_n8n"],
            consumes=[("fait", True)], requires=["observe"]),
        "cadrage/n8n-proposal.md": stage(
            "n8n-proposal", "cadrage", [ECR], gate="granular", produces=["cadrage_n8n"],
            consumes=[("documentation_flux_n8n", True)], requires=["n8n-documentation"]),
        "production/n8n-produce.md": stage(
            "n8n-produce", "production", BOTH, produces=["proposition_n8n"],
            consumes=[("documentation_flux_n8n", True), ("cadrage_n8n", False, [ECR]),
                      ("scope_propose", False, [LEC])],
            requires=["n8n-documentation"], routes={ECR: ["n8n-proposal"], LEC: ["scope-detection"]}),
        "production/quality-control.md": stage(
            "quality-control", "production", ["stack-update"], gate="granular", produces=["qa_go"]),
        "validation/human-granular-validation.md": stage(
            "human-granular-validation", "validation", ["stack-update", ECR], gate="explicit",
            produces=["autorisation_appels_n8n"],
            consumes=[("qa_go", False, ["standard"]), ("proposition_n8n", False, [ECR])],
            routes={"standard": ["quality-control"], ECR: ["n8n-produce"]}),
        "deploiement/n8n-application.md": stage(
            "n8n-application", "deploiement", [ECR], produces=["flux_n8n_applique"],
            consumes=[("autorisation_appels_n8n", True), ("proposition_n8n", True)],
            requires=["n8n-produce", "human-granular-validation"]),
        "deploiement/closure.md": stage(
            "closure", "deploiement", BOTH,
            consumes=[("autorisation_appels_n8n", False, [ECR]), ("flux_n8n_applique", False, [ECR]),
                      ("proposition_n8n", False, [LEC])],
            routes={ECR: ["human-granular-validation", "n8n-application"], LEC: ["n8n-produce"]}),
    }
    files.update(changes)
    return files


class FluxN8nSyntheticTest(ScopesCase):
    def test_flux_conforme(self) -> None:
        self.assertEqual(self.run_lint(flux(), CONFIG), [])

    def test_voie_ecriture_inactive_sous_lecture_signalee(self) -> None:
        files = flux(**{"production/n8n-produce.md": stage(
            "n8n-produce", "production", [ECR], produces=["proposition_n8n"],
            consumes=[("documentation_flux_n8n", True), ("cadrage_n8n", False, [ECR]),
                      ("scope_propose", False, [LEC])],
            requires=["n8n-documentation"], routes={ECR: ["n8n-proposal"], LEC: ["scope-detection"]})})
        found = self.of(self.run_lint(files, CONFIG), "voie-scope")
        self.assertEqual(len(found), 1)
        self.assertIn(f"voie « {LEC} » : « {LEC} » absent de `scopes`", found[0].message)

    def test_stage_de_voie_ecriture_inactif_sous_lecture(self) -> None:
        files = flux(**{"production/n8n-produce.md": stage(
            "n8n-produce", "production", BOTH, produces=["proposition_n8n"],
            consumes=[("documentation_flux_n8n", True), ("cadrage_n8n", False, [ECR]),
                      ("scope_propose", False, [LEC])],
            requires=["n8n-documentation"], routes={ECR: ["n8n-proposal"], LEC: ["n8n-proposal"]})})
        found = self.of(self.run_lint(files, CONFIG), "scope-prerequis")
        self.assertTrue(any(f"voie « {LEC} » : « n8n-proposal » inactif sous « {LEC} »" in d.message for d in found))

    def test_artefact_obligatoire_sans_producteur_sous_lecture(self) -> None:
        files = flux(**{"production/n8n-produce.md": stage(
            "n8n-produce", "production", BOTH, produces=["proposition_n8n"],
            consumes=[("documentation_flux_n8n", True), ("cadrage_n8n", True)],
            requires=["n8n-documentation", "n8n-proposal"])})
        found = self.of(self.run_lint(files, CONFIG), "scope-prerequis")
        self.assertTrue(any("`cadrage_n8n` obligatoire sans producteur actif" in d.message and f"« {LEC} »" in d.message
                            for d in found))

    def test_application_au_dessus_du_plafond_du_deploiement(self) -> None:
        files = flux(**{"deploiement/n8n-application.md": stage(
            "n8n-application", "deploiement", [ECR], gate="explicit", produces=["flux_n8n_applique"],
            consumes=[("autorisation_appels_n8n", True), ("proposition_n8n", True)],
            requires=["n8n-produce", "human-granular-validation"])})
        found = self.of(self.run_lint(files, CONFIG), "gate-plafond")
        self.assertEqual([Path(d.file).stem for d in found], ["n8n-application"])


class FluxN8nDepotTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        stages, devs, unavailable = stage_lint.lint(REPO, ["homelab"])
        cls.stages = {s.slug: s for s in stages}
        cls.devs = devs
        cls.unavailable = unavailable

    def test_homelab_sans_ecart_strict(self) -> None:
        self.assertEqual(self.unavailable, [])
        self.assertEqual(self.devs, [])
        self.assertTrue(stage_lint.strict_workflow(REPO, "homelab"))

    def test_fiches_de_scope(self) -> None:
        scopes = HOMELAB / "scopes"
        self.assertTrue((scopes / f"{ECR}.md").is_file())
        self.assertTrue((scopes / f"{LEC}.md").is_file())
        self.assertFalse((scopes / "n8n.md").exists())

    def test_voies_n8n_declarees(self) -> None:
        routes = stage_lint._config_map(REPO, "homelab", "route_scopes")
        self.assertEqual(routes.get(ECR), [ECR])
        self.assertEqual(routes.get(LEC), [LEC])
        self.assertEqual(routes.get("n8n"), BOTH)

    def test_stages_n8n_et_scopes(self) -> None:
        expected = {
            "n8n-documentation": BOTH,
            "n8n-proposal": [ECR],
            "n8n-produce": BOTH,
            "n8n-application": [ECR],
        }
        for slug, scopes in expected.items():
            with self.subTest(stage=slug):
                self.assertIn(slug, self.stages)
                self.assertEqual(self.stages[slug].scopes(), scopes)

    def test_phases_des_stages_n8n(self) -> None:
        phases = {"n8n-documentation": "ideation", "n8n-proposal": "cadrage",
                  "n8n-produce": "production", "n8n-application": "deploiement"}
        for slug, phase in phases.items():
            with self.subTest(stage=slug):
                self.assertEqual(self.stages[slug].phase, phase)

    def test_voies_de_production_et_de_cloture(self) -> None:
        self.assertEqual(self.stages["n8n-produce"].routes(),
                         {ECR: ["n8n-proposal"], LEC: ["scope-detection"]})
        closure = self.stages["closure"].routes()
        self.assertEqual(closure.get(ECR), ["human-granular-validation", "n8n-application"])
        self.assertEqual(closure.get(LEC), ["n8n-produce"])

    def test_anciens_stages_retires(self) -> None:
        self.assertNotIn("n8n-branch", self.stages)
        self.assertNotIn("n8n-absolute-rule", self.stages)

    def test_aucun_stage_ne_porte_le_scope_n8n_seul(self) -> None:
        for slug, st in self.stages.items():
            with self.subTest(stage=slug):
                self.assertNotIn("n8n", st.scopes() or [])

    def test_aucune_tolerance_pour_n8n_branch(self) -> None:
        tolerated = stage_lint._config(REPO, "homelab", "tolerated") or []
        self.assertFalse([t for t in tolerated if t.get("stage") == "n8n-branch"])


if __name__ == "__main__":
    unittest.main()
