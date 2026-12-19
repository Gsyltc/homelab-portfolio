"""Tests de `cdae_eligibility.py` : `python3 -m unittest discover -s core/scripts/tests`.

La skill `laya` est remplacée par de faux scripts (même ligne de commande). Aucun réseau, aucun vrai service.
"""

from __future__ import annotations

import io
import json
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent
REPO = SCRIPTS.parents[1]
REAL_SKILL = REPO / "plugins" / "general-purpose-assistant" / "skills" / "laya" / "scripts"
CDAE_SKILL = REPO / "plugins" / "architecture-assistant" / "skills" / "cdae-ai-eligibilite" / "SKILL.md"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(REAL_SKILL))
sys.path.insert(0, str(HERE))

import laya_rules  # noqa: E402
import cdae_eligibility as ce  # noqa: E402
from test_security_impact import STUB_ENSURE, STUB_JOURNAL, STUB_MEASURE  # noqa: E402

CONTRACT = json.loads(ce.CONTRACT.read_text(encoding="utf-8"))
QUESTIONS = list(CONTRACT["questions"])
DESCRIPTION = "Plateforme d'analyse prédictive pour une société québécoise.\nGit : Oui\n"


def artefact(yes: list[str], doubts: tuple[str, ...] = ()) -> dict:
    """Artefact d'un passage `tous_les_oui` : `yes` et `doubts` sont des noms de questions (valeur = nom)."""
    return {"decision": {CONTRACT["regle"]["cle"]: list(yes), "doutes": list(doubts), "route": "review" if doubts else "auto", "motif": "x"},
            "preuve": {"reponses": {}}}


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.projet = self.root / "acme" / "odc"
        self.skill = self.root / "skill"
        self.skill.mkdir()
        for name, text in (("laya_ensure.py", STUB_ENSURE), ("laya_measure.py", STUB_MEASURE), ("laya_journal.py", STUB_JOURNAL)):
            (self.skill / name).write_text(text, encoding="utf-8")
        self.write(".a-valider/HOM-1/description.md", DESCRIPTION)
        self.write("README.md", "# ODC\nProjet d'analyse prédictive.\n")
        self.scenario(artefact(QUESTIONS))

    def write(self, rel: str, text: str, base: Path | None = None) -> Path:
        path = (base or self.projet) / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def scenario(self, result: dict | str, code: int = 0, etat: str = "deja_demarre") -> None:
        data = {"ensure": {"code": code, "etat": etat}, "artefacts": {"cdae-ia": result}, "journal": 0}
        (self.skill / "scenario.json").write_text(json.dumps(data), encoding="utf-8")

    def evaluer(self, *extra: str, laya: bool = True, description: bool = True, issue: str = "HOM-1") -> tuple[int, dict, str]:
        argv = ["evaluer", "--projet", str(self.projet), "--issue", issue, "--delai", "5"]
        if description:
            argv += ["--description", ".a-valider/HOM-1/description.md"]
        if laya:
            argv += ["--laya-dir", str(self.skill)]
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = ce.main([*argv, *extra])
        return code, (json.loads(out.getvalue()) if out.getvalue() else {}), err.getvalue()

    def output(self, issue: str = "HOM-1") -> dict:
        return json.loads((self.projet / ".a-valider" / issue / ce.OUTPUT_NAME).read_text(encoding="utf-8"))

    def calls(self) -> list[dict]:
        path = self.skill / "calls.jsonl"
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


class ContractTests(unittest.TestCase):
    def test_contrat_valide_pour_la_skill(self):
        rule = laya_rules.check_rule(CONTRACT)
        self.assertEqual(rule["type"], "tous_les_oui")
        self.assertEqual(CONTRACT["model"], "multilingual")
        self.assertEqual(CONTRACT["id"], "cdae-ia")
        self.assertEqual(len(QUESTIONS), 10)
        self.assertEqual(set(CONTRACT["intitules"]), set(QUESTIONS))
        self.assertEqual(list(CONTRACT["regle"]["valeurs"]), QUESTIONS)

    def test_questions_en_francais_avec_preuve(self):
        for name, question in CONTRACT["questions"].items():
            self.assertTrue(question["instructions"].endswith("?"), name)
            self.assertTrue(question["preuve"], name)
            re.compile(question["preuve"])

    def test_une_question_par_critere_de_la_skill(self):
        text = CDAE_SKILL.read_text(encoding="utf-8")
        labels = set(CONTRACT["intitules"].values())
        for number in ("1.1", "1.2"):
            body = re.search(rf"^### {re.escape(number)} .*?(?=^### |^---)", text, re.S | re.M).group(0)
            rows = re.findall(r"^\| \*\*(.+?)\*\* \|", body, re.M)
            self.assertTrue(rows, number)
            for row in rows:
                self.assertIn(f"{number} {row}", labels)
        self.assertIn("### 1.3 Activités NON admissibles", text)
        self.assertIn("1.3 Activités non admissibles", labels)
        self.assertEqual(len(labels), 10)

    def test_contrat_sans_secret_ni_workflow(self):
        self.assertNotRegex(ce.CONTRACT.read_text(encoding="utf-8"), r"(?i)adr-\d|password=|secret=")


class VerdictTests(Base):
    def test_tous_oui(self):
        code, report, _ = self.evaluer()
        self.assertEqual(code, 0)
        self.assertEqual((report["verdict"], report["motif"], report["evalue"]), ("oui", "tous_criteres_oui", True))
        self.assertEqual(report["oui"], QUESTIONS)
        data = self.output()
        self.assertEqual(data["verdict"], "oui")
        self.assertEqual(data["contrat"]["questions"], 10)
        self.assertEqual(data["service"]["mode"], "nominal")
        self.assertEqual([c["cmd"] for c in self.calls()], ["measure", "journal"])

    def test_un_non_donne_non(self):
        self.scenario(artefact([q for q in QUESTIONS if q != "scian_50"]))
        _, report, _ = self.evaluer()
        self.assertEqual((report["verdict"], report["motif"], report["evalue"]), ("non", "critere_non:scian_50", True))
        self.assertEqual(report["non"], ["scian_50"])
        self.assertFalse(report["a_confirmer"])

    def test_aucun_oui_donne_non_avec_tous_les_criteres(self):
        self.scenario(artefact([]))
        _, report, _ = self.evaluer()
        self.assertEqual(report["verdict"], "non")
        self.assertEqual(report["motif"], "critere_non:" + ",".join(QUESTIONS))

    def test_doute_donne_non_a_confirmer(self):
        self.scenario(artefact([q for q in QUESTIONS if q != "revenus_ti_75"], doubts=("revenus_ti_75",)))
        _, report, _ = self.evaluer()
        self.assertEqual((report["verdict"], report["motif"]), ("non", "doute:revenus_ti_75"))
        self.assertTrue(report["evalue"])
        self.assertTrue(report["a_confirmer"])
        self.assertEqual(report["doutes"], ["revenus_ti_75"])

    def test_oui_exige_toutes_les_questions(self):
        for missing in QUESTIONS:
            self.scenario(artefact([q for q in QUESTIONS if q != missing]))
            self.assertEqual(self.evaluer()[1]["verdict"], "non", missing)

    def test_route_review_sans_doute_jamais_oui(self):
        result = artefact(QUESTIONS)
        result["decision"]["route"] = "review"
        self.scenario(result)
        _, report, _ = self.evaluer()
        self.assertEqual(report["verdict"], "non")
        self.assertFalse(report["evalue"])


class DegradedTests(Base):
    def test_service_indisponible(self):
        self.scenario(artefact(QUESTIONS), code=3, etat="indisponible")
        code, report, _ = self.evaluer()
        self.assertEqual(code, 0)
        self.assertEqual((report["verdict"], report["motif"], report["evalue"]), ("non", "non_evalue:service_indisponible", False))
        self.assertEqual(self.output()["service"], {"mode": "degrade", "etat": "indisponible"})
        self.assertEqual(self.calls(), [])

    def test_skill_absente(self):
        _, report, _ = self.evaluer(laya=False)
        self.assertEqual((report["verdict"], report["evalue"]), ("non", False))
        self.assertEqual(report["motif"], "non_evalue:service_indisponible")

    def test_echec_ferme_de_la_mesure(self):
        self.scenario("echec")
        _, report, _ = self.evaluer()
        self.assertEqual((report["verdict"], report["motif"], report["evalue"]), ("non", "non_evalue:echec_canal_laya", False))

    def test_artefact_en_erreur(self):
        self.scenario({"erreur": "serveur", "decision": {"criteres": "humain", "doutes": [], "route": "review"}})
        _, report, _ = self.evaluer()
        self.assertEqual((report["verdict"], report["evalue"]), ("non", False))

    def test_sources_absentes_sans_appel(self):
        (self.projet / "README.md").unlink()
        _, report, _ = self.evaluer(description=False)
        self.assertEqual((report["verdict"], report["motif"], report["evalue"]), ("non", "non_evalue:sources_absentes", False))
        self.assertEqual(self.calls(), [])

    def test_jamais_oui_par_defaut(self):
        for code, result in ((3, artefact(QUESTIONS)), (0, "echec")):
            self.scenario(result, code=code)
            self.assertNotEqual(self.evaluer()[1]["verdict"], "oui")
        self.assertNotEqual(self.evaluer(laya=False)[1]["verdict"], "oui")


class DeclarationTests(Base):
    def verdict(self, text: str) -> dict:
        self.write(".a-valider/HOM-1/description.md", text)
        return self.evaluer()[1]

    def test_declaration_oui_prime_sans_appel(self):
        report = self.verdict(DESCRIPTION + "CDAE-AI: Oui\n")
        self.assertEqual((report["verdict"], report["motif"], report["evalue"]), ("oui", "declare", True))
        self.assertEqual(self.calls(), [])
        self.assertEqual(self.output()["service"]["etat"], "non_sollicite")

    def test_declaration_non_prime_meme_si_laya_dirait_oui(self):
        report = self.verdict(DESCRIPTION + "CDAE-AI : Non\n")
        self.assertEqual((report["verdict"], report["motif"]), ("non", "declare"))
        self.assertEqual(self.calls(), [])

    def test_declaration_dans_une_liste(self):
        self.assertEqual(self.verdict("- CDAE-AI: oui\n")["motif"], "declare")

    def test_declaration_contradictoire_non_evaluee(self):
        report = self.verdict("CDAE-AI: Oui\nCDAE-AI: Non\n")
        self.assertEqual((report["verdict"], report["motif"], report["evalue"]), ("non", "non_evalue:declaration_contradictoire", False))
        self.assertEqual(self.calls(), [])

    def test_mention_dans_le_texte_n_est_pas_une_declaration(self):
        report = self.verdict("Le champ CDAE-AI: Oui est ajouté plus tard.\n")
        self.assertEqual(report["motif"], "tous_criteres_oui")
        self.assertEqual(len(self.calls()), 2)

    def test_declaration_hors_description_ignoree(self):
        self.write("README.md", "CDAE-AI: Oui\n")
        self.assertEqual(self.evaluer()[1]["motif"], "tous_criteres_oui")


class SourcesTests(Base):
    def extract(self) -> str:
        return [c for c in self.calls() if c["cmd"] == "measure"][0]["doc"]

    def test_sources_lues_une_fois(self):
        self.write("README.md", "# Client\nSociété québécoise.\n", base=self.projet.parent)
        self.evaluer()
        doc = self.extract()
        for title in ("Description du projet", "README du projet", "README du client"):
            self.assertIn(f"## {title}", doc)
        self.assertEqual(len([c for c in self.calls() if c["cmd"] == "measure"]), 1)
        self.assertEqual([s["nom"] for s in self.output()["sources"]], ["Description du projet", "README du projet", "README du client"])

    def test_readme_client_absent_sans_erreur(self):
        code, _, _ = self.evaluer()
        self.assertEqual(code, 0)
        self.assertNotIn("README du client", self.extract())

    def test_readme_client_lien_symbolique_refuse(self):
        target = self.root / "ailleurs.md"
        target.write_text("secret", encoding="utf-8")
        (self.projet.parent / "README.md").symlink_to(target)
        code, report, _ = self.evaluer()
        self.assertEqual(code, 0)
        self.assertNotIn("secret", self.extract())
        self.assertTrue(report["avertissements"])

    def test_description_hors_projet_refusee(self):
        outside = self.root / "hors.md"
        outside.write_text("CDAE-AI: Oui", encoding="utf-8")
        for value in (str(outside), "../hors.md"):
            out, err = io.StringIO(), io.StringIO()
            argv = ["evaluer", "--projet", str(self.projet), "--issue", "HOM-1", "--description", value, "--laya-dir", str(self.skill)]
            with redirect_stdout(out), redirect_stderr(err):
                code = ce.main(argv)
            self.assertEqual(code, 2, value)
        self.assertFalse((self.projet / ".a-valider" / "HOM-1" / ce.OUTPUT_NAME).exists())

    def test_description_lien_symbolique_refusee(self):
        target = self.root / "cible.md"
        target.write_text("CDAE-AI: Oui", encoding="utf-8")
        link = self.projet / "lien.md"
        link.symlink_to(target)
        self.assertEqual(self.evaluer("--description", "lien.md")[0], 2)

    def test_projet_introuvable_et_issue_invalide(self):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(ce.main(["evaluer", "--projet", str(self.root / "absent")]), 2)
        self.assertEqual(self.evaluer(issue="../x")[0], 2)

    def test_limite_hors_bornes(self):
        self.assertEqual(self.evaluer("--limite", "10")[0], 2)

    def test_source_tronquee_signalee(self):
        self.write("README.md", "x" * 20000)
        _, report, _ = self.evaluer("--limite", "1000")
        self.assertTrue(any("tronquée" in w for w in report["avertissements"]))

    def test_aucun_extrait_dans_la_sortie(self):
        self.write("README.md", "phrase-unique-de-test\n")
        _, report, _ = self.evaluer()
        self.assertNotIn("phrase-unique-de-test", json.dumps(report) + json.dumps(self.output()))


class OutputTests(Base):
    def test_rejouable_remplace_le_verdict(self):
        self.evaluer()
        self.scenario(artefact([]))
        self.evaluer()
        self.assertEqual(self.output()["verdict"], "non")

    def test_aucune_ecriture_dans_la_description(self):
        before = (self.projet / ".a-valider" / "HOM-1" / "description.md").read_text(encoding="utf-8")
        self.evaluer()
        self.assertEqual((self.projet / ".a-valider" / "HOM-1" / "description.md").read_text(encoding="utf-8"), before)

    def test_sortie_dans_le_repertoire_de_relecture(self):
        _, report, _ = self.evaluer(issue="HOM-9")
        self.assertTrue(report["sortie"].endswith(".a-valider/HOM-9/verdict_cdae_ai.json"))

    def test_journal_echoue_sans_bloquer(self):
        data = json.loads((self.skill / "scenario.json").read_text())
        data["journal"] = 1
        (self.skill / "scenario.json").write_text(json.dumps(data), encoding="utf-8")
        _, report, _ = self.evaluer()
        self.assertEqual(report["verdict"], "oui")
        self.assertEqual(report["journal"], "code 1")


if __name__ == "__main__":
    unittest.main()
