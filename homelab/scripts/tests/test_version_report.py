"""Tests de `version_report.py` : `python3 -m unittest discover -s homelab/scripts/tests`."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sensors"))

import version_report  # noqa: E402
from version_impact_acceptance import check  # noqa: E402


def analyse(halt=False, enjeux=(), **rapport) -> dict:
    service = {"nom": "app", "cle": "VERSION", "actuelle": "1.0.0", "visee": "1.2.0", "versions_lues": ["1.1.0", "1.2.0"]}
    return {"version_cible": "1.2.0", "controles": [], "enjeux": list(enjeux), "halt": halt,
            "rapport": {"type": "Docker Swarm", "services": [service], "diff_variables": "realise", **rapport}}


class TestVersionReport(unittest.TestCase):
    def test_sans_enjeu(self):
        out = version_report.render(analyse())
        self.assertIn("✅ **AUCUN breaking change détecté**", out)
        self.assertIn("**Versions lues** : 1.1.0, 1.2.0", out)
        self.assertNotIn("Enjeux à accepter", out)

    def test_variables_et_securite(self):
        out = version_report.render(analyse(True, ["variable_env", "impact_securite"], recommandation="Accepter.",
                                            variables=[{"nom": "A", "etat": "ajoutee"}]))
        self.assertIn("`A` ajoutée → action : ajouter la clé", out)
        self.assertIn("- `impact_securite`", out)
        self.assertIn("`security-patch`, après l'acceptation", out)

    def test_halt_sans_changement_n_affiche_pas_aucun(self):
        out = version_report.render(analyse(True, ["source_incomplete"], recommandation="Compléter les sources."))
        self.assertNotIn("AUCUN", out)
        self.assertIn("analyse bloquée", out)

    def test_effet_d_un_refus_annonce_sur_halt_seulement(self):
        halted = version_report.render(analyse(True, ["source_incomplete"], recommandation="Compléter les sources."))
        self.assertIn(version_report.REFUSAL_NOTICE, halted)
        self.assertNotIn(version_report.REFUSAL_NOTICE, version_report.render(analyse()))

    def test_donnees_incoherentes_refusees(self):
        variable = [{"nom": "A", "etat": "ajoutee"}]
        cases = (analyse(variables=variable), analyse(True, ["rupture"], variables=variable, recommandation="x"),
                 analyse(True, ["rupture"]), analyse(True), analyse(False, ["rupture"]),
                 analyse(changements=[{"changement": "a\n## b", "action": "c"}]), analyse(type="autre"),
                 analyse(services=[]), {"halt": False}, analyse(True, ["variable_env"], recommandation="x"),
                 {**analyse(), "version_cible": "3.3.3"},
                 analyse(True, ["variable_env"], recommandation="x", variables=[{"nom": "B\n", "etat": "ajoutee"}]))
        for data in cases:
            with self.subTest(data=data):
                with self.assertRaises(ValueError):
                    version_report.render(data)

    def test_diff_indisponible_jamais_presente_comme_aucun_changement(self):
        out = version_report.render(analyse(diff_variables="indisponible"))
        self.assertNotIn("✅", out)
        self.assertIn("diff indisponible", out)

    def test_charges_d_injection_refusees(self):
        for text in ("MENTION://agent/x", "Mention://member/x", "[a](b)", "![a](b)", "<img>", "a`b", "HTTPS://x"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    version_report.render(analyse(True, ["rupture"], recommandation="x",
                                                  changements=[{"changement": text, "action": "y"}]))
        with self.assertRaises(ValueError):
            version_report.render(analyse(True, ["a`[x](y)"], recommandation="x"))

    def test_motif_sans_enjeu_refuse(self):
        for motif in ("impact_securite", "variable_env", "pre_version", "source_vide", "rupture_declaree"):
            with self.subTest(motif=motif):
                data = analyse(True, ["migration"], recommandation="x", changements=[{"changement": "a", "action": "b"}])
                data["controles"] = [motif]
                self.assertTrue(any(f"le motif {motif}" in g for g in check(data)))

    def test_versions_lues_reprennent_les_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "s.json")
            for versions, ok in ((["1.1.0", "1.2.0"], True), (["1.2.0"], False)):
                path.write_text(json.dumps({"actuelle": "1.0.0", "visee": "1.2.0", "versions": [{"version": v} for v in versions]}))
                if ok:
                    version_report.check_sources(analyse(diff_variables="indisponible"), [str(path)])
                else:
                    with self.assertRaises(ValueError):
                        version_report.check_sources(analyse(diff_variables="indisponible"), [str(path)])

    def test_diff_des_variables_repris_des_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "a").write_text("A=1\n")
            Path(tmp, "b").write_text("A=1\nB=2\n")
            path = Path(tmp, "s.json")
            sources = {"actuelle": "1.0.0", "visee": "1.2.0", "versions": [{"version": "1.1.0"}, {"version": "1.2.0"}]}
            variables = [{"nom": "B", "etat": "ajoutee"}]
            halted = analyse(True, ["variable_env"], recommandation="x", variables=variables)
            for declared, data, ok in ((None, analyse(), False), (None, analyse(diff_variables="indisponible"), True),
                                       ({"actuelle": "a", "visee": "b"}, analyse(), False),
                                       ({"actuelle": "a", "visee": "b"}, halted, True)):
                with self.subTest(declared=declared, data=data["rapport"]):
                    path.write_text(json.dumps({**sources, "declaratif": declared}))
                    if ok:
                        version_report.check_sources(data, [str(path)])
                    else:
                        with self.assertRaises(ValueError):
                            version_report.check_sources(data, [str(path)])

    def test_acceptation_nomme_chaque_version_visee(self):
        data = analyse(True, ["source_incomplete"], recommandation="x")
        data["rapport"]["services"].append({"nom": "b", "cle": "VERSION_B", "actuelle": "2.0.0", "visee": "2.1.0", "versions_lues": ["2.1.0"]})
        data |= {"blocage": {"commentaire": "c-1", "date": "2026-12-12T10:00:00Z"},
                 "acceptation": {"par": {"nom": "H", "type": "humain"}, "commentaire": "c-2", "date": "2026-12-12T11:00:00Z",
                                 "version": "1.2.0", "enjeux": ["source_incomplete"]}}
        self.assertTrue(any("acceptation.versions" in g for g in check(data)))
        data["acceptation"]["versions"] = ["1.2.0", "2.1.0"]
        self.assertEqual(check(data), [])

    def test_le_capteur_controle_le_bloc_rapport(self):
        self.assertEqual(check(analyse()), [])
        self.assertTrue(check({k: v for k, v in analyse().items() if k != "rapport"}))
        self.assertTrue(check(analyse(variables=[{"nom": "A", "etat": "ajoutee"}])))


if __name__ == "__main__":
    unittest.main()
