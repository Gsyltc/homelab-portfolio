"""Frontière `construction-operation` : l'attestation « sans objet » prime sur la sonde de fichier."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import sensor  # noqa: E402
from sensorlib.common import GAP, OK, UNAVAILABLE  # noqa: E402

PRIME = ("adr_conception", "adr_a_jour", "coherence_doc_adr", "livrables_detailles")


class AttestationTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def test_frontiere_inception_construction_sans_adr_attestee(self) -> None:
        _, report = sensor.run_gate("inception-construction", self.root, {"adr_conception"}, "t")
        self.assertIn("adr_conception : ✅", report)
        _, report = sensor.run_gate("inception-construction", self.root, set(), "t")
        self.assertIn("adr_conception : ⚠️", report)

    def test_sonde_seule_sans_attestation(self) -> None:
        verdict, _ = sensor.artefact_status("adr_a_jour", self.root, set())
        self.assertEqual(verdict, GAP)
        verdict, _ = sensor.artefact_status("coherence_doc_adr", self.root, set())
        self.assertEqual(verdict, UNAVAILABLE)

    def test_attestation_prime_pour_les_trois_artefacts(self) -> None:
        for name in PRIME:
            with self.subTest(name=name):
                verdict, detail = sensor.artefact_status(name, self.root, {name})
                self.assertEqual(verdict, OK)
                self.assertIn("sans objet", detail)

    def test_attestation_sans_effet_sur_les_autres_sondes(self) -> None:
        verdict, _ = sensor.artefact_status("diagramme_principal", self.root, {"diagramme_principal"})
        self.assertEqual(verdict, GAP)

    def test_artefact_present_reste_present(self) -> None:
        (self.root / "decisions").mkdir()
        (self.root / "decisions" / "0001-x.md").write_text("# x\n", encoding="utf-8")
        verdict, detail = sensor.artefact_status("adr_a_jour", self.root, set())
        self.assertEqual((verdict, detail), (OK, "présent"))

    def test_frontiere_construction_operation_sans_adr_attestee(self) -> None:
        verdict, report = sensor.run_gate("construction-operation", self.root, set(PRIME), "t")
        for name in PRIME[1:]:
            self.assertIn(f"{name} : ✅", report)
        self.assertNotIn("adr_a_jour : ⚠️", report)


if __name__ == "__main__":
    unittest.main()
