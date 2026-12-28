"""Tests de adr_links.py."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import adr_links  # noqa: E402


class TestAdrLinks(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "decisions").mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def run_on(self, text, name="0001-a.md"):
        (self.root / "decisions" / name).write_text(text, encoding="utf-8")
        return adr_links.check(self.root)

    def test_sain(self):
        count, broken, unavailable = self.run_on("[moi](0001-a.md#x) [web](https://exemple.org) `[c](non.md)`\n")
        self.assertEqual((count, broken, unavailable), (1, [], []))

    def test_lien_casse_et_hors_depot(self):
        _, broken, _ = self.run_on("[a](absent.md)\n[b](../../x.md \"titre\")\n")
        self.assertEqual(len(broken), 2)

    def test_exemption_limitee_au_fichier(self):
        (self.root / "decisions" / "liens-exemptes.tsv").write_text(
            "0002-b.md\t../retire.json\tcible retirée\n0003-c.md\t../retire.json\t\n", encoding="utf-8")
        link = "[s](../retire.json)\n"
        self.assertEqual(self.run_on(link, "0002-b.md")[1], [])
        self.assertEqual(len(self.run_on(link, "0003-c.md")[1]), 1)  # sans motif : ignorée

    def test_non_verifiable(self):
        self.assertTrue(self.run_on("```\n[a](absent.md)\n")[2])
        self.assertTrue(self.run_on("x" * (adr_links.MAX_BYTES + 1))[2])
        (self.root / "decisions" / "0001-a.md").write_bytes(b"\xff")
        self.assertTrue(adr_links.check(self.root)[2])
        self.assertEqual(adr_links.main(["--root", str(self.root)]), 2)

    def test_contournements(self):
        for text in ("[a](" + " " * 40 + "absent.md)\n", "[a]($absent.md)\n",
                     "```\n~~~\n```\n[a](absent.md)\n", "````\n```\n````\n[a](absent.md)\n"):
            self.assertEqual(len(self.run_on(text)[1]), 1, text)
        self.assertTrue(self.run_on("```\n    ```\n[a](absent.md)\n")[2])

    @unittest.skipUnless(hasattr(os, "mkfifo"), "FIFO indisponible")
    def test_fichier_non_regulier(self):
        os.mkfifo(self.root / "decisions" / "0002-fifo.md")
        (self.root / "decisions" / "0003-lien.md").symlink_to("/etc/hostname")
        self.assertEqual(len(adr_links.check(self.root)[2]), 2)

    def test_index_git(self):
        def git(*args):
            subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)

        adr = self.root / "decisions" / "0001-a.md"
        git("init", "-q")
        adr.write_text("[a](absent.md) [moi](0001-a.md) [racine](..) [hors](../../x)\n", encoding="utf-8")
        git("add", "decisions")
        adr.write_text("corrigé, non indexé\n", encoding="utf-8")
        (self.root / "decisions" / "absent.md").write_text("non indexé\n", encoding="utf-8")
        self.assertEqual(adr_links.check(self.root)[1], [])
        self.assertEqual(len(adr_links.check(self.root, staged=True)[1]), 2)

    def test_dossier_absent(self):
        self.assertTrue(adr_links.check(self.root / "nulle-part")[2])

    def test_entrees_piegees_en_temps_borne(self):
        for line in ("[" * 199_000, "](" * 99_000, "](a" * 66_000, "`" * 199_999, "](" + "a" * 199_000,
                     " " * 199_000 + "x", "[a](" + " " * 190_000):
            start = time.monotonic()
            self.run_on(line)
            self.assertLess(time.monotonic() - start, 5, line[:10])


if __name__ == "__main__":
    unittest.main()
