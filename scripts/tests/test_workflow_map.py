"""Tests de workflow_map.py : `python3 -m unittest discover -s scripts/tests`."""

from __future__ import annotations

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import workflow_map  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
WF = "demo"
MAX_LINES = 150

AGENT = '---\nname: {name}\ndisplay_name: "{display}"\ndescription: x\ntier: {tier}\n---\n\nCorps\n'

GATES = """# Gates
```yaml
boundaries:
  - id: p0-p1
    frontiere: "Phase 0 → Phase 1"
    artefacts_requis:
      - fait   # commentaire
      - perimetre
    checks: [artefacts-presents, liaison-tracabilite]
  - id: p1-fin
    frontiere: "Phase 1 → Fin"
    artefacts_requis:
      - contrat
    checks: [artefacts-presents]
```
"""


def stage(slug, phase, *, requires=(), consumes=(), produces=(), lead="Chef", support="", gate="none",
          scopes=None, extra="") -> str:
    cons = ", ".join("{artifact: %s, required: %s}" % (a, str(r).lower()) for a, r in consumes)
    lines = [f"slug: {slug}", f"phase: {phase}", "execution: ALWAYS", "mode: inline", f"lead_agent: {lead}"]
    if support:
        lines.append(f"support_agents: [{support}]")
    lines += [f"human_gate: {gate}", f"produces: [{', '.join(produces)}]", f"consumes: [{cons}]",
              f"requires_stage: [{', '.join(requires)}]", "sensors: [s1]"]
    if scopes is not None:
        lines.append(f"scopes: [{', '.join(scopes)}]")
    return "---\n" + "\n".join(lines) + f"\n{extra}---\n\n# {slug}\n"


class MapCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.put("common/protocols/stage-definition.md", "```yaml\nphase: <init|prod>\n```\n")
        self.put("common/stages/init/observe.md", stage("observe", "init", produces=["fait"]))
        self.put("common/stages/prod/build.md", stage(
            "build", "prod", requires=["observe"], consumes=[("fait", True)], produces=["contrat"],
            support="Aide, Ghost", gate="granular", scopes=["a", "b"]))
        self.put("common/stages/prod/check.md", stage(
            "check", "prod", requires=["build"], consumes=[("contrat", False)], scopes=["a"]))
        self.put("agents/chef-agent.md", AGENT.format(name="chef-agent", display="Chef", tier="judgment"))
        self.put("agents/aide-agent.md", AGENT.format(name="aide-agent", display="Aide", tier="balanced"))
        self.put("scopes/README.md", "# Scopes\n")
        for sc in ("a", "b", "c"):
            self.put(f"scopes/{sc}.md", f"# {sc}\n")
        self.put("sensors/gates.md", GATES)

    def put(self, rel: str, text: str, wf: str = WF) -> None:
        path = self.root / wf / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_map(self, wf: str = WF):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = workflow_map.main([wf, "--root", str(self.root)])
        return code, out.getvalue(), err.getvalue()

    def text(self) -> str:
        code, out, _ = self.run_map()
        self.assertEqual(code, 0)
        return out


class AgentsCommunsCase(MapCase):
    def setUp(self) -> None:
        super().setUp()
        self.put("agents/archiviste-agent.md", AGENT.format(name="archiviste-agent", display="Archiviste", tier="templated"),
                 wf="common")
        self.put("agents/oublie-agent.md", AGENT.format(name="oublie-agent", display="Oublié", tier="templated"), wf="common")
        self.put("common/stages/prod/check.md", stage("check", "prod", requires=["build"], support="Archiviste, Aide"))

    def test_tier_des_agents_communs_sans_point_d_interrogation(self) -> None:
        out = self.text()
        self.assertIn("support: Archiviste (templated), Aide (balanced)", out)
        self.assertNotIn("Archiviste (?)", out)

    def test_agent_commun_liste_seulement_s_il_est_cite(self) -> None:
        agents = self.text().split("## Agents")[1].split("##")[0]
        self.assertIn("Archiviste (templated) x0", agents)
        self.assertNotIn("Oublié", agents)


class InterventionsCase(MapCase):
    def section(self) -> list:
        out = self.text()
        self.assertIn("## Interventions humaines", out)
        return out.split("## Interventions humaines")[1].split("\n\n")[0].splitlines()[1:]

    def test_decompte_par_scope(self) -> None:
        # `build` : granular sous a et b ; `check` : aucun gate.
        self.assertEqual(self.section(), ["- a : 1 (granular 1)", "- b : 1 (granular 1)", "- c : 0 (aucune)"])

    def test_stage_conditionnel_signale(self) -> None:
        extra = "condition: \"Si besoin\"\n"
        self.put("common/stages/prod/check.md", stage("check", "prod", requires=["build"], gate="explicit", scopes=["a"],
                                                        extra=extra).replace("execution: ALWAYS", "execution: CONDITIONAL"))
        self.assertEqual(self.section()[0], "- a : 2 (granular 1, explicit 1), dont 1 conditionnel(s) : check")
        self.assertEqual(self.section()[1], "- b : 1 (granular 1)")

    def test_ordre_des_niveaux(self) -> None:
        self.put("common/stages/init/observe.md", stage("observe", "init", produces=["fait"], gate="light"))
        self.assertEqual(self.section()[0], "- a : 2 (light 1, granular 1)")

    def test_gate_par_scope_none_retire_le_gate(self) -> None:
        self.put("common/stages/prod/build.md", stage(
            "build", "prod", requires=["observe"], consumes=[("fait", True)], produces=["contrat"], support="Aide, Ghost",
            gate="granular", scopes=["a", "b"], extra="gate_par_scope: {b: none}\n"))
        self.assertEqual(self.section(), ["- a : 1 (granular 1)", "- b : 0 (aucune)", "- c : 0 (aucune)"])
        self.assertIn("gate=granular (b: none)", self.text())

    def test_gate_par_scope_conditional_compte_comme_conditionnel(self) -> None:
        self.put("common/stages/prod/build.md", stage(
            "build", "prod", requires=["observe"], consumes=[("fait", True)], produces=["contrat"], support="Aide, Ghost",
            gate="granular", scopes=["a", "b"], extra="gate_par_scope: {b: conditional}\n"))
        self.assertEqual(self.section(), ["- a : 1 (granular 1)", "- b : 1 (granular 1), dont 1 conditionnel(s) : build",
                                          "- c : 0 (aucune)"])

    def test_section_omise_sans_scopes(self) -> None:
        (self.root / WF / "scopes" / "a.md").unlink()
        (self.root / WF / "scopes" / "b.md").unlink()
        (self.root / WF / "scopes" / "c.md").unlink()
        self.assertNotIn("Interventions humaines", self.text())


class StructureCase(MapCase):
    def test_phases_et_ordre_des_stages(self) -> None:
        out = self.text()
        self.assertIn("Phases : init > prod", out)
        self.assertLess(out.index("[init]"), out.index("[prod]"))
        self.assertLess(out.index("- build"), out.index("- check"))

    def test_dependances_et_artefacts(self) -> None:
        out = self.text()
        self.assertIn("<- observe | consomme: fait! | produit: contrat", out)
        self.assertIn("consomme: contrat | scopes: a", out)  # non obligatoire : sans `!`

    def test_agents_et_tier(self) -> None:
        out = self.text()
        self.assertIn("lead: Chef (judgment)", out)
        self.assertIn("support: Aide (balanced), Ghost (?)", out)
        self.assertIn("Chef (judgment) x3", out)

    def test_scopes_declares_et_inverses(self) -> None:
        out = self.text()
        self.assertIn("scopes: hors c", out.split("- build")[1].split("- check")[0])
        self.assertIn("scopes: a", out.split("- check")[1].split("##")[0])
        self.assertIn("a x3, b x2, c x1", out)

    def test_gates(self) -> None:
        out = self.text()
        self.assertIn("- p0-p1 | 2 artefacts requis | checks: artefacts-presents, liaison-tracabilite", out)
        self.assertIn("- p1-fin | 1 artefacts requis | checks: artefacts-presents", out)

    def test_sensors(self) -> None:
        self.assertIn("s1 x3", self.text())

    def test_support_avec_apostrophe_est_separe(self) -> None:
        self.put("common/stages/prod/check.md", stage(
            "check", "prod", requires=["build"], support="Experte d'archivage, Aide"))
        self.assertIn("support: Experte d'archivage (?), Aide (balanced)", self.text())

    def test_stage_conditionnel_et_revieur(self) -> None:
        extra = "reviewer: Aide\nreview_class: advisory\nexecution: CONDITIONAL\ncondition: \"Si besoin\"\n"
        self.put("common/stages/prod/check.md", stage("check", "prod", requires=["build"], extra=extra)
                 .replace("execution: ALWAYS\n", ""))
        out = self.text()
        self.assertIn("CONDITIONAL (Si besoin) inline", out)
        self.assertIn("rev: Aide (advisory)", out)

    def test_fiche_illisible_est_signalee(self) -> None:
        self.put("common/stages/prod/check.md", "pas de front-matter\n")
        self.assertIn("fiche illisible", self.text())

    def test_stage_hors_phases_declarees_est_ajoute(self) -> None:
        self.put("common/stages/extra/z.md", stage("z", "extra"))
        out = self.text()
        self.assertIn("Phases : init > prod > extra", out)
        self.assertIn("[extra]", out)

    def test_voies_et_required_on(self) -> None:
        self.put("common/stages/prod/check.md", stage("check", "prod", requires=["build"]).replace(
            "sensors:", "requires_stage_any_of: {x: [build], y: [observe]}\nsensors:", 1))
        self.assertIn("voie x: build | voie y: observe", self.text())


class CloisonnementCase(MapCase):
    def test_une_carte_par_workflow_sans_lien(self) -> None:
        self.put("common/protocols/stage-definition.md", "```yaml\nphase: <init>\n```\n", wf="autre")
        self.put("common/stages/init/secret.md", stage("secret", "init"), wf="autre")
        out = self.text()
        self.assertNotIn("secret", out)
        self.assertNotIn("autre", out)

    def test_workflow_inconnu(self) -> None:
        code, out, err = self.run_map("absent")
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("workflow inconnu", err)
        self.assertIn(WF, err)

    def test_rien_n_est_stocke(self) -> None:
        before = sorted(p.relative_to(self.root).as_posix() for p in self.root.rglob("*"))
        self.text()
        after = sorted(p.relative_to(self.root).as_posix() for p in self.root.rglob("*"))
        self.assertEqual(before, after)

    def test_sortie_deterministe(self) -> None:
        self.assertEqual(self.text(), self.text())

    def test_aide_precise_que_l_intention_vient_des_adr(self) -> None:
        self.assertIn("intention", workflow_map.__doc__)
        self.assertIn("ADR", workflow_map.__doc__)
        self.assertIn("l'intention vient des ADR actives", self.text())


class DepotCase(unittest.TestCase):
    """Cartes des workflows réels : compactes et sans dérive de format."""

    def map_of(self, wf: str) -> str:
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(workflow_map.main([wf, "--root", str(REPO)]), 0)
        return out.getvalue()

    def test_cartes_compactes(self) -> None:
        for wf in ("core", "homelab", "matching-cv-ao"):
            with self.subTest(wf=wf):
                text = self.map_of(wf)
                self.assertLessEqual(len(text.splitlines()), MAX_LINES)
                self.assertIn(f"# Carte {wf} :", text)
                self.assertNotIn("fiche illisible", text)

    def test_un_workflow_ne_cite_pas_les_autres(self) -> None:
        self.assertNotIn("homelab", self.map_of("matching-cv-ao").lower().replace("# carte", ""))

    def test_tous_les_stages_sont_listes(self) -> None:
        for wf in ("core", "homelab", "matching-cv-ao"):
            with self.subTest(wf=wf):
                text = self.map_of(wf)
                for path in (REPO / wf / "common" / "stages").glob("*/*.md"):
                    self.assertIn(f"- {path.stem} |", text)


if __name__ == "__main__":
    unittest.main()
