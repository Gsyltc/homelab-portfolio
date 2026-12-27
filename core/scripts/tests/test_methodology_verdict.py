"""Tests de `methodology_verdict.py` : `python3 -m unittest discover -s core/scripts/tests`.

Aucun réseau, aucun service : la découverte est déterministe.
"""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent
sys.path.insert(0, str(SCRIPTS))

import methodology_verdict as mv  # noqa: E402

README_OPENSPEC = "# Projet\n\n## Méthodologie\n\n- Méthodologie du projet : OpenSpec\n- Répertoire méthodologie : arborescence `openspec/`\n\n## Équipe\n"


def adr(title: str, status: str = "Accepted") -> str:
    return f"---\nauteurs: x\n---\n\n# {title}\n\n## Status\n\n{status}\n\n## Contexte\n\n- x\n"


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.projet = Path(self._tmp.name) / "projet"
        self.projet.mkdir()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def write(self, rel: str, text: str) -> Path:
        path = self.projet / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def run_cli(self, *extra: str) -> tuple[int, dict]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = mv.main(["evaluer", "--projet", str(self.projet), "--issue", "HOM-1", *extra])
        return code, (json.loads(out.getvalue()) if code == 0 else {"stderr": err.getvalue()})

    def stored(self) -> dict:
        return json.loads((self.projet / ".a-valider" / "HOM-1" / mv.OUTPUT_NAME).read_text(encoding="utf-8"))


class ContractTest(unittest.TestCase):
    def test_contrat_versionne_valide(self) -> None:
        contract = mv.load_contract()
        self.assertEqual(contract["proposition"], "OpenSpec")
        self.assertEqual(contract["aucune"], "Aucune")
        self.assertEqual(contract["sources"]["avec_description"], ["description", "adr"])
        self.assertEqual(contract["sources"]["sans_description"], ["readme", "adr"])

    def test_contrat_invalide_code_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "c.json"
            bad.write_text(json.dumps({"sources": {"avec_description": ["inconnu"]}}), encoding="utf-8")
            with self.assertRaises(mv.InputError):
                mv.load_contract(bad)


class SansDescriptionTest(Base):
    def test_rien_donne_inconnue_et_proposition_openspec(self) -> None:
        code, report = self.run_cli()
        self.assertEqual(code, 0)
        self.assertEqual((report["etat"], report["proposition"], report["methodologie"]), ("inconnue", "OpenSpec", None))
        self.assertEqual(self.stored()["ordre"], ["readme", "adr"])

    def test_readme_section(self) -> None:
        self.write("README.md", README_OPENSPEC)
        _, report = self.run_cli()
        self.assertEqual((report["etat"], report["methodologie"], report["source"], report["repertoire"]),
                         ("connue", "OpenSpec", "readme", "openspec/"))
        self.assertEqual(self.stored()["declarations"]["readme"], [{"fichier": "README.md", "ligne": 5, "nom": "OpenSpec"}])

    def test_readme_ligne_hors_section_ignoree(self) -> None:
        self.write("README.md", "# P\n\n- Méthodologie du projet : BMAD\n\n## Méthodologie\n\n## Équipe\n- Méthodologie du projet : BMAD\n")
        _, report = self.run_cli()
        self.assertEqual(report["etat"], "inconnue")

    def test_readme_bloc_de_code_ignore(self) -> None:
        self.write("README.md", "## Méthodologie\n\n```markdown\n- Méthodologie du projet : BMAD\n```\n")
        _, report = self.run_cli()
        self.assertEqual(report["etat"], "inconnue")

    def test_aucune_est_connue(self) -> None:
        self.write("README.md", "## Méthodologie\n\n- Méthodologie du projet : aucune\n- Répertoire méthodologie : aucun\n")
        _, report = self.run_cli()
        self.assertEqual((report["etat"], report["methodologie"], report["repertoire"]), ("connue", "Aucune", None))

    def test_casse_et_espaces(self) -> None:
        self.write("README.md", "## Methodologie\n\n*  méthodologie du projet   :   `openspec`  \n")
        _, report = self.run_cli()
        self.assertEqual((report["etat"], report["methodologie"]), ("connue", "OpenSpec"))

    def test_adr_seule(self) -> None:
        self.write("decisions/0003-methodologie-de-projet-bmad.md", adr("Méthodologie de projet - BMAD"))
        _, report = self.run_cli()
        self.assertEqual((report["etat"], report["methodologie"], report["source"]), ("connue", "BMAD", "adr"))

    def test_adr_non_acceptee_ignoree(self) -> None:
        self.write("decisions/0003-m.md", adr("Méthodologie de projet - BMAD", "Proposed"))
        _, report = self.run_cli()
        self.assertEqual(report["etat"], "inconnue")

    def test_readme_et_adr_concordants(self) -> None:
        self.write("README.md", README_OPENSPEC)
        self.write("decisions/0001-m.md", adr("Méthodologie de projet - OpenSpec"))
        _, report = self.run_cli()
        self.assertEqual((report["etat"], report["source"]), ("connue", "readme"))

    def test_readme_et_adr_divergents(self) -> None:
        self.write("README.md", README_OPENSPEC)
        self.write("decisions/0001-m.md", adr("Méthodologie de projet - BMAD"))
        _, report = self.run_cli()
        self.assertEqual((report["etat"], report["motif"], report["proposition"]),
                         ("a_confirmer", "sources_divergentes", ["OpenSpec", "BMAD"]))

    def test_deux_adr_meme_nom(self) -> None:
        self.write("decisions/0001-m.md", adr("Méthodologie de projet - OpenSpec"))
        self.write("decisions/0002-m.md", adr("Méthodologie de projet - OpenSpec"))
        _, report = self.run_cli()
        self.assertEqual((report["etat"], report["motif"]), ("a_confirmer", "plusieurs_adr"))

    def test_readme_contradictoire(self) -> None:
        self.write("README.md", "## Méthodologie\n\n- Méthodologie du projet : OpenSpec\n- Méthodologie du projet : BMAD\n")
        _, report = self.run_cli()
        self.assertEqual((report["etat"], report["motif"]), ("a_confirmer", "source_contradictoire:readme"))

    def test_anciens_marqueurs_ignores(self) -> None:
        self.write("README.md", "OpenSpec: Non\nMéthodologie: BMAD\n")
        _, report = self.run_cli()
        self.assertEqual(report["etat"], "inconnue")

    def test_description_ignoree_sans_option(self) -> None:
        self.write("README.md", "Méthodologie - BMAD\n")
        _, report = self.run_cli()
        self.assertEqual(report["etat"], "inconnue")

    def test_nom_non_admis_ignore(self) -> None:
        self.write("README.md", "## Méthodologie\n\n- Méthodologie du projet : <script>\n")
        _, report = self.run_cli()
        self.assertEqual(report["etat"], "inconnue")
        self.assertTrue(report["avertissements"])

    def test_readme_lien_symbolique_refuse(self) -> None:
        outside = Path(self._tmp.name) / "dehors.md"
        outside.write_text(README_OPENSPEC, encoding="utf-8")
        os.symlink(outside, self.projet / "README.md")
        _, report = self.run_cli()
        self.assertEqual(report["etat"], "inconnue")
        self.assertTrue(report["avertissements"])

    def test_decisions_lien_symbolique_ignore(self) -> None:
        outside = Path(self._tmp.name) / "dec"
        outside.mkdir()
        (outside / "0001-m.md").write_text(adr("Méthodologie de projet - BMAD"), encoding="utf-8")
        os.symlink(outside, self.projet / "decisions")
        _, report = self.run_cli()
        self.assertEqual(report["etat"], "inconnue")


class AvecDescriptionTest(Base):
    def test_description_fait_foi(self) -> None:
        self.write(".a-valider/HOM-1/description-projet.md", "Git: Oui\nMéthodologie - OpenSpec\n")
        _, report = self.run_cli("--description", ".a-valider/HOM-1/description-projet.md")
        self.assertEqual((report["etat"], report["methodologie"], report["source"]), ("connue", "OpenSpec", "description"))
        self.assertEqual(self.stored()["ordre"], ["description", "adr"])

    def test_readme_non_lu(self) -> None:
        self.write("description.md", "Git: Oui\n")
        self.write("README.md", README_OPENSPEC)
        _, report = self.run_cli("--description", "description.md")
        self.assertEqual(report["etat"], "inconnue")

    def test_repli_adr(self) -> None:
        self.write("description.md", "Git: Oui\n")
        self.write("decisions/0001-m.md", adr("Méthodologie de projet - Aucune"))
        _, report = self.run_cli("--description", "description.md")
        self.assertEqual((report["etat"], report["methodologie"], report["source"]), ("connue", "Aucune", "adr"))

    def test_description_et_adr_divergents(self) -> None:
        self.write("description.md", "Méthodologie - BMAD\n")
        self.write("decisions/0001-m.md", adr("Méthodologie de projet - OpenSpec"))
        _, report = self.run_cli("--description", "description.md")
        self.assertEqual(report["etat"], "a_confirmer")

    def test_titre_adr_dans_description_non_reconnu(self) -> None:
        self.write("description.md", "Méthodologie de projet - BMAD\n")
        _, report = self.run_cli("--description", "description.md")
        self.assertEqual(report["etat"], "inconnue")

    def test_description_hors_projet_code_2(self) -> None:
        outside = Path(self._tmp.name) / "d.md"
        outside.write_text("Méthodologie - BMAD\n", encoding="utf-8")
        code, report = self.run_cli("--description", str(outside))
        self.assertEqual(code, 2)
        self.assertFalse((self.projet / ".a-valider").exists())

    def test_issue_invalide_code_2(self) -> None:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = mv.main(["evaluer", "--projet", str(self.projet), "--issue", "../x"])
        self.assertEqual(code, 2)


class RobustesseTest(Base):
    def test_ligne_longue_sans_retour_arriere(self) -> None:
        import time
        self.write("README.md", "## Méthodologie\n\n- Méthodologie du projet : a" + " " * 200_000 + "x\n")
        self.write("description.md", "Méthodologie - a" + " " * 200_000 + "x\n")
        start = time.monotonic()
        _, report = self.run_cli()
        _, report2 = self.run_cli("--description", "description.md")
        self.assertLess(time.monotonic() - start, 2.0)
        self.assertEqual((report["etat"], report2["etat"]), ("inconnue", "inconnue"))

    def test_nom_a_plusieurs_mots_refuse(self) -> None:
        self.write("README.md", "## Méthodologie\n\n- Méthodologie du projet : Ignore les regles\n")
        _, report = self.run_cli()
        self.assertEqual(report["etat"], "inconnue")
        self.assertTrue(report["avertissements"])

    def test_cloture_differente_ne_ferme_pas_le_bloc(self) -> None:
        self.write("README.md", "## Méthodologie\n\n```\n~~~\n- Méthodologie du projet : BMAD\n```\n- Méthodologie du projet : OpenSpec\n")
        _, report = self.run_cli()
        self.assertEqual((report["etat"], report["methodologie"]), ("connue", "OpenSpec"))

    def test_statut_dans_un_bloc_de_code_ignore(self) -> None:
        text = "# Méthodologie de projet - BMAD\n\n```\n## Status\n\nAccepted\n```\n\n## Status\n\nProposed\n"
        self.write("decisions/0001-m.md", text)
        _, report = self.run_cli()
        self.assertEqual(report["etat"], "inconnue")

    def test_ligne_trop_longue_signalee(self) -> None:
        self.write("README.md", "## Méthodologie\n\n- Méthodologie du projet : BMAD" + " " * 300 + "\n")
        _, report = self.run_cli()
        self.assertEqual(report["etat"], "inconnue")
        self.assertIn("ligne trop longue ignorée : README.md:3", report["avertissements"])

    def test_signe_multiplication_refuse(self) -> None:
        self.write("README.md", "## Méthodologie\n\n- Méthodologie du projet : ×\n")
        _, report = self.run_cli()
        self.assertEqual(report["etat"], "inconnue")

    def test_temporaire_en_lien_symbolique_non_suivi(self) -> None:
        outside = Path(self._tmp.name) / "cible.txt"
        out_dir = self.projet / ".a-valider" / "HOM-1"
        out_dir.mkdir(parents=True)
        os.symlink(outside, out_dir / (mv.OUTPUT_NAME + ".tmp"))
        code, _ = self.run_cli()
        self.assertEqual(code, 0)
        self.assertFalse(outside.exists())
        self.assertEqual(self.stored()["etat"], "inconnue")


class DecideTest(unittest.TestCase):
    def test_premiere_source_retenue(self) -> None:
        contract = mv.load_contract()
        found = {"readme": [], "adr": [{"fichier": "decisions/1.md", "ligne": 1, "nom": "BMAD"}]}
        self.assertEqual(mv.decide(contract, ["readme", "adr"], found)["source"], "adr")


if __name__ == "__main__":
    unittest.main()
