"""Tests des règles facultatives de stage_lint.py (`enabled_rules`) : matrice, gates, agents, ADR."""

from __future__ import annotations

import contextlib
import io
import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import stage_lint  # noqa: E402
from test_stage_lint import BASE, LintCase, WF  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
MATRIX = "common/protocols/scopes-and-axes.md"
ALL_RULES = ["matrice-scopes", "gate-artefact", "agent-inconnu", "adr-dans-workflow", "conducteur-stages",
             "readme-reference", "interventions-humaines"]
CONDUCTOR = "common/conductor.md"


def with_front(text: str, **fields) -> str:
    """Ajoute des lignes de front-matter à une fiche produite par `card`."""
    extra = "".join(f"{k}: {v}\n" for k, v in fields.items())
    return text.replace("\nsensors:", f"\n{extra}sensors:", 1)


def matrix(rows: list, scopes=("s1", "s2")) -> str:
    head = "| Stage | " + " | ".join(f"`{s}`" for s in scopes) + " |\n| --- | " + " | ".join("---" for _ in scopes) + " |\n"
    return "## Matrice stage × scope\n\n" + head + "".join(f"| {r} |\n" for r in rows)


GATES = """```yaml
boundaries:
  - id: sortie
    artefacts_requis:
      - fait
      - perimetre
    checks: [artefacts-presents]
```
"""


class CoreRulesCase(LintCase):
    def setUp(self) -> None:
        super().setUp()
        self.files = dict(BASE)

    def setup_wf(self, rules=None, files=None, **config) -> None:
        self.write(files if files is not None else self.files)
        cfg = {"observer_phase": "initialisation", "deployment_phase": "deploiement", "scope_matrix": MATRIX, **config}
        if rules is not None:
            cfg["enabled_rules"] = rules
        self.put(WF, "common/stage-lint.json", json.dumps(cfg))

    def run_lint(self) -> tuple:
        _, devs, unavailable = stage_lint.lint(self.root)
        return devs, unavailable

    def of(self, devs: list, rule: str) -> list:
        return [d for d in devs if d.rule == rule]


class ActivationTest(CoreRulesCase):
    def test_sans_cle_aucune_regle_facultative(self) -> None:
        self.put(WF, "common/protocols/README.md", "ADR-0001")
        self.put(WF, "common/protocols/regles.md", "voir ADR-0042 et decisions/0042-x.md")
        self.setup_wf()
        devs, unavailable = self.run_lint()
        self.assertEqual((devs, unavailable), ([], []))

    def test_regle_inconnue_indisponible(self) -> None:
        self.setup_wf(rules=["matrice-scopes", "inventee"])
        _, unavailable = self.run_lint()
        self.assertTrue(any("« inventee » inconnue" in u for u in unavailable))

    def test_enabled_rules_mal_forme(self) -> None:
        self.setup_wf(rules="matrice-scopes")
        _, unavailable = self.run_lint()
        self.assertTrue(any("`enabled_rules` attend une liste" in u for u in unavailable))


class MatriceScopesTest(CoreRulesCase):
    def setUp(self) -> None:
        super().setUp()
        self.files = {k: v.replace("\nsensors:", "\nscopes: [s1, s2]\nsensors:", 1) for k, v in BASE.items()}
        # `decide` est allégé sous `s2` (➖ de la matrice) et le décrit dans son corps.
        self.files["ideation/decide.md"] = self.files["ideation/decide.md"].replace(
            "scopes: [s1, s2]", "scopes: [s1, s2]\nscopes_alleges: [s2]", 1).replace("Texte.", "Sous `s2` : un seul step.", 1)

    def lint_matrix(self, rows: list) -> tuple:
        return self._with(rows, self.files["ideation/decide.md"])

    ROWS_OK = ["`observe` | ✅ | ✅", "`decide` | ✅ | ➖", "`params` | ✅ | ✅", "`build` | ✅ | ✅", "`close` | ✅ | ✅"]

    def test_conforme(self) -> None:
        devs, unavailable = self.lint_matrix(self.ROWS_OK)
        self.assertEqual((self.of(devs, "matrice-scopes"), unavailable), ([], []))

    def test_croix_sur_stage_actif(self) -> None:
        devs, _ = self.lint_matrix(["`observe` | ✅ | ❌"] + self.ROWS_OK[1:])
        found = self.of(devs, "matrice-scopes")
        self.assertEqual(len(found), 1)
        self.assertIn("« observe » ❌ sous « s2 » mais actif", found[0].message)

    def test_coche_sur_stage_inactif(self) -> None:
        narrow = self.files["ideation/decide.md"].replace("scopes: [s1, s2]", "scopes: [s1]")
        devs, _ = self._with(self.ROWS_OK, narrow)
        found = self.of(devs, "matrice-scopes")
        self.assertTrue(any("« decide » ➖ sous « s2 » mais inactif" in d.message for d in found))

    def _with(self, rows: list, decide: str) -> tuple:
        files = dict(self.files)
        files["ideation/decide.md"] = decide
        self.setup_wf(rules=["matrice-scopes"], files=files)
        self.put(WF, MATRIX, matrix(rows))
        return self.run_lint()

    def test_coche_sur_scope_allege(self) -> None:
        devs, _ = self.lint_matrix([r.replace("✅ | ➖", "✅ | ✅") for r in self.ROWS_OK])
        found = self.of(devs, "matrice-scopes")
        self.assertEqual(len(found), 1)
        self.assertIn("« decide » ✅ sous « s2 » mais allégé dans ses `scopes_alleges`", found[0].message)

    def test_tiret_hors_scopes_alleges(self) -> None:
        devs, _ = self.lint_matrix(["`observe` | ✅ | ➖"] + self.ROWS_OK[1:])
        found = self.of(devs, "matrice-scopes")
        self.assertEqual(len(found), 1)
        self.assertIn("« observe » ➖ sous « s2 » mais absent de ses `scopes_alleges`", found[0].message)

    def test_scopes_alleges_hors_scopes(self) -> None:
        narrow = self.files["ideation/decide.md"].replace("scopes: [s1, s2]", "scopes: [s1]")
        devs, _ = self._with([r for r in self.ROWS_OK if not r.startswith("`decide`")] + ["`decide` | ✅ | ❌"], narrow)
        self.assertTrue(any("scope `s2` absent de `scopes`" in d.message for d in self.of(devs, "frontmatter")))

    def test_scope_allege_non_cite(self) -> None:
        silent = self.files["ideation/decide.md"].replace("Sous `s2` : un seul step.", "Texte.")
        devs, _ = self._with(self.ROWS_OK, silent)
        found = self.of(devs, "frontmatter")
        self.assertEqual(len(found), 1)
        self.assertIn("scope `s2` jamais cité dans le corps", found[0].message)

    def test_scopes_alleges_mal_forme(self) -> None:
        bad = self.files["ideation/decide.md"].replace("scopes_alleges: [s2]", "scopes_alleges: s2")
        devs, _ = self._with(self.ROWS_OK, bad)
        self.assertTrue(any("`scopes_alleges` attend une liste" in d.message for d in self.of(devs, "frontmatter")))

    def test_stage_restreint_sans_ligne(self) -> None:
        narrow = self.files["ideation/decide.md"].replace("scopes: [s1, s2]", "scopes: [s1]")
        rows = [r for r in self.ROWS_OK if not r.startswith("`decide`")]
        devs, _ = self._with(rows, narrow)
        found = self.of(devs, "matrice-scopes")
        self.assertEqual(len(found), 1)
        self.assertIn("« decide » a des `scopes` restreints sans ligne nommée", found[0].message)

    def test_stage_sur_tous_les_scopes_sans_ligne_toleré(self) -> None:
        devs, _ = self.lint_matrix([r for r in self.ROWS_OK if not r.startswith("`decide`")])
        self.assertEqual(self.of(devs, "matrice-scopes"), [])

    def test_ligne_illisible(self) -> None:
        devs, _ = self.lint_matrix(["`observe` | ✅"] + self.ROWS_OK[1:])
        self.assertTrue(any("illisible" in d.message for d in self.of(devs, "matrice-scopes")))

    def test_conditionnel_et_ligne_de_groupe_ignores(self) -> None:
        devs, _ = self.lint_matrix(["Groupe (1.x) | ❌ | ❌", "`observe` | *cond.* | *cond.*"] + self.ROWS_OK[1:])
        self.assertEqual(self.of(devs, "matrice-scopes"), [])

    def test_matrice_introuvable_indisponible(self) -> None:
        self.setup_wf(rules=["matrice-scopes"], files=self.files)
        _, unavailable = self.run_lint()
        self.assertTrue(any("`scope_matrix` absent ou introuvable" in u for u in unavailable))


class GateArtefactTest(CoreRulesCase):
    def test_artefacts_produits(self) -> None:
        self.setup_wf(rules=["gate-artefact"])
        self.put(WF, "sensors/gates.md", GATES)
        devs, _ = self.run_lint()
        self.assertEqual(self.of(devs, "gate-artefact"), [])

    def test_artefact_sans_producteur(self) -> None:
        self.setup_wf(rules=["gate-artefact"])
        self.put(WF, "sensors/gates.md", GATES.replace("- perimetre", "- perimetre\n      - fantome"))
        devs, _ = self.run_lint()
        found = self.of(devs, "gate-artefact")
        self.assertEqual(len(found), 1)
        self.assertIn("`fantome` exigé par la frontière « sortie » sans stage producteur", found[0].message)
        self.assertEqual((found[0].file, found[0].line), (f"{WF}/sensors/gates.md", 7))

    def test_sans_gates_md(self) -> None:
        self.setup_wf(rules=["gate-artefact"])
        devs, unavailable = self.run_lint()
        self.assertEqual((self.of(devs, "gate-artefact"), unavailable), ([], []))


class AgentInconnuTest(CoreRulesCase):
    def setUp(self) -> None:
        super().setUp()
        self.put(WF, "agents/alpha-agent.md", '---\nname: alpha-agent\ndisplay_name: "Alpha"\n---\n')
        self.put(WF, "agents/README.md", "display_name: \"Fantome\"\n")
        self.put("common", "agents/beta-agent.md", "---\nname: beta-agent\ndisplay_name: Beta\n---\n")

    def lint_agents(self, **fields) -> list:
        files = dict(self.files)
        files["ideation/decide.md"] = with_front(files["ideation/decide.md"], **fields)
        self.setup_wf(rules=["agent-inconnu"], files=files)
        devs, unavailable = self.run_lint()
        self.assertEqual(unavailable, [])
        return self.of(devs, "agent-inconnu")

    def test_agents_connus(self) -> None:
        self.assertEqual(self.lint_agents(lead_agent="Alpha", reviewer="none", support_agents='"Beta, Alpha"'), [])

    def test_liste_en_front_matter(self) -> None:
        self.assertEqual(self.lint_agents(lead_agent="Alpha", support_agents="[Beta, Alpha]"), [])

    def test_agent_inconnu(self) -> None:
        found = self.lint_agents(lead_agent="Alpha", support_agents='"Beta, Gamma"', reviewer="Fantome")
        self.assertEqual(sorted(d.message.split("« ")[1].split(" »")[0] for d in found), ["Fantome", "Gamma"])

    def test_aucun_agent_defini_indisponible(self) -> None:
        for p in list((self.root / WF / "agents").glob("*.md")) + list((self.root / "common" / "agents").glob("*.md")):
            p.unlink()
        self.setup_wf(rules=["agent-inconnu"])
        _, unavailable = self.run_lint()
        self.assertTrue(any("aucun `display_name`" in u for u in unavailable))


class AdrDansWorkflowTest(CoreRulesCase):
    def lint_adr(self, rel: str, text: str) -> list:
        self.setup_wf(rules=["adr-dans-workflow"])
        self.put(WF, rel, text)
        devs, _ = self.run_lint()
        return self.of(devs, "adr-dans-workflow")

    def test_formes_detectees(self) -> None:
        for text in ("voir ADR-0012", "voir ADR 0038", "(décision 0040)", "[décision `0040`](x)",
                     "[l](../../decisions/0040-aucune-note.md)"):
            with self.subTest(text=text):
                self.assertEqual(len(self.lint_adr("common/protocols/regle.md", text)), 1)

    def test_readme_et_scripts_exclus(self) -> None:
        self.setup_wf(rules=["adr-dans-workflow"])
        self.put(WF, "README.md", "ADR-0001")
        self.put(WF, "agents/README.md", "ADR-0002")
        self.put(WF, "scripts/outil.md", "ADR-0003")
        devs, _ = self.run_lint()
        self.assertEqual(self.of(devs, "adr-dans-workflow"), [])

    def test_manifeste_json_et_ligne(self) -> None:
        found = self.lint_adr("sensors/sensors/x.md", "a\nb\nOption A, ADR-0025\n")
        self.assertEqual([(d.file, d.line) for d in found], [(f"{WF}/sensors/sensors/x.md", 3)])
        self.setup_wf(rules=["adr-dans-workflow"])
        self.put(WF, "sensors/x.json", '{"note": "ADR-0025"}')
        devs, _ = self.run_lint()
        self.assertEqual(sorted(d.file for d in self.of(devs, "adr-dans-workflow")),
                         [f"{WF}/sensors/sensors/x.md", f"{WF}/sensors/x.json"])

    def test_mot_adr_sans_numero(self) -> None:
        self.assertEqual(self.lint_adr("common/protocols/regle.md", "Une ADR Proposed ; ADR-nnnn ; ADR-1"), [])


def conductor(rows: dict) -> str:
    """Tableau des phases : {phase: [slug, ...]}."""
    lines = ["| Phase | N° | Stages (fiches) | Gate humain |", "| --- | --- | --- | --- |"]
    for n, (phase, slugs) in enumerate(rows.items()):
        links = " · ".join(f"[`{s}`](stages/{phase}/{s}.md)" for s in slugs)
        lines.append(f"| **{phase}** | {n} | {links} | Non |")
    return "# Conducteur\n\n" + "\n".join(lines) + "\n\nSuite.\n"


CONDUCTOR_ROWS = {"initialisation": ["observe"], "ideation": ["decide"], "cadrage": ["params"],
                  "production": ["build"], "validation": ["close", "archive"]}


class ConducteurStagesTest(CoreRulesCase):
    def lint_conductor(self, text: str | None) -> tuple:
        self.setup_wf(rules=["conducteur-stages"], conductor=CONDUCTOR)
        if text is not None:
            self.put(WF, CONDUCTOR, text)
        devs, unavailable = self.run_lint()
        return self.of(devs, "conducteur-stages"), unavailable

    def test_conforme(self) -> None:
        self.assertEqual(self.lint_conductor(conductor(CONDUCTOR_ROWS)), ([], []))

    def test_stage_absent_du_tableau(self) -> None:
        rows = {**CONDUCTOR_ROWS, "validation": ["close"]}
        found, _ = self.lint_conductor(conductor(rows))
        self.assertEqual(len(found), 1)
        self.assertIn("stage « archive » absent du tableau des phases", found[0].message)
        self.assertEqual(found[0].file, f"{WF}/{CONDUCTOR}")

    def test_lien_sans_fiche(self) -> None:
        rows = {**CONDUCTOR_ROWS, "validation": ["close", "archive", "fantome"]}
        found, _ = self.lint_conductor(conductor(rows))
        self.assertEqual(len(found), 1)
        self.assertIn("« fantome » listé dans le tableau des phases sans fiche de stage", found[0].message)
        self.assertEqual(found[0].line, 9)

    def test_mauvaise_phase(self) -> None:
        rows = {**CONDUCTOR_ROWS, "cadrage": [], "production": ["build", "params"]}
        found, _ = self.lint_conductor(conductor(rows))
        self.assertEqual(len(found), 1)
        self.assertIn("« params » listé sous « production » mais sa fiche est dans « cadrage »", found[0].message)

    def test_tableau_introuvable_indisponible(self) -> None:
        found, unavailable = self.lint_conductor("# Conducteur\n\nAucun tableau.\n")
        self.assertEqual(found, [])
        self.assertTrue(any("tableau des phases introuvable" in u for u in unavailable))

    def test_fichier_introuvable_indisponible(self) -> None:
        found, unavailable = self.lint_conductor(None)
        self.assertEqual(found, [])
        self.assertTrue(any("`conductor` absent ou introuvable" in u for u in unavailable))

    def test_autre_tableau_ignore(self) -> None:
        text = "| Autre | x |\n| --- | --- |\n| [`fantome`](stages/a/fantome.md) | y |\n\n" + conductor(CONDUCTOR_ROWS)
        self.assertEqual(self.lint_conductor(text), ([], []))


class ReadmeReferenceTest(CoreRulesCase):
    def lint_readme(self, rel: str, text: str) -> list:
        self.setup_wf(rules=["readme-reference"])
        self.put(WF, rel, text)
        self.put(WF, "rules/README.md", "# Règles\n")
        devs, unavailable = self.run_lint()
        self.assertEqual(unavailable, [])
        return self.of(devs, "readme-reference")

    def test_lien_vers_un_readme_existant(self) -> None:
        found = self.lint_readme("common/protocols/p.md", "a\nVoir [règles](../../rules/README.md#x).\n")
        self.assertEqual([(d.file, d.line) for d in found], [(f"{WF}/common/protocols/p.md", 2)])

    def test_lien_vers_un_readme_inexistant_ignore(self) -> None:
        self.assertEqual(self.lint_readme("common/protocols/p.md", "[x](../../absent/README.md)"), [])

    def test_chemin_qualifie_par_le_workflow(self) -> None:
        for text in (f"Détail : `{WF}/rules/README.md`", f"({WF}/**/README.md)", f"{WF}/sensors/README.md"):
            with self.subTest(text=text):
                self.assertEqual(len(self.lint_readme("common/conductor.md", text)), 1)

    def test_readme_nu_du_projet_autorise(self) -> None:
        text = "Lire le `README.md` du projet et le README.md du client ; `<client>/README.md`."
        self.assertEqual(self.lint_readme("common/stages/ideation/decide.md", text), [])

    def test_scripts_py_controles(self) -> None:
        found = self.lint_readme("scripts/outil.py", f'"""Voir {WF}/sensors/README.md."""\n')
        self.assertEqual([d.file for d in found], [f"{WF}/scripts/outil.py"])

    def test_readme_et_tests_exclus(self) -> None:
        self.setup_wf(rules=["readme-reference"])
        self.put(WF, "agents/README.md", f"[r](../rules/README.md) {WF}/rules/README.md")
        self.put(WF, "rules/README.md", "x")
        self.put(WF, "scripts/tests/test_x.py", f"{WF}/rules/README.md")
        devs, _ = self.run_lint()
        self.assertEqual(self.of(devs, "readme-reference"), [])

    def test_sans_la_regle_aucun_ecart(self) -> None:
        self.setup_wf(rules=[])
        self.put(WF, "common/protocols/p.md", f"{WF}/rules/README.md")
        devs, _ = self.run_lint()
        self.assertEqual(self.of(devs, "readme-reference"), [])

    def test_ecart_tolere_avec_motif(self) -> None:
        self.setup_wf(rules=["readme-reference"], tolerated=[
            {"rule": "readme-reference", "stage": "p", "reason": "exemple"}])
        self.put(WF, "common/protocols/p.md", f"{WF}/rules/README.md")
        devs, _ = self.run_lint()
        self.assertEqual(devs, [])


def interventions_table(rows: list) -> str:
    return ("## Interventions humaines par scope\n\n| Scopes | Interventions | Toujours | Selon le cas |\n"
            "| --- | --- | --- | --- |\n" + "".join(f"| {r} |\n" for r in rows))


class InterventionsHumainesTest(CoreRulesCase):
    """`close` conditionnel, `params` sans gate sous `s2`, `archive` limité à `s1` ; `observe` sans gate."""

    ROWS_OK = ["`s1` | 4 à 5 | `decide`, `params`, `build`, `archive` | `close` (si besoin)",
               "`s2` | 2 à 3 | `decide`, `build` | `close` (si besoin)"]

    def setUp(self) -> None:
        super().setUp()
        self.files = dict(BASE)
        self.files["validation/close.md"] = with_front(BASE["validation/close.md"], execution="CONDITIONAL",
                                                       condition='"Si besoin"')
        self.files["cadrage/params.md"] = with_front(BASE["cadrage/params.md"], scopes="[s1, s2]",
                                                     gate_par_scope="{s2: none}")
        self.files["validation/archive.md"] = with_front(BASE["validation/archive.md"], scopes="[s1]")

    def lint_table(self, rows: list, scopes=("s1", "s2")) -> tuple:
        self.setup_wf(rules=["interventions-humaines"], files=self.files, interventions_table=MATRIX)
        for sc in scopes:
            self.put(WF, f"scopes/{sc}.md", f"# {sc}\n")
        self.put(WF, "scopes/README.md", "# Scopes\n")
        self.put(WF, MATRIX, matrix(["`observe` | ✅ | ✅"]) + "\nTexte.\n\n" + interventions_table(rows))
        devs, unavailable = self.run_lint()
        return self.of(devs, "interventions-humaines"), unavailable

    def test_conforme(self) -> None:
        self.assertEqual(self.lint_table(self.ROWS_OK), ([], []))

    def test_scopes_groupes_sur_une_ligne(self) -> None:
        self.files["cadrage/params.md"] = BASE["cadrage/params.md"]
        self.files["validation/archive.md"] = BASE["validation/archive.md"]
        row = "`s1`, `s2` | 4 à 5 | `decide`, `params`, `build`, `archive` | `close`"
        self.assertEqual(self.lint_table([row]), ([], []))

    def test_nombre_faux(self) -> None:
        found, _ = self.lint_table([self.ROWS_OK[0], self.ROWS_OK[1].replace("2 à 3", "3")])
        self.assertEqual(len(found), 1)
        self.assertIn("« s2 » : 3 interventions, les fiches en donnent 2 à 3 : écrire « 2 à 3 »", found[0].message)

    def test_nombre_unique_sans_conditionnel(self) -> None:
        self.files["validation/close.md"] = BASE["validation/close.md"]
        rows = ["`s1` | 5 | `decide`, `params`, `build`, `archive`, `close` | —", "`s2` | 3 | `decide`, `build`, `close` | —"]
        self.assertEqual(self.lint_table(rows), ([], []))

    def test_stage_manquant(self) -> None:
        found, _ = self.lint_table([self.ROWS_OK[0].replace(", `archive`", ""), self.ROWS_OK[1]])
        self.assertEqual(len(found), 1)
        self.assertIn("« s1 » : archive absent(s) de « Toujours » : l'ajouter", found[0].message)

    def test_stage_en_trop(self) -> None:
        found, _ = self.lint_table([self.ROWS_OK[0], self.ROWS_OK[1].replace("`build`", "`build`, `params`")])
        self.assertEqual(len(found), 1)
        self.assertIn("« s2 » : params en trop dans « Toujours »", found[0].message)

    def test_stage_dans_la_mauvaise_colonne(self) -> None:
        row = "`s2` | 2 à 3 | `decide`, `build`, `close` | —"
        found, _ = self.lint_table([self.ROWS_OK[0], row])
        self.assertEqual(sorted(d.message.split(" : ")[1] for d in found),
                         ["close absent(s) de « Selon le cas »", "close en trop dans « Toujours »"])

    def test_scope_absent(self) -> None:
        found, _ = self.lint_table(self.ROWS_OK[:1])
        self.assertEqual(len(found), 1)
        self.assertIn("scope « s2 » absent du tableau : ajouter une ligne (2 à 3)", found[0].message)

    def test_scope_en_double(self) -> None:
        found, _ = self.lint_table(self.ROWS_OK + [self.ROWS_OK[1]])
        self.assertEqual(len(found), 1)
        self.assertIn("scope « s2 » déjà listé", found[0].message)

    def test_scope_inconnu(self) -> None:
        found, _ = self.lint_table(self.ROWS_OK + ["`s9` | 1 | `decide` | —"])
        self.assertEqual(len(found), 1)
        self.assertIn("scope « s9 » inconnu", found[0].message)

    def test_ligne_illisible(self) -> None:
        found, _ = self.lint_table([self.ROWS_OK[0], "`s2` | 2 à 3 | `decide`, `build`"])
        self.assertTrue(any("ligne illisible" in d.message for d in found))

    def test_matrice_non_confondue_avec_le_tableau(self) -> None:
        self.setup_wf(rules=["matrice-scopes", "interventions-humaines"], files=self.files, interventions_table=MATRIX)
        for sc in ("s1", "s2"):
            self.put(WF, f"scopes/{sc}.md", f"# {sc}\n")
        self.put(WF, MATRIX, matrix(["`observe` | ✅ | ✅", "`archive` | ✅ | ❌"]) + "\nTexte.\n\n"
                 + interventions_table(self.ROWS_OK))
        devs, unavailable = self.run_lint()
        self.assertEqual(([d.to_dict() for d in devs], unavailable), ([], []))

    def test_tableau_introuvable_indisponible(self) -> None:
        self.setup_wf(rules=["interventions-humaines"], files=self.files, interventions_table=MATRIX)
        self.put(WF, "scopes/s1.md", "# s1\n")
        self.put(WF, MATRIX, matrix(["`observe` | ✅ | ✅"]))
        _, unavailable = self.run_lint()
        self.assertTrue(any("tableau `Scopes | Interventions | Toujours | Selon le cas` introuvable" in u for u in unavailable))

    def test_cle_absente_indisponible(self) -> None:
        self.setup_wf(rules=["interventions-humaines"], files=self.files)
        _, unavailable = self.run_lint()
        self.assertTrue(any("`interventions_table` absent ou introuvable" in u for u in unavailable))

    def test_sans_scope_indisponible(self) -> None:
        self.setup_wf(rules=["interventions-humaines"], files=self.files, interventions_table=MATRIX)
        self.put(WF, MATRIX, interventions_table(self.ROWS_OK))
        _, unavailable = self.run_lint()
        self.assertTrue(any("aucun scope" in u for u in unavailable))

    def test_core_decompte_partage_avec_la_carte(self) -> None:
        import workflow_map  # noqa: E402
        stages, _, _ = stage_lint.lint(REPO, ["core"])
        for sc in stage_lint.declared_scopes(REPO, "core"):
            always, cond = stage_lint.gated_stages(stages, sc)
            total, _, cond_slugs = workflow_map.interventions(stages, sc)
            self.assertEqual((total, cond_slugs), (len(always) + len(cond), [s.slug for s in cond]), sc)


class AutresWorkflowsTest(unittest.TestCase):
    """`homelab` et `matching-cv-ao` n'activent aucune règle facultative : leur contrôle ne change pas."""

    def test_aucune_cle_enabled_rules_hors_core(self) -> None:
        for wf in ("homelab", "matching-cv-ao"):
            cfg = REPO / wf / "common" / "stage-lint.json"
            if cfg.is_file():
                self.assertNotIn("enabled_rules", json.loads(cfg.read_text(encoding="utf-8")), wf)

    def test_core_conforme_et_strict(self) -> None:
        self.assertTrue(stage_lint.strict_workflow(REPO, "core"))
        _, devs, unavailable = stage_lint.lint(REPO, ["core"])
        self.assertEqual(([d.to_dict() for d in devs], unavailable), ([], []))

    def test_core_active_les_regles_de_verrouillage(self) -> None:
        cfg = json.loads((REPO / "core" / "common" / "stage-lint.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(cfg["enabled_rules"]), sorted(ALL_RULES))
        self.assertEqual(cfg["conductor"], CONDUCTOR)

    def test_controle_final_voies_sans_tolerance(self) -> None:
        cfg = json.loads((REPO / "core" / "common" / "stage-lint.json").read_text(encoding="utf-8"))
        self.assertFalse([t for t in cfg["tolerated"] if t["stage"] == "security-consistency-check"])
        routes = cfg["route_scopes"]
        self.assertEqual(sorted(routes), ["allege", "complet"])
        self.assertEqual(sorted(routes["allege"] + routes["complet"]),
                         sorted(["standard", "feature", "infra", "security-patch", "mvp", "poc", "express", "enterprise"]))
        stages, _, _ = stage_lint.lint(REPO, ["core"])
        card = next(s for s in stages if s.slug == "security-consistency-check")
        self.assertEqual(card.routes(), {"complet": ["detailed-deliverables", "design-and-decisions"],
                                         "allege": ["design-and-decisions"]})
        self.assertEqual(card.required_on(), {"livrables_detailles": ["complet"], "couverture_solution": ["allege"]})

    def test_homelab_conforme(self) -> None:
        _, devs, unavailable = stage_lint.lint(REPO, ["homelab"])
        self.assertEqual(([d.to_dict() for d in devs], unavailable), ([], []))

    def test_matching_cv_ao_conforme_et_strict(self) -> None:
        self.assertTrue(stage_lint.strict_workflow(REPO, "matching-cv-ao"))
        _, devs, unavailable = stage_lint.lint(REPO, ["matching-cv-ao"])
        self.assertEqual(([d.to_dict() for d in devs], unavailable), ([], []))

    def test_matching_cv_ao_sans_regle_facultative(self) -> None:
        _, devs, unavailable = stage_lint.lint(REPO, ["matching-cv-ao"])
        optional = set(stage_lint.OPTIONAL_RULES)
        self.assertEqual(unavailable, [])
        self.assertFalse([d for d in devs if d.rule in optional])

    def test_core_sortie_zero_sans_ecart(self) -> None:
        code = subprocess.run([sys.executable, str(REPO / "scripts" / "stage_lint.py"), "--workflow", "core"],
                              capture_output=True, text=True).returncode
        self.assertEqual(code, 0)


class StrictTest(CoreRulesCase):
    def test_strict_bloque_sur_une_regle_facultative(self) -> None:
        self.setup_wf(rules=["adr-dans-workflow"], strict=True)
        self.put(WF, "common/protocols/regle.md", "voir ADR-0012")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(stage_lint.main(["--root", str(self.root)]), 1)

    def test_tolerated_retire_un_ecart_de_regle_facultative(self) -> None:
        self.setup_wf(rules=["agent-inconnu"], tolerated=[
            {"rule": "agent-inconnu", "stage": "decide", "reason": "agent externe"}])
        self.put(WF, "agents/alpha-agent.md", '---\ndisplay_name: "Alpha"\n---\n')
        decide = with_front(self.files["ideation/decide.md"], lead_agent="Inconnu")
        self.put(WF, "common/stages/ideation/decide.md", decide)
        devs, unavailable = self.run_lint()
        self.assertEqual((devs, unavailable), ([], []))


if __name__ == "__main__":
    unittest.main()
