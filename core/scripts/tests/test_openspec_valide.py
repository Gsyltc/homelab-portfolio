"""Tests du sensor `openspec-valide` : `python3 -m unittest discover -s core/scripts/tests`."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ.setdefault("SENSORS_SOURCE_COMMIT", "test")

import sensor  # noqa: E402
from sensorlib.common import GAP, OK, UNAVAILABLE  # noqa: E402
from test_sensors import Project  # noqa: E402

SID = "openspec-valide"
BASE = "openspec/changes/add-export"

PROPOSAL = "# Proposal: add-export\n\n## Summary\n\nExporter les journaux.\n"
DESIGN = "# Design: add-export\n\n## Approach\n\nUn export CSV.\n"
TASKS = "# Tasks\n\n## Architecte de solution\n\n- [ ] 1.1 Documenter l'export\n- [x] 1.2 Dessiner le flux\n"

DELTA = """## ADDED Requirements

### Requirement: Export CSV

- **Besoin d'affaires amont** : BA-12

The system SHALL export the logs as CSV.

#### Scenario: Export nominal

> Tracé vers : BA-12

- **GIVEN** des journaux
- **WHEN** l'utilisateur exporte
- **THEN** un fichier CSV est produit
"""

LIVING = """# audit-export Specification

## Requirements

### Requirement: Export CSV
The system SHALL export.

### Requirement: Export JSON
The system SHALL export JSON.
"""


def make(p: Project, delta: str = DELTA, capacity: str = "audit-export", **overrides: str | None) -> None:
    files = {"proposal.md": PROPOSAL, "design.md": DESIGN, "tasks.md": TASKS}
    files.update(overrides)
    for name, content in files.items():
        if content is not None:
            p.write(f"{BASE}/{name}", content)
    if delta is not None:
        p.write(f"{BASE}/specs/{capacity}/spec.md", delta)


def gaps(results) -> list[str]:
    return [f for r in results for f in r.findings]


class ChangeShapeTests(unittest.TestCase):
    def test_conform_change(self) -> None:
        p = Project()
        make(p)
        self.assertEqual(p.verdict(SID), OK)

    def test_missing_file(self) -> None:
        p = Project()
        make(p, **{"tasks.md": None})
        r = p.fire(SID)
        self.assertEqual(r[0].verdict, GAP)
        self.assertTrue(any("tasks.md : fichier absent" in g for g in gaps(r)))

    def test_empty_file(self) -> None:
        p = Project()
        make(p, **{"design.md": "  \n"})
        self.assertTrue(any("design.md : fichier vide" in g for g in gaps(p.fire(SID))))

    def test_tasks_without_checkbox(self) -> None:
        p = Project()
        make(p, **{"tasks.md": "# Tasks\n\nRien à cocher.\n"})
        self.assertTrue(any("aucune tâche" in g for g in gaps(p.fire(SID))))

    def test_no_delta(self) -> None:
        p = Project()
        make(p, delta=None)
        self.assertTrue(any("aucun delta de spec" in g for g in gaps(p.fire(SID))))

    def test_delta_without_operation_section(self) -> None:
        p = Project()
        make(p, delta="# Spec\n\nTexte sans section d'opération.\n")
        self.assertTrue(any("aucune section ADDED" in g for g in gaps(p.fire(SID))))


class RequirementTests(unittest.TestCase):
    def test_requirement_without_shall_scenario_ba(self) -> None:
        p = Project()
        make(p, delta="## ADDED Requirements\n\n### Requirement: Export CSV\n\nLe système exporte.\n")
        found = gaps(p.fire(SID))
        self.assertTrue(any("ni SHALL ni MUST" in g for g in found))
        self.assertTrue(any("aucun `#### Scenario:`" in g for g in found))
        self.assertTrue(any("aucun renvoi `BA-…`" in g for g in found))

    def test_must_is_accepted(self) -> None:
        p = Project()
        make(p, delta=DELTA.replace("SHALL", "MUST"))
        self.assertEqual(p.verdict(SID), OK)

    def test_shall_inside_code_block_is_ignored(self) -> None:
        p = Project()
        delta = ("## ADDED Requirements\n\n### Requirement: Export CSV\n\nBA-12\n\n```\nThe system SHALL export\n```\n\n"
                 "#### Scenario: nominal\n\n- **WHEN** x\n")
        make(p, delta=delta)
        self.assertTrue(any("ni SHALL ni MUST" in g for g in gaps(p.fire(SID))))

    def test_removed_needs_no_shall_scenario_or_ba(self) -> None:
        p = Project()
        p.write("openspec/specs/audit-export/spec.md", LIVING)
        make(p, delta="## REMOVED Requirements\n\n### Requirement: Export JSON\n\nRaison : obsolète.\n")
        self.assertEqual(p.verdict(SID), OK)

    def test_duplicate_requirement(self) -> None:
        p = Project()
        make(p, delta=DELTA + "\n### Requirement: Export CSV\n\nThe system SHALL export.\n\n#### Scenario: bis\n\nBA-12\n")
        self.assertTrue(any("en double" in g for g in gaps(p.fire(SID))))


class LivingSpecTests(unittest.TestCase):
    def test_added_already_in_living_spec(self) -> None:
        p = Project()
        p.write("openspec/specs/audit-export/spec.md", LIVING)
        make(p)
        self.assertTrue(any("ADDED « Export CSV » existe déjà" in g for g in gaps(p.fire(SID))))

    def test_modified_present_in_living_spec(self) -> None:
        p = Project()
        p.write("openspec/specs/audit-export/spec.md", LIVING)
        make(p, delta=DELTA.replace("ADDED", "MODIFIED"))
        self.assertEqual(p.verdict(SID), OK)

    def test_modified_absent_from_living_spec(self) -> None:
        p = Project()
        p.write("openspec/specs/audit-export/spec.md", LIVING)
        make(p, delta=DELTA.replace("ADDED", "MODIFIED").replace("Export CSV", "Export XML"))
        self.assertTrue(any("MODIFIED « Export XML » absent" in g for g in gaps(p.fire(SID))))

    def test_modified_without_living_spec(self) -> None:
        p = Project()
        make(p, delta=DELTA.replace("ADDED", "MODIFIED"))
        self.assertTrue(any("n'existe pas" in g for g in gaps(p.fire(SID))))

    def test_added_new_capacity_is_conform(self) -> None:
        p = Project()
        make(p)
        self.assertEqual(p.verdict(SID), OK)

    def test_renamed(self) -> None:
        p = Project()
        p.write("openspec/specs/audit-export/spec.md", LIVING)
        ok = "## RENAMED Requirements\n\n- FROM: `### Requirement: Export JSON`\n- TO: `### Requirement: Export NDJSON`\n"
        make(p, delta=ok)
        self.assertEqual(p.verdict(SID), OK)
        bad = "## RENAMED Requirements\n\n- FROM: `### Requirement: Export XML`\n- TO: `### Requirement: Export CSV`\n"
        make(p, delta=bad)
        found = gaps(p.fire(SID))
        self.assertTrue(any("RENAMED FROM « Export XML » absent" in g for g in found))
        self.assertTrue(any("RENAMED TO « Export CSV » existe déjà" in g for g in found))


class ScopeTests(unittest.TestCase):
    def test_no_openspec_directory_is_unavailable(self) -> None:
        p = Project()
        p.write("README.md", "# projet\n")
        self.assertEqual(p.verdict(SID), UNAVAILABLE)

    def test_archive_is_ignored(self) -> None:
        p = Project()
        p.write("openspec/changes/archive/2026-12-17-old/proposal.md", PROPOSAL)
        self.assertEqual(p.verdict(SID), UNAVAILABLE)

    def test_one_result_per_change(self) -> None:
        p = Project()
        make(p)
        p.write("openspec/changes/other/proposal.md", PROPOSAL)
        results = p.fire(SID)
        self.assertEqual(sorted(r.target for r in results), ["openspec/changes/add-export", "openspec/changes/other"])
        self.assertEqual({r.target: r.verdict for r in results}["openspec/changes/other"], GAP)

    def test_explicit_path_checks_the_whole_change(self) -> None:
        p = Project()
        make(p, **{"tasks.md": None})
        results = p.fire(SID, [f"{BASE}/proposal.md"])
        self.assertEqual(results[0].verdict, GAP)
        self.assertTrue(any("tasks.md : fichier absent" in g for g in gaps(results)))

    def test_file_outside_scope_is_unavailable(self) -> None:
        p = Project()
        make(p)
        p.write("documentation/01.md", "# x\n")
        self.assertEqual(p.verdict(SID, ["documentation/01.md"]), UNAVAILABLE)


class ManifestTests(unittest.TestCase):
    def test_manifest_is_valid_and_runnable(self) -> None:
        m = sensor.load_manifests()[SID]
        self.assertTrue(m.valid, m.missing)
        self.assertEqual((m.fire_on, m.severity), ("gate", "advisory"))
        self.assertIsNotNone(sensor.load_check(SID))

    def test_gates_list_the_sensor(self) -> None:
        gates = (Path(__file__).resolve().parents[2] / "sensors" / "gates.md").read_text(encoding="utf-8")
        for boundary in ("inception-construction", "construction-operation"):
            block = gates.split(f"id: {boundary}")[1].split("- id:")[0]
            self.assertIn(SID, block, boundary)


if __name__ == "__main__":
    unittest.main()
