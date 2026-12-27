"""Tests du sensor `version-impact-checks` : `python3 -m unittest discover -s homelab/scripts/tests`."""

from __future__ import annotations

import json
import os
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("SENSORS_SOURCE_COMMIT", "test")

import sensor  # noqa: E402
from sensorlib.common import OK, UNAVAILABLE  # noqa: E402
from test_sensors import Project, fire, verdict  # noqa: E402


class TestVersionImpactChecks(unittest.TestCase):
    def setUp(self):
        self.p = Project()
        self.ok = self.p.write("sources/ok.md", "## 2.0.0\n- Correctifs divers.\n")

    def tearDown(self):
        self.p.cleanup()

    def entry(self, version: str, release: str | None = None, changelog: str | None = "") -> dict:
        return {"version": version, "release": release or self.ok, "changelog": self.ok if changelog == "" else changelog}

    def run_raw(self, data) -> dict:
        base = str(self.p.root / "sources") + os.sep
        text = data if isinstance(data, str) else json.dumps(data)
        path = self.p.write("sources/sources.json", text.replace(base, ""))
        with mock.patch.dict(os.environ, {"VERSION_SOURCES_FILE": path}):
            return fire(self.p.root, "version-impact-checks", [])

    def run_with(self, VERSION_TARGET="2.0.0", RELEASE_NOTES_FILE="", CHANGELOG_FILE="", declaratif=None, versions=None) -> dict:
        release = self.ok if RELEASE_NOTES_FILE == "" else (RELEASE_NOTES_FILE or " ")
        changelog = self.ok if CHANGELOG_FILE == "" else CHANGELOG_FILE
        versions = versions or [{"version": VERSION_TARGET, "release": release, "changelog": changelog}]
        return self.run_raw({"actuelle": "0.9.0", "visee": VERSION_TARGET, "versions": versions, "declaratif": declaratif})

    def motifs(self, **values) -> list[str]:
        rep = self.run_with(**values)
        self.assertEqual(verdict(rep), OK)
        summary = rep["results"][0]["summary"]
        self.assertTrue(summary.startswith("constat : halt = "), summary)
        return summary.split("motifs : ")[1].rstrip(")").split(", ") if "motifs : " in summary else []

    def test_aucun_motif(self):
        self.assertEqual(self.motifs(VERSION_TARGET="2.0.0", RELEASE_NOTES_FILE=self.ok, CHANGELOG_FILE=self.ok), [])

    def test_rupture_declaree_dans_une_source(self):
        for text in ("BREAKING CHANGE: api", "Breaking-changes\n", "breaking_change", "breaking * change"):
            with self.subTest(text=text):
                notes = self.p.write("sources/notes.md", text)
                self.assertEqual(self.motifs(VERSION_TARGET="2.0.0", RELEASE_NOTES_FILE=notes, CHANGELOG_FILE=self.ok),
                                 ["rupture_declaree"])
        notes = self.p.write("sources/notes.md", "Breaking changes")
        self.assertEqual(self.motifs(VERSION_TARGET="2.0.0", RELEASE_NOTES_FILE=self.ok, CHANGELOG_FILE=notes),
                         ["rupture_declaree"])

    def test_regex_lue_dans_le_contrat(self):
        pattern = json.loads((Path(sensor.__file__).resolve().parent / "decisions" / "version-impact"
                              / "version-impact.questions.json").read_text(encoding="utf-8"))["questions"]["rupture_declaree"]["preuve"]
        self.assertEqual(pattern, r"breaking[\s_*-]{0,4}changes?")

    def test_suffixe_de_pre_version(self):
        for version in ("2.0.0-rc.1", "2.0.0-RC1", "v2.0.0-beta", "2.0-alpha.3", "1.0.0-nightly", "3.0.0-preview2", "1.2.3-dev"):
            with self.subTest(version=version):
                self.assertEqual(self.motifs(VERSION_TARGET=version, RELEASE_NOTES_FILE=self.ok, CHANGELOG_FILE=self.ok),
                                 ["pre_version"])

    def test_variantes_d_image_ne_sont_pas_des_pre_versions(self):
        for version in ("2.0.0", "1.27-alpine", "1.0.0-prefixed", "1.0.0-develop", "2.0.0+build5"):
            with self.subTest(version=version):
                self.assertEqual(self.motifs(VERSION_TARGET=version, RELEASE_NOTES_FILE=self.ok, CHANGELOG_FILE=self.ok), [])

    def test_source_introuvable_vide_ou_tronquee_est_un_halt(self):
        empty = self.p.write("sources/empty.md", "  \n")
        big = self.p.write("sources/big.md", "x" * 50_001)
        cases = (
            ({"RELEASE_NOTES_FILE": str(self.p.root / "absent.md")}, "source_introuvable"),
            ({"RELEASE_NOTES_FILE": None}, "source_introuvable"),
            ({"CHANGELOG_FILE": str(self.p.root / "sources")}, "source_introuvable"),
            ({"RELEASE_NOTES_FILE": empty}, "source_vide"),
            ({"CHANGELOG_FILE": big}, "source_tronquee"),
        )
        for sources, motif in cases:
            with self.subTest(sources=sources):
                self.assertEqual(self.motifs(**sources), [motif])

    def test_lien_symbolique_refuse(self):
        link = self.p.root / "sources" / "link.md"
        link.symlink_to(self.ok)
        self.assertEqual(self.motifs(RELEASE_NOTES_FILE=str(link)), ["source_introuvable"])

    def test_changelog_absent_declare(self):
        self.assertEqual(self.motifs(CHANGELOG_FILE=None), [])

    def test_version_intermediaire_controlee(self):
        notes = self.p.write("sources/inter.md", "BREAKING CHANGE\n")
        self.assertEqual(self.motifs(versions=[self.entry("1.0.0", notes), self.entry("2.0.0")]), ["rupture_declaree"])

    def test_identifiant_de_securite(self):
        for text in ("Fix CVE-2026-12345.", "See GHSA-abcd-2345-wxyz"):
            with self.subTest(text=text):
                notes = self.p.write("sources/sec.md", text)
                self.assertEqual(self.motifs(RELEASE_NOTES_FILE=notes), ["impact_securite"])

    def test_chemins_hors_du_repertoire_refuses(self):
        outside = self.p.write("dehors.md", "texte")
        for value in (outside, "../dehors.md"):
            with self.subTest(value=value):
                self.assertEqual(self.motifs(RELEASE_NOTES_FILE=value), ["source_introuvable"])

    def test_variables_du_fichier_declaratif(self):
        before = self.p.write("sources/before.env", "A=1\nB=2\n")
        after = self.p.write("sources/after.env", "A=1\nC=SENTINELLE\n")
        rep = self.run_with(declaratif={"actuelle": before, "visee": after})
        text = json.dumps(rep, ensure_ascii=False)
        self.assertIn("variable_env", rep["results"][0]["summary"])
        self.assertIn("variable ajoutee : C", text)
        self.assertIn("variable supprimee : B", text)
        self.assertNotIn("SENTINELLE", text)

    def test_diff_indisponible_n_est_pas_aucun_changement(self):
        for files in (None, {"actuelle": "absent.env", "visee": "absent.env"}):
            with self.subTest(files=files):
                text = json.dumps(self.run_with(declaratif=files), ensure_ascii=False)
                self.assertIn("diff indisponible", text)
                self.assertNotIn("aucun changement", text)

    def test_liste_des_sources_invalide_indisponible(self):
        good = self.entry("2.0.0")
        base = {"actuelle": "1.0.0", "visee": "2.0.0", "versions": [good]}
        for data in ("pas du json", {**base, "versions": []}, {**base, "versions": [self.entry("1.5.0")]},
                     {**base, "versions": [good, good]}, {**base, "actuelle": "2.0.0"}, {**base, "autre": 1},
                     {**base, "declaratif": {"actuelle": "a"}}):
            with self.subTest(data=data):
                self.assertEqual(verdict(self.run_raw(data)), UNAVAILABLE)
        with mock.patch.dict(os.environ, {"VERSION_SOURCES_FILE": ""}):
            self.assertEqual(verdict(fire(self.p.root, "version-impact-checks", [])), UNAVAILABLE)

    def test_version_invalide_indisponible(self):
        sentinel = "SENTINELLE_SYNTHETIQUE_UNIQUE"
        for version in ("", "2.0.0; rm", "../x", "x" * 65, sentinel + ";"):
            with self.subTest(version=version):
                rep = self.run_raw({"actuelle": "1.0.0", "visee": version, "versions": [self.entry("2.0.0")]})
                self.assertEqual(verdict(rep), UNAVAILABLE)
                self.assertNotIn(sentinel, json.dumps(rep, ensure_ascii=False))

    def test_contenu_des_sources_jamais_emis(self):
        sentinel = "SENTINELLE_SYNTHETIQUE_UNIQUE"
        notes = self.p.write("sources/notes.md", f"breaking change {sentinel}")
        rep = self.run_with(RELEASE_NOTES_FILE=notes)
        self.assertNotIn(sentinel, json.dumps(rep, ensure_ascii=False))

    def test_limite_alignee_sur_la_skill_laya(self):
        skill = (Path(sensor.__file__).resolve().parents[2] / "plugins" / "general-purpose-assistant" / "skills" / "laya"
                 / "scripts" / "laya_call.py").read_text(encoding="utf-8")
        declared = int(re.search(r"MAX_STATE_CHARS\s*=\s*([\d_]+)", skill).group(1).replace("_", ""))
        import importlib.util
        spec = importlib.util.spec_from_file_location("version_impact_checks", Path(sensor.__file__).resolve().parent / "sensors" / "version_impact_checks.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertEqual(module.MAX_CHARS, declared)

    def test_severite_advisory(self):
        self.assertEqual(sensor.resolve_severity(sensor.load_manifests()["version-impact-checks"], None), "advisory")
