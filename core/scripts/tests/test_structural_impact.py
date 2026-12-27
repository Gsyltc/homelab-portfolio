"""Tests de `structural_impact.py` : `python3 -m unittest discover -s core/scripts/tests`.

La skill `laya` est remplacée par de faux scripts (même ligne de commande). Aucun réseau, aucun vrai service.
"""

from __future__ import annotations

import io
import json
import os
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
ADR = next((REPO / "decisions").glob("0139-*.md"))
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(REAL_SKILL))
sys.path.insert(0, str(HERE))

import laya_rules  # noqa: E402
import structural_impact as st  # noqa: E402
from test_security_impact import STUB_ENSURE, STUB_JOURNAL, STUB_MEASURE  # noqa: E402

CONTRACT = json.loads(st.CONTRACT.read_text(encoding="utf-8"))
QUESTIONS = list(CONTRACT["questions"])
DEMANDE = "Ajouter un export CSV des commandes dans l'écran existant.\n"


def artefact(yes: list[str], doubts: tuple[str, ...] = (), route: str | None = None) -> dict:
    return {"decision": {CONTRACT["regle"]["cle"]: list(yes), "doutes": list(doubts),
                         "route": route or ("review" if doubts else "auto"), "motif": "x"}, "preuve": {"reponses": {}}}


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
        self.write(".a-valider/HOM-1/demande.md", DEMANDE)
        self.scenario(artefact([]))

    def write(self, rel: str, text: str) -> Path:
        path = self.projet / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def scenario(self, result: dict | str, code: int = 0, etat: str = "deja_demarre") -> None:
        data = {"ensure": {"code": code, "etat": etat}, "artefacts": {"impact-structurant": result}, "journal": 0}
        (self.skill / "scenario.json").write_text(json.dumps(data), encoding="utf-8")

    def cmd(self, *argv: str, issue: str = "HOM-1") -> tuple[int, dict, str]:
        full = [argv[0], "--projet", str(self.projet), "--issue", issue, *argv[1:]]
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = st.main(full)
        return code, (json.loads(out.getvalue()) if out.getvalue() else {}), err.getvalue()

    def evaluer(self, *extra: str, laya: bool = True) -> tuple[int, dict, str]:
        argv = ["evaluer", "--demande", ".a-valider/HOM-1/demande.md", "--delai", "5"]
        if laya:
            argv += ["--laya-dir", str(self.skill)]
        return self.cmd(*argv, *extra)

    @property
    def out_path(self) -> Path:
        return self.projet / ".a-valider" / "HOM-1" / st.OUTPUT_NAME

    def output(self) -> dict:
        return json.loads(self.out_path.read_text(encoding="utf-8"))

    def calls(self) -> list[dict]:
        path = self.skill / "calls.jsonl"
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


class ContractTests(unittest.TestCase):
    def test_contrat_valide_pour_la_skill(self):
        rule = laya_rules.check_rule(CONTRACT)
        self.assertEqual(rule["type"], "tous_les_oui")
        self.assertEqual((CONTRACT["id"], CONTRACT["model"], CONTRACT["min_confidence"]), ("impact-structurant", "multilingual", 0.9))
        self.assertEqual(len(QUESTIONS), 19)
        self.assertEqual(list(CONTRACT["regle"]["valeurs"]), QUESTIONS)
        self.assertEqual(set(CONTRACT["intitules"]), set(QUESTIONS))

    def test_questions_sans_garde_de_preuve(self):
        for name, question in CONTRACT["questions"].items():
            self.assertNotIn("preuve", question, name)
            self.assertEqual(question["type"], "noul", name)
            self.assertTrue(question["instructions"].startswith("La demande ") and question["instructions"].endswith("?"), name)

    def test_correspondance_avec_l_adr(self):
        rows = dict(re.findall(r"^   \| `(\w+)` \| (.+?) \|$", ADR.read_text(encoding="utf-8"), re.M))
        self.assertEqual(list(rows), QUESTIONS)
        for name, text in rows.items():
            self.assertTrue(CONTRACT["questions"][name]["instructions"].endswith(text.split(" ", 1)[1]), name)

    def test_contrat_sans_secret_ni_workflow(self):
        self.assertNotRegex(st.CONTRACT.read_text(encoding="utf-8"), r"(?i)adr-\d|password=|secret=")


class VerdictTests(Base):
    def test_un_oui_donne_oui(self):
        self.scenario(artefact(["composante_logicielle", "risque"]))
        code, report, _ = self.evaluer()
        self.assertEqual(code, 0)
        self.assertEqual((report["verdict"], report["motif"], report["a_confirmer"]), ("Oui", "decision:composante_logicielle,risque", False))
        data = self.output()
        self.assertEqual(data["contrat"]["questions"], 19)
        self.assertEqual(data["service"]["mode"], "nominal")
        self.assertEqual([c["cmd"] for c in self.calls()], ["measure", "journal"])
        self.assertNotIn(DEMANDE.strip(), json.dumps(data, ensure_ascii=False))

    def test_tous_non_surs_donne_non(self):
        _, report, _ = self.evaluer()
        self.assertEqual((report["verdict"], report["motif"], report["a_confirmer"]), ("Non", "aucune_decision_touchee", False))

    def test_doute_donne_oui_a_confirmer(self):
        self.scenario(artefact([], doubts=("effort_cout",)))
        _, report, _ = self.evaluer()
        self.assertEqual((report["verdict"], report["motif"], report["a_confirmer"]), ("Oui", "doute:effort_cout", True))

    def test_route_review_sans_doute_donne_oui(self):
        self.scenario(artefact([], route="review"))
        _, report, _ = self.evaluer()
        self.assertEqual((report["verdict"], report["a_confirmer"]), ("Oui", True))
        self.assertTrue(report["motif"].startswith("non_evalue:route_"))

    def test_service_indisponible(self):
        self.scenario(artefact([]), code=1, etat="injoignable")
        _, report, _ = self.evaluer()
        self.assertEqual((report["verdict"], report["motif"], report["evalue"]), ("Oui", "non_evalue:service_indisponible", False))
        self.assertEqual(self.calls(), [])

    def test_skill_absente(self):
        _, report, _ = self.evaluer(laya=False)
        self.assertEqual((report["verdict"], report["motif"]), ("Oui", "non_evalue:service_indisponible"))

    def test_echec_ferme(self):
        self.scenario("echec")
        _, report, _ = self.evaluer()
        self.assertEqual((report["verdict"], report["motif"]), ("Oui", "non_evalue:echec_canal_laya"))

    def test_demande_vide(self):
        self.write(".a-valider/HOM-1/demande.md", "  \n")
        _, report, _ = self.evaluer()
        self.assertEqual((report["verdict"], report["motif"]), ("Oui", "non_evalue:sources_absentes"))
        self.assertEqual(self.calls(), [])

    def test_source_tronquee_donne_doute(self):
        self.write(".a-valider/HOM-1/cadrage.md", "x" * 30_000)
        _, report, _ = self.evaluer("--cadrage", ".a-valider/HOM-1/cadrage.md", "--limite", "2000")
        self.assertEqual((report["verdict"], report["motif"]), ("Oui", "doute:source_tronquee"))


class MonotonyTests(Base):
    def test_relance_ne_descend_jamais(self):
        self.scenario(artefact(["integration"]))
        self.evaluer()
        self.scenario(artefact([]))
        _, report, _ = self.evaluer()
        self.assertEqual((report["verdict"], report["decisions"]), ("Oui", ["integration"]))
        self.scenario(artefact(["securite"]))
        _, report, _ = self.evaluer()
        self.assertEqual(report["decisions"], ["integration", "securite"])
        self.assertEqual([h["action"] for h in self.output()["historique"]], ["evaluer"] * 3)

    def test_non_peut_monter_a_la_relance(self):
        self.evaluer()
        self.scenario(artefact(["infrastructure_cloud"]))
        self.write(".a-valider/HOM-1/cadrage.md", "Migration vers un autre fournisseur cloud.\n")
        _, report, _ = self.evaluer("--cadrage", ".a-valider/HOM-1/cadrage.md")
        self.assertEqual((report["verdict"], report["decisions"]), ("Oui", ["infrastructure_cloud"]))
        self.assertIn("Migration vers", self.calls()[-2]["doc"])

    def test_non_puis_non_evalue_donne_oui(self):
        self.evaluer()
        self.scenario(artefact([]), code=1, etat="injoignable")
        _, report, _ = self.evaluer()
        self.assertEqual((report["verdict"], report["a_confirmer"]), ("Oui", True))

    def test_relever(self):
        self.evaluer()
        code, report, _ = self.cmd("relever", "--categorie", "risque", "--motif", "risque fournisseur relevé au cadrage")
        self.assertEqual((code, report["verdict"], report["decisions"]), (0, "Oui", ["risque"]))
        self.assertEqual(self.output()["historique"][-1]["action"], "relever")

    def test_relever_categorie_inconnue(self):
        code, _, err = self.cmd("relever", "--categorie", "budget", "--motif", "x")
        self.assertEqual(code, 2)
        self.assertIn("catégorie inconnue", err)

    def test_abaisser_exige_une_reference(self):
        self.scenario(artefact(["effort_cout"]))
        self.evaluer()
        for ref in ("", "a b", "x", "../../etc"):
            code, _, _ = self.cmd("abaisser", "--reference", ref)
            self.assertEqual(code, 2, ref)
        self.assertEqual(self.output()["verdict"], "Oui")

    def test_abaisser_puis_relance(self):
        self.scenario(artefact(["effort_cout"]))
        self.evaluer()
        code, report, _ = self.cmd("abaisser", "--reference", "01a2b5ed-191b")
        self.assertEqual((code, report["verdict"], report["motif"], report["ecartees"]), (0, "Non", "abaisse_par_humain:01a2b5ed-191b", ["effort_cout"]))
        _, report, _ = self.evaluer()
        self.assertEqual(report["verdict"], "Non", "même catégorie écartée par l'humain")
        self.scenario(artefact([]), code=1, etat="injoignable")
        _, report, _ = self.evaluer()
        self.assertEqual(report["verdict"], "Non")
        self.assertTrue(report["avertissements"])
        self.scenario(artefact(["effort_cout", "securite"]))
        _, report, _ = self.evaluer()
        self.assertEqual((report["verdict"], report["decisions"]), ("Oui", ["securite"]))

    def test_abaisser_sans_fichier(self):
        code, _, err = self.cmd("abaisser", "--reference", "c-123")
        self.assertEqual(code, 2)
        self.assertIn("absent", err)


class ConfirmTests(Base):
    def test_confirmer_un_oui_a_confirmer(self):
        self.scenario(artefact([], doubts=("risque",)))
        self.evaluer()
        code, report, _ = self.cmd("confirmer", "--reference", "c-42")
        self.assertEqual((code, report["verdict"], report["a_confirmer"]), (0, "Oui", False))
        self.assertEqual(self.output()["historique"][-1]["reference"], "c-42")

    def test_relance_apres_confirmer_sans_nouveau_doute(self):
        self.scenario(artefact([], doubts=("risque",)))
        self.evaluer()
        self.cmd("confirmer", "--reference", "c-42")
        self.scenario(artefact([]))
        _, report, _ = self.evaluer()
        self.assertEqual((report["verdict"], report["a_confirmer"]), ("Oui", False))
        self.scenario(artefact([], doubts=("securite",)))
        _, report, _ = self.evaluer()
        self.assertEqual((report["verdict"], report["a_confirmer"]), ("Oui", True))

    def test_historique_borne_meme_avec_entrees_humaines(self):
        self.scenario(artefact([]))
        self.evaluer()
        data = self.output()
        data["historique"] = [{"action": "confirmer", "reference": f"c-{i}"} for i in range(st.MAX_HISTORY + 5)]
        st.write_output(self.out_path, data)
        self.evaluer()
        history = self.output()["historique"]
        self.assertEqual([h["action"] for h in history].count("evaluer"), 0)
        self.assertEqual(len(history), st.MAX_HISTORY + 5)

    def test_confirmer_refuse_hors_a_confirmer(self):
        self.scenario(artefact(["risque"]))
        self.evaluer()
        self.assertEqual(self.cmd("confirmer", "--reference", "c-42")[0], 2)
        self.assertEqual(self.cmd("confirmer", "--reference", "a b")[0], 2)

    def test_entrees_humaines_jamais_evincees(self):
        self.scenario(artefact(["risque"]))
        self.evaluer()
        self.cmd("abaisser", "--reference", "c-1")
        for _ in range(st.MAX_HISTORY + 5):
            self.cmd("relever", "--categorie", "securite", "--motif", "boucle")
        history = self.output()["historique"]
        self.assertLessEqual(len(history), st.MAX_HISTORY + 1)
        self.assertIn("abaisser", [h["action"] for h in history])


class ReadTests(Base):
    def test_lire_sortie_refusee(self):
        (self.projet / ".a-valider" / "HOM-2").symlink_to(self.root)
        code, report, _ = self.cmd("lire", issue="HOM-2")
        self.assertEqual((code, report["verdict"], report["motif"]), (1, "Oui", "non_evalue:sortie_refusee"))

    def test_lire(self):
        self.scenario(artefact(["modele_donnees"]))
        self.evaluer()
        code, report, _ = self.cmd("lire")
        self.assertEqual((code, report["verdict"]), (0, "Oui"))

    def test_lire_absent(self):
        code, report, _ = self.cmd("lire")
        self.assertEqual((code, report["verdict"], report["motif"]), (1, "Oui", "non_evalue:fichier_absent"))

    def test_fichier_modifie_a_la_main(self):
        self.scenario(artefact(["securite"]))
        self.evaluer()
        data = self.output()
        data.update({"verdict": "Non", "decisions": []})
        self.out_path.write_text(json.dumps(data), encoding="utf-8")
        code, report, _ = self.cmd("lire")
        self.assertEqual((code, report["verdict"], report["motif"]), (1, "Oui", "non_evalue:fichier_modifie"))
        code, _, err = self.evaluer()
        self.assertEqual(code, 2)
        self.assertIn("fichier_modifie", err)


class SafetyTests(Base):
    def test_demande_hors_projet(self):
        (self.root / "dehors.md").write_text("x", encoding="utf-8")
        code, _, _ = self.cmd("evaluer", "--demande", str(self.root / "dehors.md"))
        self.assertEqual(code, 2)
        self.assertFalse(self.out_path.exists())

    def test_demande_lien_symbolique(self):
        (self.root / "dehors.md").write_text("x", encoding="utf-8")
        os.symlink(self.root / "dehors.md", self.projet / "lien.md")
        code, _, _ = self.cmd("evaluer", "--demande", "lien.md")
        self.assertEqual(code, 2)

    def test_sortie_lien_symbolique(self):
        cible = self.root / "cible.json"
        os.symlink(cible, self.out_path)
        code, _, _ = self.evaluer()
        self.assertEqual(code, 2)
        self.assertFalse(cible.exists())

    def test_tmp_lien_symbolique_non_suivi(self):
        cible = self.root / "cible.txt"
        os.symlink(cible, self.out_path.with_name(st.OUTPUT_NAME + ".tmp"))
        code, _, _ = self.evaluer()
        self.assertEqual(code, 0)
        self.assertFalse(cible.exists())
        self.assertFalse(list(self.out_path.parent.glob(f".{st.OUTPUT_NAME}.*.tmp")))

    def test_issue_invalide(self):
        code, _, _ = self.cmd("evaluer", "--demande", "x", issue="../x")
        self.assertEqual(code, 2)

    def test_motif_relever_borne(self):
        code, _, _ = self.cmd("relever", "--categorie", "risque", "--motif", "x" * 201)
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
