"""Tests de `checklist_score.py` : `python3 -m unittest discover -s core/scripts/tests`."""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent
REPO = SCRIPTS.parents[1]
TEMPLATE = (REPO / "plugins" / "architecture-assistant" / "skills" / "architecture-solution-gabarits" / "gabarits"
            / "00-checklist-architecture.md")
sys.path.insert(0, str(SCRIPTS))

import checklist_score as cs  # noqa: E402
import peer_review as pr  # noqa: E402

ALICE = "11111111-1111-4111-8111-111111111111"
BOB = "22222222-2222-4222-8222-222222222222"
ISSUE = "HOM-1"
COLUMN = {"Cadrage": "Conformité", "Besoins (MoSCoW)": "Couverts / total", "Livrables": "Sections conformes",
          "Projets": "Conformité"}
DEFAULT = {"Cadrage": "conforme", "Besoins (MoSCoW)": "2 / 2", "Livrables": "7 / 7", "Projets": "conforme"}


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.projet = Path(self.tmp.name) / "odc"
        (self.projet / "documentation").mkdir(parents=True)
        self.n = 0
        self.facts: dict[str, dict[str, str]] = {}
        for name, (section, _) in cs.ELEMENTS.items():
            conf = "5 / 5 rôles" if name == cs.ARRIMAGES else DEFAULT[section]
            self.facts[name] = {"conf": conf, "rp": "non", "acc": "non", "pct": "80 %"}
        self.sections = {s: "80 %" for s in cs.SECTIONS}
        self.glob = "80 %"
        self.impacts([])

    # --- Fabrique du fichier d'état ------------------------------------------------------------------------------
    def render(self) -> str:
        out = ["# Checklist", "", f"**% global :** {self.glob}", ""]
        for section in cs.SECTIONS:
            out += [f"## {section} — {self.sections[section]}", "",
                    f"| Élément | {COLUMN[section]} | Revue pair | Acceptation humaine | % |", "| --- | --- | --- | --- | --- |"]
            for name, (sec, label) in cs.ELEMENTS.items():
                if sec == section:
                    f = self.facts[name]
                    out.append(f"| {label} | {f['conf']} | {f['rp']} | {f['acc']} | {f['pct']} |")
            out.append("")
        return "\n".join(out)

    def save(self) -> None:
        (self.projet / cs.STATE_FILE).write_text(self.render(), encoding="utf-8")

    def sync(self) -> dict:
        """Réécrit le fichier d'état avec les % calculés, puis recalcule."""
        self.save()
        _, out = self.calc()
        for name, item in out["elements"].items():
            self.facts[name]["pct"] = f"{item['pourcentage']} %"
        for section, item in out["sections"].items():
            self.sections[section] = f"{item['pourcentage']} %"
        self.glob = f"{out['global']['pourcentage']} %"
        self.save()
        return self.calc()[1]

    def impacts(self, packs: list[str] | None) -> None:
        path = self.projet / ".a-valider" / ISSUE / "impacts_securite.json"
        if packs is None:
            path.unlink(missing_ok=True)
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"impacts": [], "packs": [{"nom": p} for p in packs]}), encoding="utf-8")

    def peer(self, cmd: str, author: str, element: str) -> None:
        self.n += 1
        rec = self.projet / "exports" / f"c{self.n}.json"
        rec.parent.mkdir(exist_ok=True)
        rec.write_text(json.dumps({"id": f"c-{self.n:04d}", "author_type": "member", "author_id": author,
                                   "content": "relu"}), encoding="utf-8")
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            code = pr.main([cmd, "--projet", str(self.projet), "--issue", ISSUE, "--element", element,
                            "--annonce", str(rec.relative_to(self.projet))])
        self.assertEqual(code, 0)

    def calc(self, issue: str = ISSUE) -> tuple[int, dict]:
        return cs.compute(self.projet, issue)

    def main(self, *argv: str) -> tuple[int, dict | None, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cs.main(list(argv))
        return code, (json.loads(out.getvalue()) if out.getvalue() else None), err.getvalue()


class ArrondiTests(unittest.TestCase):
    def test_demi_superieur(self) -> None:
        self.assertEqual(cs.half_up(Fraction(165, 2)), 83)
        self.assertEqual(cs.half_up(Fraction(159, 2)), 80)
        self.assertEqual(cs.half_up(Fraction(1589, 20)), 79)
        self.assertEqual(round(82.5), 82)  # l'arrondi bancaire que le script écarte


class CalculTests(Base):
    def test_etat_coherent_code_0_et_gate_deblocable(self) -> None:
        self.sync()
        code, out = self.calc()
        self.assertEqual((code, out["ecarts"], out["non_evalues"]), (0, [], []))
        self.assertEqual(out["global"]["pourcentage"], 80)
        self.assertEqual(out["gate"]["verdict"], "deblocable")
        self.assertTrue(out["gate"]["decision_humaine_requise"])

    def test_bareme_avec_revue_pair_et_acceptation(self) -> None:
        self.peer("constater", ALICE, "livrable-das")
        self.peer("accepter", BOB, "livrable-das")
        self.facts["livrable-das"].update(rp="oui", acc="oui")
        out = self.sync()
        self.assertEqual(out["elements"]["livrable-das"]["pourcentage"], 100)
        self.assertEqual(out["sections"]["Livrables"]["pourcentage"], 84)

    def test_arrondi_au_demi_sur_un_element(self) -> None:
        self.facts["livrable-das"]["conf"] = "33 / 64"  # 41,25 → 41
        self.facts["livrable-logicielle"]["conf"] = "29 / 32"  # 72,5 → 73
        self.facts["livrable-donnees"]["conf"] = "13 / 16"  # 65
        out = self.sync()
        pct = {n: out["elements"][n]["pourcentage"] for n in ("livrable-das", "livrable-logicielle", "livrable-donnees")}
        self.assertEqual(pct, {"livrable-das": 41, "livrable-logicielle": 73, "livrable-donnees": 65})

    def test_conformes_au_dela_du_total(self) -> None:
        self.facts["besoins-affaires"]["conf"] = "33 / 32"
        self.save()
        _, out = self.calc()
        self.assertIn("conformes_au_dela_du_total", out["elements"]["besoins-affaires"]["motifs"])
        self.assertTrue(out["elements"]["besoins-affaires"]["non_evalue"])

    def test_section_arrondie_au_demi_superieur(self) -> None:
        # Cadrage seul : 80 ; Livrables (5) : 100, 80, 80, 80, 72,5 → 73 ⇒ moyenne 82,6 → 83.
        self.peer("constater", ALICE, "livrable-das")
        self.peer("accepter", BOB, "livrable-das")
        self.facts["livrable-das"].update(rp="oui", acc="oui")
        self.facts["livrable-infrastructure"]["conf"] = "29 / 32"  # 72,5 → 73
        out = self.sync()
        self.assertEqual(out["elements"]["livrable-infrastructure"]["pourcentage"], 73)
        self.assertEqual(out["sections"]["Livrables"]["pourcentage"], 83)

    def test_gate_au_seuil(self) -> None:
        # 14 éléments à 80, DAS à 80 × conformes / total + 10 (revue pair) : global = (1120 + DAS) / 15, arrondi.
        self.peer("constater", ALICE, "livrable-das")
        self.facts["livrable-das"]["rp"] = "oui"
        for conf, pct, verdict in (
            ("1 / 2", 78, "bloque"),        # DAS 50 ⇒ 1170 / 15 = 78
            ("39 / 64", 79, "bloque"),      # DAS 48,75 + 10 → 59 ⇒ 1179 / 15 = 78,6 → 79
            ("11 / 16", 79, "bloque"),      # DAS 65 ⇒ 1185 / 15 = 79
            ("23 / 32", 79, "bloque"),    # DAS 67,5 → 68 ⇒ 1188 / 15 = 79,2 → 79
            ("3 / 4", 79, "bloque"),        # DAS 70 ⇒ 1190 / 15 = 79,33 → 79
            ("49 / 64", 79, "bloque"),   # DAS 71,25 → 71 ⇒ 1191 / 15 = 79,4 → 79
            ("25 / 32", 80, "deblocable"),  # DAS 72,5 → 73 ⇒ 1193 / 15 = 79,53 → 80
            ("7 / 8", 80, "deblocable"),    # DAS 80 ⇒ 1200 / 15 = 80
        ):
            with self.subTest(conf=conf):
                self.facts["livrable-das"]["conf"] = conf
                out = self.sync()
                self.assertEqual((out["global"]["pourcentage"], out["gate"]["verdict"]), (pct, verdict))

    def test_un_element_non_evalue_bloque_le_gate(self) -> None:
        for name in cs.ELEMENTS:
            self.peer("constater", ALICE, name)
            self.facts[name]["rp"] = "oui"
        self.facts["livrable-donnees"]["conf"] = "0 / n"
        out = self.sync()
        self.assertGreaterEqual(out["global"]["pourcentage"], 80)
        self.assertEqual(out["gate"]["verdict"], "bloque")
        self.assertIn("non_evalue:livrable-donnees", out["gate"]["motifs"])


class FaitsTests(Base):
    def test_besoins_sans_objet_et_domaine_vide(self) -> None:
        self.facts["besoins-affaires"]["conf"] = "Sans objet"
        self.facts["besoins-solution"]["conf"] = "0 / 0"
        out = self.sync()
        self.assertEqual(out["elements"]["besoins-affaires"]["pourcentage"], 80)
        self.assertEqual(out["elements"]["besoins-solution"]["pourcentage"], 0)
        self.assertIn("domaine_sans_entree", out["elements"]["besoins-solution"]["motifs"])
        self.assertFalse(out["elements"]["besoins-solution"]["non_evalue"])

    def test_livrable_0_sur_n_non_evalue_et_gate_bloque(self) -> None:
        self.facts["livrable-donnees"]["conf"] = "0 / n"
        self.sync()
        code, out = self.calc()
        self.assertEqual(code, 1)
        self.assertEqual(out["non_evalues"], ["livrable-donnees"])
        self.assertEqual(out["gate"]["verdict"], "bloque")

    def test_total_nul_et_valeur_inconnue(self) -> None:
        self.facts["livrable-das"]["conf"] = "0 / 0"
        self.facts["cadrage"]["conf"] = "presque"
        self.facts["projet-couts"]["conf"] = "3 / 4"
        self.save()
        _, out = self.calc()
        self.assertIn("total_nul", out["elements"]["livrable-das"]["motifs"])
        self.assertEqual(set(out["non_evalues"]), {"livrable-das", "cadrage", "projet-couts"})

    def test_ligne_et_tableau_absents(self) -> None:
        self.save()
        path = self.projet / cs.STATE_FILE
        text = path.read_text(encoding="utf-8").replace("| Coûts |", "| Couts approximatifs |")
        path.write_text(text.replace("| Élément | Conformité | Revue pair | Acceptation humaine | % |\n| --- | --- | --- "
                                     "| --- | --- |\n| Cadrage", "Pas de tableau.\n\nCadrage"), encoding="utf-8")
        _, out = self.calc()
        self.assertIn("ligne_absente", out["elements"]["projet-couts"]["motifs"])
        self.assertIn("tableau_absent", out["elements"]["cadrage"]["motifs"])
        self.assertEqual(out["gate"]["verdict"], "bloque")

    def test_colonne_renommee_non_evaluee(self) -> None:
        self.save()
        path = self.projet / cs.STATE_FILE
        path.write_text(path.read_text(encoding="utf-8").replace("| Sections conformes |", "| Sections |"),
                        encoding="utf-8")
        _, out = self.calc()
        self.assertIn("colonne_absente", out["elements"]["livrable-das"]["motifs"])
        self.assertEqual(out["gate"]["verdict"], "bloque")

    def test_gabarit_initial_bloque(self) -> None:
        (self.projet / cs.STATE_FILE).write_text(TEMPLATE.read_text(encoding="utf-8"), encoding="utf-8")
        self.impacts(None)
        code, out = self.calc()
        self.assertEqual((code, out["global"]["pourcentage"], out["gate"]["verdict"]), (1, 0, "bloque"))
        self.assertEqual(set(out["non_evalues"]), {"livrable-logicielle", "livrable-donnees", "livrable-infrastructure"})
        self.assertEqual(out["loi25"], {"roles_arrimages": 6, "motif": "loi25_inconnue"})


class Loi25Tests(Base):
    def test_cinq_roles_sans_loi25(self) -> None:
        self.facts["projet-arrimages"]["conf"] = "4 / 5 rôles"
        out = self.sync()
        self.assertEqual(out["elements"]["projet-arrimages"]["pourcentage"], 64)
        self.assertEqual(out["ecarts"], [])

    def test_six_roles_avec_loi25(self) -> None:
        self.impacts(["owasp", "loi-25"])
        self.facts["projet-arrimages"]["conf"] = "5 / 5 rôles"
        out = self.sync()
        self.assertEqual(out["elements"]["projet-arrimages"]["pourcentage"], 67)
        self.assertEqual(out["elements"]["projet-arrimages"]["conformite"], "5 / 6 rôles")
        self.assertTrue(any("dénominateur" in e for e in out["ecarts"]))
        self.facts["projet-arrimages"]["conf"] = "6 / 6 rôles"
        out = self.sync()
        self.assertEqual((out["elements"]["projet-arrimages"]["pourcentage"], out["ecarts"]), (80, []))

    def test_fichier_absent_ou_illisible_six_roles(self) -> None:
        self.impacts(None)
        out = self.sync()
        self.assertEqual(out["loi25"]["motif"], "loi25_inconnue")
        self.assertEqual(out["elements"]["projet-arrimages"]["pourcentage"], 67)
        path = self.projet / ".a-valider" / ISSUE / "impacts_securite.json"
        path.write_text("{", encoding="utf-8")
        _, out = self.calc()
        self.assertEqual(out["loi25"]["roles_arrimages"], 6)

    def test_roles_au_dela_du_denominateur(self) -> None:
        self.facts["projet-arrimages"]["conf"] = "6 / 6 rôles"
        self.save()
        _, out = self.calc()
        self.assertTrue(out["elements"]["projet-arrimages"]["non_evalue"])


class RevuePairTests(Base):
    def test_colonne_oui_sans_constat_ecart_et_part_0(self) -> None:
        self.facts["livrable-das"]["rp"] = "oui"
        self.facts["livrable-das"]["pct"] = "90 %"
        self.save()
        code, out = self.calc()
        self.assertEqual(code, 1)
        self.assertEqual(out["elements"]["livrable-das"]["pourcentage"], 80)
        self.assertTrue(any("revue pair portée" in e for e in out["ecarts"]))

    def test_revue_pair_modifiee_hors_script_parts_a_0(self) -> None:
        self.peer("constater", ALICE, "livrable-das")
        self.facts["livrable-das"]["rp"] = "oui"
        self.sync()
        state = self.projet / ".a-valider" / ISSUE / pr.OUTPUT_NAME
        data = json.loads(state.read_text(encoding="utf-8"))
        data["elements"]["livrable-securite"] = dict(data["elements"]["livrable-das"])
        state.write_text(json.dumps(data), encoding="utf-8")
        code, out = self.calc()
        self.assertEqual(code, 1)
        self.assertEqual(out["elements"]["livrable-das"]["revue_pair"], 0)
        self.assertEqual(out["revue_pair"]["motif"], "non_evalue:fichier_modifie")

    def test_pair_egal_acceptant_part_0(self) -> None:
        self.peer("constater", ALICE, "livrable-das")
        self.peer("accepter", ALICE, "livrable-das")
        self.facts["livrable-das"].update(rp="non", acc="oui")
        out = self.sync()
        self.assertEqual(out["elements"]["livrable-das"]["pourcentage"], 90)
        self.assertEqual(out["ecarts"], [])


class AcceptationTests(Base):
    def test_oui_sans_acceptant_enregistre(self) -> None:
        self.facts["cadrage"]["acc"] = "oui"
        out = self.sync()
        item = out["elements"]["cadrage"]
        self.assertEqual((item["acceptation"], item["pourcentage"]), (0, 80))
        self.assertIn("acceptation_sans_acceptant", item["motifs"])
        self.assertTrue(any("sans acceptant" in e for e in out["ecarts"]))

    def test_non_apres_acceptation_enregistree(self) -> None:
        self.peer("accepter", BOB, "cadrage")
        out = self.sync()
        self.assertEqual(out["elements"]["cadrage"]["acceptation"], 0)
        self.assertEqual(out["ecarts"], [])

    def test_valeur_illisible(self) -> None:
        self.facts["cadrage"]["acc"] = "peut-être"
        self.save()
        _, out = self.calc()
        self.assertIn("acceptation_illisible", out["elements"]["cadrage"]["motifs"])
        self.assertTrue(out["elements"]["cadrage"]["non_evalue"])


class EcartTests(Base):
    def test_pourcentages_portes_differents(self) -> None:
        self.sync()
        self.facts["livrable-das"]["pct"] = "85 %"
        self.sections["Livrables"] = "90 %"
        self.glob = "95 %"
        self.save()
        code, out = self.calc()
        self.assertEqual(code, 1)
        joined = "\n".join(out["ecarts"])
        self.assertIn("Architecture de solution (DAS) : % porté 85 ≠ calculé 80 %", joined)
        self.assertIn("section Livrables : % porté 90 ≠ calculé 80 %", joined)
        self.assertIn("% global porté 95 ≠ calculé 80 %", joined)
        self.assertEqual(out["gate"]["verdict"], "deblocable")  # le gate porte sur le calcul, jamais sur le porté

    def test_sous_section_comparee(self) -> None:
        self.sync()
        path = self.projet / cs.STATE_FILE
        path.write_text(path.read_text(encoding="utf-8") + "\n### Arrimages — 40 %\n", encoding="utf-8")
        _, out = self.calc()
        self.assertTrue(any("Arrimages (sous-section)" in e for e in out["ecarts"]))

    def test_rien_n_est_ecrit(self) -> None:
        self.sync()
        before = {p: p.stat().st_mtime_ns for p in self.projet.rglob("*") if p.is_file()}
        self.calc()
        after = {p: p.stat().st_mtime_ns for p in self.projet.rglob("*") if p.is_file()}
        self.assertEqual(before, after)


    def test_aucun_repertoire_cree(self) -> None:
        self.save()
        self.calc("HOM-2")
        self.assertFalse((self.projet / ".a-valider" / "HOM-2").exists())

    def test_repertoire_de_relecture_en_lien_symbolique(self) -> None:
        self.peer("constater", ALICE, "livrable-das")
        self.facts["livrable-das"]["rp"] = "oui"
        self.save()
        os.symlink(self.projet / ".a-valider" / ISSUE, self.projet / ".a-valider" / "HOM-3")
        _, out = self.calc("HOM-3")
        self.assertEqual(out["elements"]["livrable-das"]["revue_pair"], 0)
        self.assertEqual(out["loi25"]["motif"], "loi25_inconnue")


class EntreeTests(Base):
    def test_fichier_absent_code_2(self) -> None:
        code, out, err = self.main("calculer", "--projet", str(self.projet), "--issue", ISSUE)
        self.assertEqual((code, out), (2, None))
        self.assertIn("introuvable", err)

    def test_lien_symbolique_refuse(self) -> None:
        target = Path(self.tmp.name) / "ailleurs.md"
        target.write_text(self.render(), encoding="utf-8")
        os.symlink(target, self.projet / cs.STATE_FILE)
        code, _, err = self.main("calculer", "--projet", str(self.projet), "--issue", ISSUE)
        self.assertEqual(code, 2)
        self.assertIn("refusé", err)

    def test_issue_invalide(self) -> None:
        self.save()
        code, _, _ = self.main("calculer", "--projet", str(self.projet), "--issue", "../x")
        self.assertEqual(code, 2)

    def test_cli_code_0_et_elements(self) -> None:
        self.save()
        code, out, _ = self.main("calculer", "--projet", str(self.projet), "--issue", ISSUE)
        self.assertEqual((code, out["gate"]["porte_sur"]), (0, "global"))
        code, out, _ = self.main("elements")
        self.assertEqual((code, len(out)), (0, 15))


if __name__ == "__main__":
    unittest.main()
