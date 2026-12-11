#!/usr/bin/env python3
"""Tests des données privées : jamais dans git, répertoire en 0700."""

from __future__ import annotations

import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import laya_journal as lj  # noqa: E402
import laya_private as lp  # noqa: E402


class PrivateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_detecte_un_arbre_git(self) -> None:
        (self.root / "repo" / ".git").mkdir(parents=True)
        self.assertTrue(lp.inside_git(self.root / "repo" / "sous" / "dossier"))
        self.assertFalse(lp.inside_git(self.root / "ailleurs"))

    def test_repertoire_de_donnees_en_0700(self) -> None:
        with mock.patch.dict(os.environ, {"LAYA_DATA_DIR": str(self.root / "data")}):
            path = lp.data_dir()
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o700)
            self.assertEqual(lp.private_file("evaluation", "x.json").parent, path / "evaluation")

    def test_refuse_un_repertoire_dans_git(self) -> None:
        (self.root / "repo" / ".git").mkdir(parents=True)
        with mock.patch.dict(os.environ, {"LAYA_DATA_DIR": str(self.root / "repo" / "data")}):
            with self.assertRaises(lp.PrivateDataError):
                lp.data_dir()
        self.assertFalse((self.root / "repo" / "data").exists())

    def test_sortie_utilisateur_dans_git_refusee(self) -> None:
        (self.root / "repo" / ".git").mkdir(parents=True)
        with self.assertRaises(lp.PrivateDataError):
            lp.private_output(self.root / "repo" / "rapports")
        self.assertEqual(lp.private_output(self.root / "hors-git"), self.root / "hors-git")

    def test_journal_par_defaut_hors_git_et_refus_dans_git(self) -> None:
        with mock.patch.dict(os.environ, {"LAYA_DATA_DIR": str(self.root / "data")}):
            self.assertEqual(lj.journal_path(None), self.root / "data" / "journal.jsonl")
        (self.root / "repo" / ".git").mkdir(parents=True)
        with self.assertRaises(lp.PrivateDataError):
            lj.journal_path(str(self.root / "repo" / "journal.jsonl"))
        self.assertEqual(lj.main(["--journal", str(self.root / "repo" / "j.jsonl"), "report"]), 2)


if __name__ == "__main__":
    unittest.main()
