"""Précondition d'ADR : mêmes copies dans les trois workflows et même comportement."""

from __future__ import annotations

import importlib.util
import tempfile
import time
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
COPIES = [REPO / w / "scripts" / "adr_status.py" for w in ("core", "homelab", "matching-cv-ao")]


def load(path: Path):
    spec = importlib.util.spec_from_file_location("adr_status_copy", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestAdrStatus(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.module = load(COPIES[0])

    def tearDown(self):
        self._tmp.cleanup()

    def code(self, relative, status="Accepted", base="decisions", front="---\nauteurs: a\n---\n"):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{front}# T\n\n## Status\n\n{status}\n\n## Contexte\n\nx\n", encoding="utf-8")
        return self.module.check(self.root, Path(relative), base)[0]

    def test_copies_identiques(self):
        self.assertEqual(len({p.read_bytes() for p in COPIES}), 1)

    def test_statuts(self):
        self.assertEqual(self.code("decisions/0001-a.md"), 0)
        for status in ("Proposed", "Rejected", "Superseded par [ADR](0002-b.md)"):
            self.assertEqual(self.code("decisions/0001-a.md", status), 1, status)
        for status in ("Accepted\nProposed", "", "Acceptée", "<!-- Accepted"):
            self.assertEqual(self.code("decisions/0001-a.md", status), 2, status)
        self.assertEqual(self.code("decisions/0001-a.md", front=""), 2)

    def test_html_taille_et_lien_symbolique(self):
        for before in ("<p>\n", "<div class='x'>\n", "<details>\n", "<pre>\n", "- <script>\n",
                       "1. <pre>\n", "* - <div>\n", "> <p>\n"):
            self.assertEqual(self.code("decisions/0001-a.md", front=f"---\nauteurs: a\n---\n{before}"), 2, before)
        self.assertEqual(self.code("decisions/0001-a.md", front="---\nauteurs: a\n---\n<https://exemple.org>\n"), 0)
        self.assertEqual(self.code("decisions/0001-a.md", "Accepted\n\n" + "x" * self.module.MAX_BYTES), 2)
        self.assertEqual(self.code("decisions/0002-b.md"), 0)
        (self.root / "decisions" / "0003-c.md").symlink_to(self.root / "decisions" / "0002-b.md")
        self.assertEqual(self.module.check(self.root, Path("decisions/0003-c.md"), "decisions")[0], 2)

    def test_balise_en_temps_borne(self):
        for line in ("- " * 40_000 + "x", "1." * 40_000, "> " * 40_000 + "<", " " * 80_000 + "x"):
            start = time.monotonic()
            self.module.RAW_HTML_RE.match(line)
            self.assertLess(time.monotonic() - start, 5, line[:10])

    def test_emplacements(self):
        service = "architecture/decisions/applications/grocy/0001-a.md"
        self.assertEqual(self.code(service, base="architecture/decisions"), 0)
        self.assertEqual(self.code(service, base="decisions"), 2)
        self.assertEqual(self.code("decisions/0001-a.md", base="architecture/decisions"), 2)
        self.assertEqual(self.code("decisions/x/0001-a.md"), 2)
        self.assertEqual(self.code("hors/0001-a.md"), 2)
        self.assertEqual(self.module.check(self.root, Path("decisions/absent.md"), "decisions")[0], 2)


if __name__ == "__main__":
    unittest.main()
