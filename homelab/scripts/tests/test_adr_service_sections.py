"""Tests du sensor `adr-service-sections` : `python3 -m unittest discover -s homelab/scripts/tests`."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sensorlib.common import GAP, OK, UNAVAILABLE  # noqa: E402
from test_sensors import Project, fire, verdict  # noqa: E402

ADR_DIR = "architecture/decisions/applications/grocy"


def adr(status: str = "Proposed", supersedes: str = "", superseded_by: str = "", drop: str = "") -> str:
    secs = {
        "Status": status,
        "Date de création": "2026-12-22",
        "Contexte": "- **Problème** : x",
        "Critères de décision": "| CRI-001 | x | must |",
        "Décision": "Retenir x.",
        "Conséquences": "- **POS-001** : x",
        "Alternatives étudiées": "### ALT-001 - x",
        "Notes d'implémentation": "- **IMP-001** : x",
        "Références": "- **REF-001** : x",
    }
    secs.pop(drop, None)
    fm = (f'---\nauteurs: Sylvain Goubaud\nparties_prenantes: ""\naccepte_par: ""\naccepte_le: ""\n'
          f'supersedes: "{supersedes}"\nsuperseded_by: "{superseded_by}"\n---\n\n# Titre\n\n')
    return fm + "".join(f"## {k}\n\n{v}\n\n" for k, v in secs.items())


class TestAdrServiceSections(unittest.TestCase):
    def setUp(self):
        self.p = Project()

    def tearDown(self):
        self.p.cleanup()

    def run_on(self, rel: str) -> dict:
        return fire(self.p.root, "adr-service-sections", [rel])

    def test_conform(self):
        self.p.write(f"{ADR_DIR}/0001-ajout.md", adr())
        self.assertEqual(verdict(self.run_on(f"{ADR_DIR}/0001-ajout.md")), OK)

    def test_missing_section_is_gap(self):
        self.p.write(f"{ADR_DIR}/0001-ajout.md", adr(drop="Alternatives étudiées"))
        self.assertEqual(verdict(self.run_on(f"{ADR_DIR}/0001-ajout.md")), GAP)

    def test_invalid_status_is_gap(self):
        self.p.write(f"{ADR_DIR}/0001-ajout.md", adr(status="Closed"))
        self.assertEqual(verdict(self.run_on(f"{ADR_DIR}/0001-ajout.md")), GAP)

    def test_missing_front_matter_is_gap(self):
        self.p.write(f"{ADR_DIR}/0001-ajout.md", "# Ancienne ADR\n\n## Status\n\nAccepted\n")
        self.assertEqual(verdict(self.run_on(f"{ADR_DIR}/0001-ajout.md")), GAP)

    def test_duplicate_number_in_service_folder_is_gap(self):
        self.p.write(f"{ADR_DIR}/0001-ajout.md", adr())
        self.p.write(f"{ADR_DIR}/0001-autre.md", adr())
        self.assertEqual(verdict(self.run_on(f"{ADR_DIR}/0001-ajout.md")), GAP)

    def test_same_number_in_other_service_is_ok(self):
        self.p.write(f"{ADR_DIR}/0001-ajout.md", adr())
        self.p.write("architecture/decisions/applications/paperless/0001-ajout.md", adr())
        self.assertEqual(verdict(self.run_on(f"{ADR_DIR}/0001-ajout.md")), OK)

    def test_reciprocal_replacement_is_ok(self):
        new = "architecture/decisions/applications/nouveau/0001-ajout.md"
        old = f"{ADR_DIR}/0001-ajout.md"
        self.p.write(new, adr(supersedes="../grocy/0001-ajout.md"))
        self.p.write(old, adr(status="Superseded", superseded_by="../nouveau/0001-ajout.md"))
        self.assertEqual(verdict(self.run_on(new)), OK)
        self.assertEqual(verdict(self.run_on(old)), OK)

    def test_one_way_replacement_is_gap(self):
        new = "architecture/decisions/applications/nouveau/0001-ajout.md"
        self.p.write(new, adr(supersedes="../grocy/0001-ajout.md"))
        self.p.write(f"{ADR_DIR}/0001-ajout.md", adr())
        self.assertEqual(verdict(self.run_on(new)), GAP)

    def test_superseded_by_requires_superseded_status(self):
        new = "architecture/decisions/applications/nouveau/0001-ajout.md"
        old = f"{ADR_DIR}/0001-ajout.md"
        self.p.write(new, adr(supersedes="../grocy/0001-ajout.md"))
        self.p.write(old, adr(status="Accepted", superseded_by="../nouveau/0001-ajout.md"))
        self.assertEqual(verdict(self.run_on(old)), GAP)

    def test_legacy_target_skips_reciprocity(self):
        new = "architecture/decisions/applications/nouveau/0001-ajout.md"
        self.p.write(new, adr(supersedes="../grocy/0001-ajout.md"))
        self.p.write(f"{ADR_DIR}/0001-ajout.md", "# Ancienne\n\n## Status\n\nAccepted\n")
        self.assertEqual(verdict(self.run_on(new)), OK)

    def test_secret_is_gap_without_value(self):
        self.p.write(f"{ADR_DIR}/0001-ajout.md", adr() + "\npassword = Sup3rSecret99\n")
        report = self.run_on(f"{ADR_DIR}/0001-ajout.md")
        self.assertEqual(verdict(report), GAP)
        self.assertNotIn("Sup3rSecret99", str(report))

    def test_secret_variants_are_gaps(self):
        for line in ["client_secret: abcdef123456", "Mot de passe : Zx9Qw7Lm2", "postgres://user:hunter22@db/app",
                     "ghp_" + "a" * 24]:
            self.p.write(f"{ADR_DIR}/0001-ajout.md", adr() + "\n" + line + "\n")
            self.assertEqual(verdict(self.run_on(f"{ADR_DIR}/0001-ajout.md")), GAP, line)

    def test_secret_and_location_kept_when_front_matter_missing(self):
        self.p.write(f"{ADR_DIR}/0001-ajout.md", "# Sans front matter\n\npassword = Sup3rSecret99\n")
        report = self.run_on(f"{ADR_DIR}/0001-ajout.md")
        self.assertIn("secret possible", str(report))
        self.assertNotIn("Sup3rSecret99", str(report))

    def test_secret_reference_is_ok(self):
        self.p.write(f"{ADR_DIR}/0001-ajout.md", adr() + "\nLe mot de passe est lu via vault:secret/app (clé `db_password_FILE`).\n")
        self.assertEqual(verdict(self.run_on(f"{ADR_DIR}/0001-ajout.md")), OK)

    def test_service_name_with_uppercase_is_gap(self):
        self.p.write("architecture/decisions/applications/Grocy/0001-ajout.md", adr())
        self.assertEqual(verdict(self.run_on("architecture/decisions/applications/Grocy/0001-ajout.md")), GAP)

    def test_outside_decisions_root_is_out_of_perimeter(self):
        self.p.write("docs/0001-ajout.md", adr())
        self.assertEqual(verdict(self.run_on("docs/0001-ajout.md")), UNAVAILABLE)

    def test_supersedes_outside_root_is_gap_and_not_read(self):
        new = "architecture/decisions/applications/nouveau/0001-ajout.md"
        self.p.write(new, adr(supersedes="../../../../hors/0001-x.md"))
        self.p.write("hors/0001-x.md", adr())
        self.assertEqual(verdict(self.run_on(new)), GAP)

    def test_sweep_ignores_legacy_adr(self):
        self.p.write(f"{ADR_DIR}/0001-ancienne.md", "# Ancienne\n\n## Status\n\nAccepted\n")
        report = fire(self.p.root, "adr-service-sections", [])
        self.assertEqual(verdict(report), UNAVAILABLE)


if __name__ == "__main__":
    unittest.main()
