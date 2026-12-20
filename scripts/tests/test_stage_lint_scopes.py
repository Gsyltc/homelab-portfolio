"""Tests des règles de scopes, voies, plafond de gate et miroir `Imports` de stage_lint.py."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import stage_lint  # noqa: E402
from test_stage_lint import BASE, LintCase, WF, card  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
ALL = ["s1", "s2"]


def scoped(text: str, scopes: list) -> str:
    """Ajoute la ligne `scopes:` au front-matter d'une fiche produite par `card`."""
    return text.replace("\nsensors:", f"\nscopes: [{', '.join(scopes)}]\nsensors:", 1)


def stage(slug, phase, scopes, **kw) -> str:
    return scoped(card(slug, phase, **kw), scopes)


def chain(**changes) -> dict:
    """BASE où chaque fiche porte les scopes `s1`, `s2`."""
    files = {k: scoped(v, ALL) for k, v in BASE.items()}
    files.update(changes)
    return files


class ScopesCase(LintCase):
    def run_lint(self, files: dict, config: dict | None = None) -> list:
        self.write(files)
        if config is not None:
            self.put(WF, "common/stage-lint.json", json.dumps({"observer_phase": "initialisation", **config}))
        _, devs, unavailable = stage_lint.lint(self.root)
        self.assertEqual(unavailable, [])
        return devs

    def of(self, devs: list, rule: str) -> list:
        return [d for d in devs if d.rule == rule]


class ScopePrerequisTest(ScopesCase):
    def test_conforme(self) -> None:
        self.assertEqual(self.run_lint(chain()), [])

    def test_prerequis_inactif_sous_un_scope(self) -> None:
        devs = self.run_lint(chain(**{"ideation/decide.md": stage(
            "decide", "ideation", ALL, gate="light", produces=["perimetre"], consumes=[("fait", True)],
            requires=["observe"]), "initialisation/observe.md": stage(
            "observe", "initialisation", ["s1"], produces=["fait"])}))
        found = self.of(devs, "scope-prerequis")
        self.assertTrue(found)
        self.assertTrue(all("« s2 »" in d.message and "ajouter" in d.message for d in found))
        self.assertTrue(any("« observe » requis mais inactif" in d.message for d in found))

    def test_artefact_obligatoire_sans_producteur_actif(self) -> None:
        devs = self.run_lint(chain(**{"initialisation/observe.md": stage(
            "observe", "initialisation", ["s1"], produces=["fait"])}))
        self.assertTrue(any("`fait` obligatoire sans producteur actif sous « s2 »" in d.message
                            for d in self.of(devs, "scope-prerequis")))

    def test_artefact_facultatif_toleré(self) -> None:
        files = chain(**{"ideation/decide.md": stage(
            "decide", "ideation", ALL, gate="light", produces=["perimetre"], consumes=[("fait", False)],
            requires=["observe"]), "initialisation/observe.md": stage(
            "observe", "initialisation", ["s1"], produces=["fait"])})
        devs = self.run_lint(files)
        self.assertFalse([d for d in self.of(devs, "scope-prerequis") if "obligatoire" in d.message])

    def test_stage_sans_scopes_est_ignore(self) -> None:
        self.assertEqual(self.run_lint(dict(BASE)), [])

    def test_prerequis_de_voie_inactif_sous_le_scope_de_la_voie(self) -> None:
        files = chain(**{
            "production/route-a.md": stage("route-a", "production", ["s1"], gate="granular",
                                           produces=["art_a"], consumes=[("contrat", True)], requires=["params"]),
            "production/route-b.md": stage("route-b", "production", ["s1"], gate="granular",
                                           produces=["art_b"], consumes=[("contrat", True)], requires=["params"]),
            "validation/merge.md": stage(
                "merge", "validation", ALL, gate="explicit",
                consumes=[("art_a", True, ["a"]), ("art_b", False, ["b"])], routes={"a": ["route-a"], "b": ["route-b"]}),
        })
        files["validation/merge.md"] = files["validation/merge.md"].replace("required: true, required_on", "required: false, required_on")
        devs = self.run_lint(files, {"route_scopes": {"a": ["s1"], "b": ["s2"]}})
        found = [d for d in self.of(devs, "scope-prerequis") if "voie « b »" in d.message]
        self.assertEqual(len(found), 1)
        self.assertIn("« route-b » inactif sous « s2 »", found[0].message)


class VoieScopeTest(ScopesCase):
    def merge(self, scopes: list) -> dict:
        def route(slug, art):
            return stage(slug, "production", ALL, gate="granular", produces=[art], consumes=[("contrat", True)],
                         requires=["params"])
        return chain(**{
            "production/route-a.md": route("route-a", "art_a"),
            "production/route-b.md": route("route-b", "art_b"),
            "validation/merge.md": stage(
                "merge", "validation", scopes, gate="explicit",
                consumes=[("art_a", False, ["a"]), ("art_b", False, ["b"])], routes={"a": ["route-a"], "b": ["route-b"]}),
        })

    def test_conforme(self) -> None:
        devs = self.run_lint(self.merge(ALL), {"route_scopes": {"a": ["s1"], "b": ["s2"]}})
        self.assertEqual(devs, [])

    def test_scope_de_voie_absent_des_scopes(self) -> None:
        devs = self.run_lint(self.merge(["s1"]), {"route_scopes": {"a": ["s1"], "b": ["s2"]}})
        found = self.of(devs, "voie-scope")
        self.assertEqual(len(found), 1)
        self.assertIn("voie « b » : « s2 » absent de `scopes`", found[0].message)
        self.assertIn("ajouter", found[0].message)

    def test_sans_configuration_la_regle_est_inactive(self) -> None:
        self.assertEqual(self.of(self.run_lint(self.merge(["s1"])), "voie-scope"), [])


class VoieArtefactTest(ScopesCase):
    def files(self, consumes: list) -> dict:
        def route(slug, art):
            return stage(slug, "production", ALL, gate="granular", produces=[art], consumes=[("contrat", True)],
                         requires=["params"])
        return chain(**{
            "production/route-a.md": route("route-a", "art_a"),
            "production/route-b.md": route("route-b", "art_b"),
            "validation/merge.md": stage("merge", "validation", ALL, gate="explicit", consumes=consumes,
                                         routes={"a": ["route-a"], "b": ["route-b"]}),
        })

    def test_conforme(self) -> None:
        devs = self.run_lint(self.files([("art_a", False, ["a"]), ("art_b", False, ["b"])]))
        self.assertEqual(self.of(devs, "voie-artefact"), [])

    def test_voie_sans_artefact_obligatoire(self) -> None:
        devs = self.run_lint(self.files([("art_a", False, ["a"]), ("art_b", False)]))
        found = self.of(devs, "voie-artefact")
        self.assertEqual(len(found), 1)
        self.assertIn("voie « b »", found[0].message)
        self.assertIn("ajouter « b » au `required_on`", found[0].message)


class GatePlafondTest(ScopesCase):
    CEILINGS = {"gate_ceilings": {"initialisation": "none", "ideation": "light", "cadrage": "granular",
                                  "production": "granular", "validation": "explicit", "deploiement": "none"}}

    def test_conforme(self) -> None:
        self.assertEqual(self.run_lint(dict(BASE), self.CEILINGS), [])

    def test_gate_au_dessus_du_plafond(self) -> None:
        devs = self.run_lint({**BASE, "production/build.md": card(
            "build", "production", gate="explicit", produces=["livrable"], consumes=[("contrat", True)],
            requires=["params"])}, self.CEILINGS)
        found = self.of(devs, "gate-plafond")
        self.assertEqual(len(found), 1)
        self.assertIn("« explicit » au-dessus du plafond « granular »", found[0].message)
        self.assertIn("abaisser", found[0].message)

    def test_exception_declaree(self) -> None:
        config = {**self.CEILINGS, "gate_exceptions": {"build": "explicit"}}
        devs = self.run_lint({**BASE, "production/build.md": card(
            "build", "production", gate="explicit", produces=["livrable"], consumes=[("contrat", True)],
            requires=["params"])}, config)
        self.assertEqual(self.of(devs, "gate-plafond"), [])

    def test_sans_configuration_la_regle_est_inactive(self) -> None:
        devs = self.run_lint({**BASE, "production/build.md": card(
            "build", "production", gate="explicit", produces=["livrable"], consumes=[("contrat", True)],
            requires=["params"])})
        self.assertEqual(self.of(devs, "gate-plafond"), [])


class GateParScopeTest(ScopesCase):
    def card_with(self, line: str, gate: str = "granular", scopes: list | None = None) -> str:
        text = card("build", "production", gate=gate, produces=["livrable"], consumes=[("contrat", True)],
                    requires=["params"])
        text = text.replace("\nsensors:", f"\n{line}\nsensors:", 1)
        return scoped(text, scopes) if scopes is not None else text

    def frontmatter(self, line: str, **kw) -> list:
        devs = self.run_lint({**BASE, "production/build.md": self.card_with(line, **kw)})
        return [d for d in self.of(devs, "frontmatter") if "gate_par_scope" in d.message]

    def test_conforme(self) -> None:
        self.assertEqual(self.frontmatter("gate_par_scope: {s1: none, s2: conditional}", scopes=ALL), [])

    def test_valeur_inconnue(self) -> None:
        found = self.frontmatter("gate_par_scope: {s1: maybe}", scopes=ALL)
        self.assertEqual(len(found), 1)
        self.assertIn("valeur « maybe »", found[0].message)

    def test_scope_non_declare(self) -> None:
        found = self.frontmatter("gate_par_scope: {s3: none}", scopes=ALL)
        self.assertEqual(len(found), 1)
        self.assertIn("scope `s3` absent de `scopes`", found[0].message)

    def test_sans_objet_si_gate_none(self) -> None:
        found = self.frontmatter("gate_par_scope: {s1: none}", gate="none", scopes=ALL)
        self.assertEqual(len(found), 1)
        self.assertIn("`human_gate` vaut `none`", found[0].message)

    def test_mapping_attendu(self) -> None:
        found = self.frontmatter("gate_par_scope: [s1]", scopes=ALL)
        self.assertEqual(len(found), 1)
        self.assertIn("mapping non vide", found[0].message)

    def test_champ_absent_aucun_ecart(self) -> None:
        self.assertEqual(self.frontmatter("", scopes=ALL), [])


class ImportsMiroirTest(ScopesCase):
    def observe(self, sensors: list, body: str) -> dict:
        return {**BASE, "initialisation/observe.md": card(
            "observe", "initialisation", produces=["fait"], sensors=sensors, sensors_body=body)}

    def test_conforme(self) -> None:
        devs = self.run_lint(self.observe(["alpha", "beta"], "Imports: `alpha` (Step 1), `beta` (Step 2)."))
        self.assertEqual(self.of(devs, "imports-miroir"), [])

    def test_sensor_declare_absent_de_imports(self) -> None:
        devs = self.run_lint(self.observe(["alpha", "beta"], "Imports: `alpha`."))
        found = self.of(devs, "imports-miroir")
        self.assertEqual(len(found), 1)
        self.assertIn("`beta` dans `sensors:` absent de `Imports:` : ajouter", found[0].message)

    def test_import_absent_de_sensors(self) -> None:
        devs = self.run_lint(self.observe(["alpha"], "Imports: `alpha`, `alpha`."))
        self.assertEqual(self.of(devs, "imports-miroir"), [])
        self.write(self.observe(["alpha"], "Imports: `alpha`, `beta`."))
        self.put(WF, "sensors/sensors/beta.md", "# Sensor `beta`\n")
        self.put(WF, "sensors/sensors/alpha.md", "# Sensor `alpha`\n")
        found = self.of(stage_lint.lint(self.root)[1], "imports-miroir")
        self.assertEqual(len(found), 1)
        self.assertIn("`beta` dans `Imports:` absent de `sensors:` : supprimer", found[0].message)

    def test_ligne_imports_absente(self) -> None:
        devs = self.run_lint(self.observe(["alpha"], "Outputs: journal."))
        found = self.of(devs, "imports-miroir")
        self.assertEqual(len(found), 1)
        self.assertIn("ligne `Imports:` absente", found[0].message)

    def test_imports_none_sans_sensor(self) -> None:
        self.assertEqual(self.of(self.run_lint(dict(BASE)), "imports-miroir"), [])


class ToleranceTest(ScopesCase):
    CONFIG = {"gate_ceilings": {"production": "granular"}}

    def over(self) -> dict:
        return {**BASE, "production/build.md": card(
            "build", "production", gate="explicit", produces=["livrable"], consumes=[("contrat", True)],
            requires=["params"])}

    def test_ecart_toleré_retire_de_la_liste(self) -> None:
        config = {**self.CONFIG, "tolerated": [{"rule": "gate-plafond", "stage": "build", "reason": "décision en attente"}]}
        self.assertEqual(self.run_lint(self.over(), config), [])

    def test_entree_sans_ecart_est_signalee(self) -> None:
        config = {**self.CONFIG, "tolerated": [{"rule": "gate-plafond", "stage": "build", "reason": "décision en attente"}]}
        devs = self.run_lint(dict(BASE), config)
        self.assertEqual({d.rule for d in devs}, {"tolerance"})
        self.assertIn("supprimer l'entrée", devs[0].message)

    def test_entree_mal_formee_ne_masque_rien(self) -> None:
        config = {**self.CONFIG, "tolerated": [{"rule": "gate-plafond", "stage": "build"}]}
        devs = self.run_lint(self.over(), config)
        self.assertEqual({d.rule for d in devs}, {"gate-plafond", "tolerance"})


class RevueRegressionTest(ScopesCase):
    """Écarts F-02, F-03, F-04, F-06, F-07 de `main` au 2026-12-13 (commit 4f554f6), reconstitués en fiches minimales."""

    CONFIG = {
        "route_scopes": {"standard": ["stack-update"], "version": ["service-version-update"]},
        "gate_ceilings": {"production": "granular", "validation": "explicit", "deploiement": "none"},
    }

    @classmethod
    def files(cls) -> dict:
        return {
            "validation/human-granular-validation.md": stage(
                "human-granular-validation", "validation", ["stack-update", "n8n-ecriture"], gate="explicit",
                consumes=[("controle_qualite_central_go", True)], produces=["validation_humaine_explicite"],
                requires=["central-quality-control"]),
            "production/central-quality-control.md": stage(
                "central-quality-control", "production", ["stack-update"], gate="granular",
                produces=["controle_qualite_central_go"]),
            "ideation/intent-scope-approval.md": stage(
                "intent-scope-approval", "ideation", ["stack-update"], gate="light",
                produces=["intention_perimetre_approuves"]),
            "production/ha-branche-test.md": stage(
                "ha-branche-test", "production", ["home-assistant-ecriture", "home-assistant-lecture"], gate="explicit",
                consumes=[("intention_perimetre_approuves", True)], requires=["intent-scope-approval"]),
            "production/n8n-gate-explicite.md": stage("n8n-gate-explicite", "production", ["n8n-ecriture"], gate="explicit"),
            "deploiement/file-deposit.md": stage("file-deposit", "deploiement", ["stack-update"]),
            "deploiement/version-update-application.md": stage(
                "version-update-application", "deploiement", ["service-version-update"]),
            "deploiement/kestra-deployment.md": stage(
                "kestra-deployment", "deploiement", ["stack-update", "service-version-update"],
                consumes=[("validation_humaine_explicite", True)], requires=["human-granular-validation"]),
            "deploiement/closure.md": stage(
                "closure", "deploiement", ["stack-update"], sensors=["vault-placeholder-absent"],
                routes={"standard": ["file-deposit"], "version": ["version-update-application"]}),
        }

    def setUp(self) -> None:
        super().setUp()
        self.devs = self.run_lint(self.files(), self.CONFIG)

    def hits(self, rule: str, slug: str) -> list:
        return [d for d in self.devs if d.rule == rule and Path(d.file).stem == slug]

    def test_f02_closure_voie_version_hors_scopes(self) -> None:
        self.assertTrue(any("« version »" in d.message and "service-version-update" in d.message
                            for d in self.hits("voie-scope", "closure")))

    def test_f03_kestra_prerequis_commun_inactif_sous_version(self) -> None:
        self.assertTrue(any("« human-granular-validation »" in d.message and "service-version-update" in d.message
                            for d in self.hits("scope-prerequis", "kestra-deployment")))

    def test_f04_branche_home_assistant_prerequis_inactif(self) -> None:
        found = self.hits("scope-prerequis", "ha-branche-test")
        self.assertTrue(any("intent-scope-approval" in d.message for d in found))
        self.assertTrue(any("`intention_perimetre_approuves`" in d.message for d in found))

    def test_f06_validation_prerequis_inactifs_sous_n8n(self) -> None:
        found = self.hits("scope-prerequis", "human-granular-validation")
        self.assertTrue(any("central-quality-control" in d.message and "« n8n-ecriture »" in d.message for d in found))
        self.assertTrue(any("`controle_qualite_central_go`" in d.message for d in found))

    def test_f07_branches_gate_au_dessus_du_plafond(self) -> None:
        self.assertTrue(self.hits("gate-plafond", "n8n-gate-explicite"))
        self.assertTrue(self.hits("gate-plafond", "ha-branche-test"))

    def test_imports_et_voies_de_closure(self) -> None:
        self.assertTrue(self.hits("imports-miroir", "closure"))
        self.assertTrue(self.hits("voie-artefact", "closure"))


class DepotHomelabTest(unittest.TestCase):
    def test_homelab_sans_ecart(self) -> None:
        _, devs, unavailable = stage_lint.lint(REPO, ["homelab"])
        self.assertEqual(unavailable, [])
        self.assertEqual(devs, [])

    def test_aucun_stage_n_exige_un_artefact_produit_gate_pose(self) -> None:
        """N-01 : `intent-scope-approval` ne produit `intention_perimetre_approuves` que si le gate léger est posté."""
        stages, _, _ = stage_lint.lint(REPO, ["homelab"])
        gate_pose = {"intention_perimetre_approuves"}
        found = [(s.slug, art) for s in stages if s.slug != "intent-scope-approval"
                 for art, required in s.consumed() if required and art in gate_pose]
        self.assertEqual(found, [])

    def test_cadrages_home_assistant_et_n8n_ont_les_memes_entrees(self) -> None:
        stages, _, _ = stage_lint.lint(REPO, ["homelab"])
        by_slug = {s.slug: dict(s.consumed()) for s in stages}
        ha = {a: r for a, r in by_slug["home-assistant-proposal"].items() if a != "documentation_home_assistant"}
        n8n = {a: r for a, r in by_slug["n8n-proposal"].items() if a != "documentation_flux_n8n"}
        self.assertEqual(ha, n8n)


if __name__ == "__main__":
    unittest.main()
