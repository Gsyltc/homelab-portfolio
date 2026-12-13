"""Tests de stage_lint.py : `python3 -m unittest discover -s scripts/tests`."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import stage_lint  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
WF = "demo"
PHASES_LINE = "phase: <initialisation|ideation|cadrage|production|validation|deploiement>"

LEARN = "Journal des candidats-règles sur l'issue. Aucune remontée."


def card(slug, phase, *, gate="none", produces=(), consumes=(), requires=(), sensors=(), routes=None, summary=None,
         steps="### Step 1 — Observer\nTexte.\n", sensors_body="Imports: none.", learn=LEARN) -> str:
    """`consumes` : (artefact, obligatoire) ou (artefact, obligatoire, voies `required_on`)."""
    def entry(item) -> str:
        extra = f", required_on: [{', '.join(item[2])}]" if len(item) > 2 else ""
        return "{artifact: %s, required: %s%s}" % (item[0], str(item[1]).lower(), extra)

    cons = ", ".join(entry(i) for i in consumes)
    route_line = ""
    if routes is not None:
        route_line = "requires_stage_any_of: {%s}\n" % ", ".join(f"{k}: [{', '.join(v)}]" for k, v in routes.items())
    summary_line = f"summary_confirmation: {summary}\n" if summary else ""
    return (
        f"---\nslug: {slug}\nphase: {phase}\n{summary_line}human_gate: {gate}\n"
        f"produces: [{', '.join(produces)}]\nconsumes: [{cons}]\n"
        f"requires_stage: [{', '.join(requires)}]\n{route_line}sensors: [{', '.join(sensors)}]\n---\n\n"
        f"# {slug}\n\n## Steps\n\n{steps}\n## Sensors\n\n{sensors_body}\n\n## Learn\n\n{learn}\n"
    )


BASE = {
    "initialisation/observe.md": card("observe", "initialisation", produces=["fait"]),
    "ideation/decide.md": card("decide", "ideation", gate="light", produces=["perimetre"],
                               consumes=[("fait", True)], requires=["observe"]),
    "cadrage/params.md": card("params", "cadrage", gate="granular", produces=["contrat"],
                              consumes=[("perimetre", True)], requires=["decide"]),
    "production/build.md": card("build", "production", gate="granular", produces=["livrable"],
                                consumes=[("contrat", True)], requires=["params"]),
    "validation/close.md": card("close", "validation", gate="explicit", produces=["fin"],
                                consumes=[("livrable", True)], requires=["build"]),
}
# `fin` n'est consommé par personne : un stage terminal le consomme.
BASE["validation/archive.md"] = card("archive", "validation", gate="explicit",
                                     consumes=[("fin", True)], requires=["close"])


def route_files(*, routes=None, consumes=None, requires=()) -> dict:
    """Deux stages de voie (`route-a`, `route-b`) et un stage `merge` qui les consomme."""
    return {
        "production/route-a.md": card("route-a", "production", gate="granular", produces=["art_a"],
                                      consumes=[("contrat", True)], requires=["params"]),
        "production/route-b.md": card("route-b", "production", gate="granular", produces=["art_b"],
                                      consumes=[("contrat", True)], requires=["params"]),
        "validation/merge.md": card(
            "merge", "validation", gate="explicit",
            consumes=consumes if consumes is not None else [("art_a", False, ["a"]), ("art_b", False, ["b"])],
            requires=list(requires),
            routes=routes if routes is not None else {"a": ["route-a"], "b": ["route-b"]}),
    }


class LintCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def put(self, wf: str, rel: str, text: str) -> None:
        path = self.root / wf / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def write(self, files: dict, wf: str = WF, observer: str | None = "initialisation",
              deployment: str | None = "deploiement") -> None:
        for rel, text in files.items():
            self.put(wf, f"common/stages/{rel}", text)
        self.put(wf, "common/protocols/stage-definition.md", f"```yaml\n{PHASES_LINE}\n```\n")
        cfg = {k: v for k, v in (("observer_phase", observer), ("deployment_phase", deployment)) if v}
        if cfg:
            self.put(wf, "common/stage-lint.json", json.dumps(cfg))

    def lint(self, **changes) -> list:
        files = {**BASE, **changes}
        self.write({k: v for k, v in files.items() if v is not None})
        _, devs, unavailable = stage_lint.lint(self.root)
        self.assertEqual(unavailable, [])
        return devs

    def rules(self, devs) -> set:
        return {d.rule for d in devs}


class ConformeCase(LintCase):
    def test_cas_conforme(self) -> None:
        self.assertEqual(self.lint(), [])

    def test_aucun_workflow_est_indisponible(self) -> None:
        _, devs, unavailable = stage_lint.lint(self.root)
        self.assertEqual(devs, [])
        self.assertEqual(len(unavailable), 1)

    def test_phases_non_declarees_sont_indisponibles(self) -> None:
        self.write(BASE)
        (self.root / WF / "common" / "protocols" / "stage-definition.md").write_text("rien\n", encoding="utf-8")
        _, _, unavailable = stage_lint.lint(self.root)
        self.assertEqual(len(unavailable), 1)
        self.assertIn("phases", unavailable[0])


class RegleCase(LintCase):
    def test_consumes_sans_producteur(self) -> None:
        devs = self.lint(**{"ideation/decide.md": card(
            "decide", "ideation", gate="light", produces=["perimetre"],
            consumes=[("fait", True), ("lien", True)], requires=["observe"])})
        self.assertEqual(self.rules(devs), {"consumes-producteur"})
        self.assertIn("`lien`", devs[0].message)

    def test_consumes_obligatoire_produit_plus_tard(self) -> None:
        devs = self.lint(**{"initialisation/observe.md": card(
            "observe", "initialisation", produces=["fait"], consumes=[("perimetre", True)],
            requires=["decide"])})
        self.assertIn("consumes-producteur", self.rules(devs))
        self.assertTrue(any("plus tard" in d.message for d in devs))

    def test_producteur_de_meme_phase_en_amont_est_accepte(self) -> None:
        devs = self.lint(**{
            "ideation/pre.md": card("pre", "ideation", produces=["cadre"], consumes=[("fait", True)],
                                    requires=["observe"]),
            "ideation/decide.md": card("decide", "ideation", gate="light", produces=["perimetre"],
                                       consumes=[("fait", True), ("cadre", True)], requires=["observe", "pre"]),
        })
        self.assertEqual(devs, [])

    def test_consumes_sans_requires_stage(self) -> None:
        devs = self.lint(**{"cadrage/params.md": card(
            "params", "cadrage", gate="granular", produces=["contrat"], consumes=[("perimetre", True)])})
        self.assertEqual(self.rules(devs), {"consumes-requires"})

    def test_requires_sans_artefact_consomme(self) -> None:
        devs = self.lint(**{"ideation/decide.md": card(
            "decide", "ideation", gate="light", produces=["perimetre"], requires=["observe"])})
        found = [d for d in devs if d.rule == "consumes-incomplet"]
        self.assertEqual(len(found), 1)
        self.assertIn("`fait`", found[0].message)
        self.assertIn("ajouter", found[0].message)

    def test_consumes_en_double(self) -> None:
        devs = self.lint(**{"ideation/decide.md": card(
            "decide", "ideation", gate="light", produces=["perimetre"],
            consumes=[("fait", True), ("fait", False)], requires=["observe"])})
        self.assertEqual(self.rules(devs), {"consumes-en-trop"})
        self.assertIn("doublon", devs[0].message)

    def test_consumes_de_son_propre_artefact(self) -> None:
        devs = self.lint(**{"ideation/decide.md": card(
            "decide", "ideation", gate="light", produces=["perimetre"],
            consumes=[("fait", True), ("perimetre", False)], requires=["observe"])})
        self.assertIn("consumes-en-trop", self.rules(devs))

    def test_consumes_d_un_artefact_aussi_produit_en_amont_est_accepte(self) -> None:
        devs = self.lint(**{"ideation/decide.md": card(
            "decide", "ideation", gate="light", produces=["fait", "perimetre"],
            consumes=[("fait", False)], requires=["observe"])})
        self.assertEqual(devs, [])

    def test_orphelin_nomme_les_stages_dependants(self) -> None:
        devs = self.lint(**{"ideation/decide.md": card(
            "decide", "ideation", gate="light", produces=["perimetre", "extra"],
            consumes=[("fait", True)], requires=["observe"])})
        orphan = [d for d in devs if d.rule == "artefact-orphelin" and "`extra`" in d.message]
        self.assertEqual(len(orphan), 1)
        self.assertIn("params", orphan[0].message)

    def test_artefact_orphelin(self) -> None:
        devs = self.lint(**{"validation/archive.md": None, "validation/close.md": card(
            "close", "validation", gate="explicit", produces=["fin"], consumes=[("livrable", True)],
            requires=["build"])})
        self.assertEqual(self.rules(devs), {"artefact-orphelin"})
        self.assertIn("`fin`", devs[0].message)

    def test_artefact_exige_par_une_frontiere_de_gate_n_est_pas_orphelin(self) -> None:
        files = {**BASE, "validation/archive.md": None, "validation/close.md": card(
            "close", "validation", gate="explicit", produces=["fin"], consumes=[("livrable", True)],
            requires=["build"])}
        self.write({k: v for k, v in files.items() if v is not None})
        self.put(WF, "sensors/gates.md", "```yaml\nboundaries:\n  - id: sortie\n"
                 "    artefacts_requis:\n      - fin   # close\n    checks: [artefacts-presents]\n```\n")
        _, devs, unavailable = stage_lint.lint(self.root)
        self.assertEqual((devs, unavailable), ([], []))

    def test_deploiement_sans_autorisation(self) -> None:
        devs = self.lint(**{"deploiement/apply.md": card(
            "apply", "deploiement", consumes=[("fin", False)], requires=["close"])})
        self.assertEqual(self.rules(devs), {"deploiement-autorisation"})

    def test_deploiement_avec_autorisation(self) -> None:
        devs = self.lint(**{"deploiement/apply.md": card(
            "apply", "deploiement", consumes=[("fin", True)], requires=["close"])})
        self.assertEqual(devs, [])

    def test_deploiement_avec_autorisation_par_voie(self) -> None:
        devs = self.lint(**{"deploiement/apply.md": card(
            "apply", "deploiement", consumes=[("fin", False, ["a"])], requires=["close"],
            routes={"a": ["close"], "b": ["build"]})})
        self.assertNotIn("deploiement-autorisation", self.rules(devs))

    def test_initialisation_gate(self) -> None:
        devs = self.lint(**{"initialisation/observe.md": card(
            "observe", "initialisation", gate="light", produces=["fait"])})
        self.assertEqual(self.rules(devs), {"observer-gate"})

    def test_initialisation_question(self) -> None:
        devs = self.lint(**{"initialisation/observe.md": card(
            "observe", "initialisation", produces=["fait"],
            steps="### Step 1 — Observer\nSi rien : halt-and-ask.\n")})
        self.assertEqual(self.rules(devs), {"observer-question"})

    def test_initialisation_learn_avec_remontee(self) -> None:
        devs = self.lint(**{"initialisation/observe.md": card(
            "observe", "initialisation", produces=["fait"],
            learn="Candidats-règles remontés en fin de workflow.")})
        self.assertEqual(self.rules(devs), {"observer-learn"})

    def test_learn_avec_negation_est_accepte(self) -> None:
        devs = self.lint(**{"initialisation/observe.md": card(
            "observe", "initialisation", produces=["fait"], learn="Journal seul. Ne remonte rien.")})
        self.assertEqual(devs, [])

    def test_regles_observer_ignorees_sans_config(self) -> None:
        files = {**BASE, "initialisation/observe.md": card("observe", "initialisation", gate="light",
                                                           produces=["fait"])}
        self.write(files, observer=None)
        _, devs, _ = stage_lint.lint(self.root)
        self.assertEqual(devs, [])

    def test_regles_observer_ignorees_hors_phase(self) -> None:
        devs = self.lint(**{"ideation/decide.md": card(
            "decide", "ideation", gate="light", produces=["perimetre"], consumes=[("fait", True)],
            requires=["observe"], steps="### Step 1 — Choisir\nhalt-and-ask.\n", learn="Remontée en clôture.")})
        self.assertEqual(devs, [])

    def test_garde_fou_apres_action(self) -> None:
        steps = "### Step 1 — Lancer le flux\nx\n### Step 2 — Garde-fou absolu\ny\n"
        devs = self.lint(**{"validation/close.md": card(
            "close", "validation", gate="explicit", produces=["fin"], consumes=[("livrable", True)],
            requires=["build"], steps=steps)})
        self.assertEqual(self.rules(devs), {"garde-fou-ordre"})

    def test_garde_fou_avant_action(self) -> None:
        steps = "### Step 1 — Garde-fou absolu\nx\n### Step 2 — Lancer le flux\ny\n"
        devs = self.lint(**{"validation/close.md": card(
            "close", "validation", gate="explicit", produces=["fin"], consumes=[("livrable", True)],
            requires=["build"], steps=steps)})
        self.assertEqual(devs, [])

    def test_prerequis_apres_action_sous_titre_libre(self) -> None:
        steps = "### Step 1 — Sur acceptation : écriture Vault\nx\n### Pré-requis selon le scope\ny\n"
        devs = self.lint(**{"validation/close.md": card(
            "close", "validation", gate="explicit", produces=["fin"], consumes=[("livrable", True)],
            requires=["build"], steps=steps)})
        self.assertEqual(self.rules(devs), {"garde-fou-ordre"})

    def test_renvoi_requires_stage_inconnu(self) -> None:
        devs = self.lint(**{"cadrage/params.md": card(
            "params", "cadrage", gate="granular", produces=["contrat"], consumes=[("perimetre", True)],
            requires=["decide", "fantome"])})
        self.assertEqual(self.rules(devs), {"renvoi-invalide"})

    def test_renvoi_fichier_et_ancre(self) -> None:
        steps = ("### Step 1 — Observer\n[a](absent.md) [b](../ideation/decide.md#nulle-part) "
                 "[c](../ideation/decide.md#decide) [d](https://exemple.org) `[e](x.md)`\n")
        devs = self.lint(**{"initialisation/observe.md": card(
            "observe", "initialisation", produces=["fait"], steps=steps)})
        self.assertEqual(self.rules(devs), {"renvoi-invalide"})
        messages = " ".join(d.message for d in devs)
        self.assertIn("absent.md", messages)
        self.assertIn("nulle-part", messages)
        self.assertEqual(len(devs), 2)

    def test_sensor_declare_par_id_ou_titre_hors_dossier_sensors(self) -> None:
        self.put(WF, "sensors/disponibilite.md", "# Sensor `disponibilite-complete` — objet\n")
        self.put(WF, "sensors/README.md", "# Index\n")
        devs = self.lint(**{"initialisation/observe.md": card(
            "observe", "initialisation", produces=["fait"], sensors=["disponibilite-complete"],
            sensors_body="Imports: `disponibilite-complete`.")})
        self.assertEqual(devs, [])

    def test_renvoi_sensor_sans_manifeste(self) -> None:
        self.put(WF, "sensors/sensors/connu.md", "---\nid: connu\n---\n")
        devs = self.lint(**{"initialisation/observe.md": card(
            "observe", "initialisation", produces=["fait"], sensors=["connu", "inconnu"],
            sensors_body="Imports: `connu`, `inconnu`.")})
        self.assertEqual(self.rules(devs), {"renvoi-invalide"})
        self.assertIn("inconnu", devs[0].message)

    def test_frontmatter_slug_et_phase(self) -> None:
        devs = self.lint(**{"initialisation/observe.md": card("autre", "cadrage", produces=["fait"])})
        self.assertEqual(len([d for d in devs if d.rule == "frontmatter"]), 2)

    def test_summary_confirmation_valeurs_connues(self) -> None:
        for value in stage_lint.SUMMARY_CONFIRMATION:
            devs = self.lint(**{"initialisation/observe.md": card("observe", "initialisation", produces=["fait"],
                                                                  summary=value)})
            self.assertEqual(devs, [])

    def test_summary_confirmation_valeur_inconnue(self) -> None:
        devs = self.lint(**{"initialisation/observe.md": card("observe", "initialisation", produces=["fait"],
                                                              summary="human")})
        self.assertEqual(self.rules(devs), {"frontmatter"})
        self.assertIn("required, optional, none", devs[0].message)

    def test_frontmatter_illisible(self) -> None:
        devs = self.lint(**{"initialisation/observe.md": "pas de front-matter\n"})
        self.assertIn("frontmatter", self.rules(devs))


class VoieCase(LintCase):
    def test_voies_valides(self) -> None:
        self.assertEqual(self.lint(**route_files()), [])

    def test_voies_facultatives_sans_required_on(self) -> None:
        devs = self.lint(**route_files(consumes=[("art_a", False), ("art_b", False)]))
        self.assertEqual(devs, [])

    def test_slug_de_voie_inconnu(self) -> None:
        devs = self.lint(**route_files(routes={"a": ["route-a"], "b": ["fantome"]}))
        self.assertIn("renvoi-invalide", self.rules(devs))

    def test_obligatoire_absent_d_une_voie(self) -> None:
        devs = self.lint(**route_files(consumes=[("art_a", True), ("art_b", False, ["b"])]))
        found = [d for d in devs if d.rule == "consumes-requires"]
        self.assertEqual(len(found), 1)
        self.assertIn("`art_a`", found[0].message)
        self.assertIn("b", found[0].message)

    def test_facultatif_sans_producteur_dans_aucune_voie(self) -> None:
        files = route_files(routes={"a": ["route-a"], "b": ["route-a", "route-b"]},
                            consumes=[("art_a", False), ("art_b", False)])
        self.assertEqual(self.lint(**files), [])
        files = route_files(consumes=[("art_a", False), ("art_b", False), ("contrat", False)])
        self.assertIn("consumes-requires", self.rules(self.lint(**files)))

    def test_required_on_producteur_hors_voie(self) -> None:
        devs = self.lint(**route_files(consumes=[("art_a", False, ["a", "b"]), ("art_b", False, ["b"])]))
        found = [d for d in devs if d.rule == "consumes-requires"]
        self.assertEqual(len(found), 1)
        self.assertIn("voie b", found[0].message)

    def test_required_on_voie_inconnue(self) -> None:
        devs = self.lint(**route_files(consumes=[("art_a", False, ["zzz"]), ("art_b", False, ["b"])]))
        self.assertIn("voie-invalide", self.rules(devs))
        self.assertIn("zzz", " ".join(d.message for d in devs))

    def test_required_on_avec_required_true(self) -> None:
        devs = self.lint(**route_files(consumes=[("art_a", True, ["a"]), ("art_b", False, ["b"])]))
        found = [d for d in devs if d.rule == "voie-invalide"]
        self.assertEqual(len(found), 1)
        self.assertIn("required: true", found[0].message)

    def test_voie_unique(self) -> None:
        devs = self.lint(**route_files(routes={"a": ["route-a"]}, consumes=[("art_a", False, ["a"])]))
        self.assertIn("moins de deux voies", " ".join(d.message for d in devs if d.rule == "voie-invalide"))

    def test_voies_identiques(self) -> None:
        devs = self.lint(**route_files(routes={"a": ["route-a"], "b": ["route-a"]},
                                       consumes=[("art_a", False, ["a"])]))
        self.assertIn("identiques", " ".join(d.message for d in devs if d.rule == "voie-invalide"))

    def test_voie_vide(self) -> None:
        devs = self.lint(**route_files(routes={"a": ["route-a"], "b": []}, consumes=[("art_a", False, ["a"])]))
        self.assertIn("vide", " ".join(d.message for d in devs if d.rule == "voie-invalide"))

    def test_doublon_avec_requires_stage(self) -> None:
        devs = self.lint(**route_files(requires=("route-a",)))
        found = [d for d in devs if d.rule == "voie-invalide"]
        self.assertEqual(len(found), 1)
        self.assertIn("route-a", found[0].message)

    def test_mapping_mal_forme(self) -> None:
        files = route_files()
        files["validation/merge.md"] = files["validation/merge.md"].replace(
            "requires_stage_any_of: {a: [route-a], b: [route-b]}", "requires_stage_any_of: [route-a, route-b]")
        self.assertIn("voie-invalide", self.rules(self.lint(**files)))

    def test_required_on_sans_voies(self) -> None:
        files = route_files(consumes=[("art_a", False, ["a"]), ("art_b", False)], routes={})
        files["validation/merge.md"] = files["validation/merge.md"].replace("requires_stage_any_of: {}\n", "")
        self.assertIn("voie-invalide", self.rules(self.lint(**files)))


class MultiWorkflowCase(LintCase):
    def test_workflows_independants_et_phases_propres(self) -> None:
        self.write(BASE)
        # Second workflow : phases `a|b`, un artefact produit en phase b mais consommé en phase a.
        self.put("autre", "common/protocols/stage-definition.md", "phase: <a|b>\n")
        self.put("autre", "common/stages/a/un.md", card("un", "a", produces=["x"], consumes=[("y", True)],
                                                         requires=["deux"]))
        self.put("autre", "common/stages/b/deux.md", card("deux", "b", produces=["y"], consumes=[("x", True)],
                                                           requires=["un"]))
        self.put("autre", "common/stages/b/trois.md", card("trois", "b", consumes=[("deux", True)]))
        _, devs, unavailable = stage_lint.lint(self.root)
        self.assertEqual(unavailable, [])
        self.assertEqual({d.workflow for d in devs}, {"autre"})
        self.assertTrue(any("plus tard" in d.message and d.file.startswith("autre/") for d in devs))

    def test_artefact_d_un_autre_workflow_ne_compte_pas(self) -> None:
        self.write(BASE)
        self.put("autre", "common/protocols/stage-definition.md", "phase: <a>\n")
        self.put("autre", "common/stages/a/un.md", card("un", "a", consumes=[("fait", True)]))
        _, devs, _ = stage_lint.lint(self.root)
        self.assertEqual([d.rule for d in devs if d.workflow == "autre"], ["consumes-producteur"])

    def test_filtre_par_workflow(self) -> None:
        self.write(BASE)
        self.put("autre", "common/protocols/stage-definition.md", "phase: <a>\n")
        self.put("autre", "common/stages/a/un.md", card("un", "a", consumes=[("fait", True)]))
        _, devs, _ = stage_lint.lint(self.root, [WF])
        self.assertEqual(devs, [])
        _, devs, _ = stage_lint.lint(self.root, ["autre"])
        self.assertEqual(len(devs), 1)


class CliCase(LintCase):
    def run_cli(self, *argv: str) -> tuple:
        out = io.StringIO()
        with redirect_stdout(out):
            code = stage_lint.main(["--root", str(self.root), *argv])
        return code, out.getvalue()

    def test_advisory_code_zero_et_strict_code_un(self) -> None:
        self.write({**BASE, "initialisation/observe.md": card("observe", "initialisation", gate="light",
                                                              produces=["fait"])})
        self.assertEqual(self.run_cli()[0], 0)
        self.assertEqual(self.run_cli("--strict")[0], 1)

    def test_strict_de_la_config_du_workflow(self) -> None:
        self.write({**BASE, "initialisation/observe.md": card("observe", "initialisation", gate="light",
                                                              produces=["fait"])})
        self.assertEqual(self.run_cli()[0], 0)
        self.put(WF, "common/stage-lint.json", json.dumps({"observer_phase": "initialisation", "strict": True}))
        self.assertEqual(self.run_cli()[0], 1)

    def test_strict_de_la_config_limite_au_workflow(self) -> None:
        self.write(BASE)
        self.put(WF, "common/stage-lint.json", json.dumps({"observer_phase": "initialisation", "strict": True}))
        self.put("autre", "common/protocols/stage-definition.md", "phase: <a>\n")
        self.put("autre", "common/stages/a/un.md", card("un", "a", consumes=[("fait", True)]))
        self.assertEqual(self.run_cli()[0], 0)

    def test_strict_conforme_code_zero(self) -> None:
        self.write(BASE)
        code, out = self.run_cli("--strict")
        self.assertEqual(code, 0)
        self.assertIn("✅", out)

    def test_strict_indisponible_code_un(self) -> None:
        code, out = self.run_cli("--strict")
        self.assertEqual(code, 1)
        self.assertIn("⛔", out)

    def test_filtre_workflow_cli(self) -> None:
        self.write(BASE)
        self.put("autre", "common/protocols/stage-definition.md", "phase: <a>\n")
        self.put("autre", "common/stages/a/un.md", card("un", "a", consumes=[("fait", True)]))
        self.assertEqual(self.run_cli("--strict", "--workflow", WF)[0], 0)
        self.assertEqual(self.run_cli("--strict", "--workflow", "autre")[0], 1)
        self.assertEqual(self.run_cli("--strict")[0], 1)

    def test_sortie_json_et_filtre_de_phase(self) -> None:
        self.write({**BASE, "initialisation/observe.md": card("observe", "initialisation", gate="light",
                                                              produces=["fait"])})
        _, out = self.run_cli("--format", "json", "--phase", "initialisation")
        data = json.loads(out)
        self.assertEqual(data["verdict"], "gap")
        self.assertEqual({d["rule"] for d in data["deviations"]}, {"observer-gate"})
        _, out = self.run_cli("--format", "json", "--phase", "cadrage")
        self.assertEqual(json.loads(out)["verdict"], "ok")


class DepotReelCase(unittest.TestCase):
    def test_fiches_de_tous_les_workflows_lisibles(self) -> None:
        stages, devs, unavailable = stage_lint.lint(REPO)
        self.assertEqual(unavailable, [])
        self.assertGreater(len(stages), 0)
        self.assertGreaterEqual(len({s.workflow for s in stages}), 3)
        self.assertEqual([d for d in devs if d.rule in ("frontmatter", "renvoi-invalide")], [])


if __name__ == "__main__":
    unittest.main()
