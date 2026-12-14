"""Tests de stage_lint.py sur le flux Home Assistant (ADR-0109) : scopes `home-assistant-ecriture` / `home-assistant-lecture`, voies, stages Home Assistant."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import stage_lint  # noqa: E402
from test_stage_lint_scopes import ScopesCase, stage  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
HOMELAB = REPO / "homelab"
ECR, LEC = "home-assistant-ecriture", "home-assistant-lecture"
BOTH = [ECR, LEC]

CONFIG = {
    "route_scopes": {"standard": ["stack-update"], ECR: [ECR], LEC: [LEC]},
    "gate_ceilings": {"ideation": "light", "cadrage": "granular", "production": "granular",
                      "validation": "explicit", "deploiement": "none"},
}


def produce(scopes=None, consumes=None, requires=None, routes=None) -> dict:
    """Fiche `home-assistant-produce`, avec ses valeurs par défaut modifiables."""
    return {"production/home-assistant-produce.md": stage(
        "home-assistant-produce", "production", scopes or BOTH, produces=["proposition_home_assistant"],
        consumes=consumes or [("documentation_home_assistant", True), ("cadrage_home_assistant", False, [ECR]),
                              ("scope_propose", False, [LEC])],
        requires=requires or ["home-assistant-documentation"],
        routes=routes or {ECR: ["home-assistant-proposal"], LEC: ["scope-detection"]})}


def flux(**changes) -> dict:
    """Chaîne Home Assistant minimale : documentation → cadrage → production → validation → application → clôture."""
    files = {
        "initialisation/observe.md": stage("observe", "initialisation", BOTH, produces=["fait"]),
        "ideation/scope-detection.md": stage(
            "scope-detection", "ideation", BOTH, produces=["scope_propose"],
            consumes=[("fait", True)], requires=["observe"]),
        "ideation/home-assistant-documentation.md": stage(
            "home-assistant-documentation", "ideation", BOTH, produces=["documentation_home_assistant"],
            consumes=[("fait", True)], requires=["observe"]),
        "cadrage/home-assistant-proposal.md": stage(
            "home-assistant-proposal", "cadrage", [ECR], gate="granular", produces=["cadrage_home_assistant"],
            consumes=[("documentation_home_assistant", True)], requires=["home-assistant-documentation"]),
        "production/quality-control.md": stage(
            "quality-control", "production", ["stack-update"], gate="granular", produces=["qa_go"]),
        "validation/human-granular-validation.md": stage(
            "human-granular-validation", "validation", ["stack-update", ECR], gate="explicit",
            produces=["autorisation_appels_home_assistant"],
            consumes=[("qa_go", False, ["standard"]), ("proposition_home_assistant", False, [ECR])],
            routes={"standard": ["quality-control"], ECR: ["home-assistant-produce"]}),
        "deploiement/home-assistant-application.md": stage(
            "home-assistant-application", "deploiement", [ECR], produces=["modification_home_assistant_appliquee"],
            consumes=[("autorisation_appels_home_assistant", True), ("proposition_home_assistant", True)],
            requires=["home-assistant-produce", "human-granular-validation"]),
        "deploiement/closure.md": stage(
            "closure", "deploiement", BOTH,
            consumes=[("autorisation_appels_home_assistant", False, [ECR]),
                      ("modification_home_assistant_appliquee", False, [ECR]),
                      ("proposition_home_assistant", False, [LEC])],
            routes={ECR: ["human-granular-validation", "home-assistant-application"],
                    LEC: ["home-assistant-produce"]}),
    }
    files.update(produce())
    files.update(changes)
    return files


class FluxHomeAssistantSyntheticTest(ScopesCase):
    def test_flux_conforme(self) -> None:
        self.assertEqual(self.run_lint(flux(), CONFIG), [])

    def test_voie_ecriture_inactive_sous_lecture_signalee(self) -> None:
        files = flux(**produce(scopes=[ECR]))
        found = self.of(self.run_lint(files, CONFIG), "voie-scope")
        self.assertEqual(len(found), 1)
        self.assertIn(f"voie « {LEC} » : « {LEC} » absent de `scopes`", found[0].message)

    def test_stage_de_voie_ecriture_inactif_sous_lecture(self) -> None:
        files = flux(**produce(routes={ECR: ["home-assistant-proposal"], LEC: ["home-assistant-proposal"]}))
        found = self.of(self.run_lint(files, CONFIG), "scope-prerequis")
        self.assertTrue(any(f"voie « {LEC} » : « home-assistant-proposal » inactif sous « {LEC} »" in d.message
                            for d in found))

    def test_artefact_obligatoire_sans_producteur_sous_lecture(self) -> None:
        files = flux(**produce(consumes=[("documentation_home_assistant", True), ("cadrage_home_assistant", True)],
                               requires=["home-assistant-documentation", "home-assistant-proposal"], routes={}))
        found = self.of(self.run_lint(files, CONFIG), "scope-prerequis")
        self.assertTrue(any("`cadrage_home_assistant` obligatoire sans producteur actif" in d.message
                            and f"« {LEC} »" in d.message for d in found))

    def test_application_au_dessus_du_plafond_du_deploiement(self) -> None:
        files = flux(**{"deploiement/home-assistant-application.md": stage(
            "home-assistant-application", "deploiement", [ECR], gate="explicit",
            produces=["modification_home_assistant_appliquee"],
            consumes=[("autorisation_appels_home_assistant", True), ("proposition_home_assistant", True)],
            requires=["home-assistant-produce", "human-granular-validation"])})
        found = self.of(self.run_lint(files, CONFIG), "gate-plafond")
        self.assertEqual([Path(d.file).stem for d in found], ["home-assistant-application"])


class FluxHomeAssistantDepotTest(unittest.TestCase):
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
        self.assertFalse((scopes / "home-assistant.md").exists())

    def test_voies_home_assistant_declarees(self) -> None:
        routes = stage_lint._config_map(REPO, "homelab", "route_scopes")
        self.assertEqual(routes.get(ECR), [ECR])
        self.assertEqual(routes.get(LEC), [LEC])
        self.assertEqual(routes.get("home-assistant"), BOTH)

    def test_stages_home_assistant_et_scopes(self) -> None:
        expected = {
            "home-assistant-documentation": BOTH,
            "home-assistant-proposal": [ECR],
            "home-assistant-produce": BOTH,
            "home-assistant-application": [ECR],
        }
        for slug, scopes in expected.items():
            with self.subTest(stage=slug):
                self.assertIn(slug, self.stages)
                self.assertEqual(self.stages[slug].scopes(), scopes)

    def test_phases_des_stages_home_assistant(self) -> None:
        phases = {"home-assistant-documentation": "ideation", "home-assistant-proposal": "cadrage",
                  "home-assistant-produce": "production", "home-assistant-application": "deploiement"}
        for slug, phase in phases.items():
            with self.subTest(stage=slug):
                self.assertEqual(self.stages[slug].phase, phase)

    def test_voies_de_production_et_de_cloture(self) -> None:
        self.assertEqual(self.stages["home-assistant-produce"].routes(),
                         {ECR: ["home-assistant-proposal"], LEC: ["scope-detection"]})
        closure = self.stages["closure"].routes()
        self.assertEqual(closure.get(ECR), ["human-granular-validation", "home-assistant-application"])
        self.assertEqual(closure.get(LEC), ["home-assistant-produce"])

    def test_voie_de_validation_home_assistant(self) -> None:
        validation = self.stages["human-granular-validation"].routes()
        self.assertEqual(validation.get(ECR), ["home-assistant-produce"])

    def test_ancien_stage_retire(self) -> None:
        self.assertNotIn("home-assistant-branch", self.stages)

    def test_aucun_stage_ne_porte_le_scope_home_assistant_seul(self) -> None:
        for slug, st in self.stages.items():
            with self.subTest(stage=slug):
                self.assertNotIn("home-assistant", st.scopes() or [])

    def test_aucune_tolerance_pour_home_assistant_branch(self) -> None:
        tolerated = stage_lint._config(REPO, "homelab", "tolerated") or []
        self.assertFalse([t for t in tolerated if t.get("stage") == "home-assistant-branch"])


if __name__ == "__main__":
    unittest.main()
