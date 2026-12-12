"""Tests de `terraform_defaults.py` : `python3 -m unittest discover -s homelab/scripts/tests`."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import terraform_defaults as td  # noqa: E402


class TestTerraformDefaults(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, name, icons=None, extra=""):
        d = self.root / "terraform" / "swarm" / name
        d.mkdir(parents=True, exist_ok=True)
        lines = [f'name = "{name}"'] + ([f'icons = "{icons}"'] if icons else [])
        (d / "config.tfvars").write_text("\n".join(lines) + "\n" + extra, encoding="utf-8")

    def defaults(self, stack="neuf"):
        out = td.compute(self.root, stack)
        self.assertIsNotNone(out)
        return out["defauts"]

    def test_icons_convention_follows_stack_name(self):
        self.add("a", "a")
        self.add("b", "b")
        self.add("c", "glance")
        d = self.defaults()
        self.assertEqual(d["icons"]["valeur"], "neuf")
        self.assertIn("2/3", d["icons"]["source"])

    def test_icons_without_convention(self):
        self.add("a", "autre")
        self.assertIsNone(self.defaults()["icons"]["valeur"])

    def test_other_parameters_left_to_their_source(self):
        self.add("a", "a", extra='kuma_level = "WARN"\nmain_group = "Canada"\n')
        d = self.defaults()
        for key in ("kuma_level", "main_group", "publisher"):
            self.assertIsNone(d[key]["valeur"])
            self.assertTrue(d[key]["source"].startswith("aucune"))

    def test_target_stack_excluded(self):
        self.add("neuf", "autre")
        self.add("b", "b")
        self.assertEqual(td.compute(self.root, "neuf")["base"], 1)

    def test_other_variables_never_read(self):
        self.add("a", "a", extra='db_password = "S3CRET-VALUE"\n')
        self.assertNotIn("S3CRET-VALUE", json.dumps(td.compute(self.root, "neuf")))

    def test_commented_and_spacing_variants(self):
        d = self.root / "terraform" / "swarm" / "a"
        d.mkdir(parents=True)
        (d / "config.tfvars").write_text('name = "a"\n# icons = "x"\nicons= "a"\n', encoding="utf-8")
        self.assertEqual(self.defaults()["icons"]["valeur"], "neuf")

    def test_unreadable_source_is_error(self):
        err = io.StringIO()
        with redirect_stderr(err), redirect_stdout(io.StringIO()):
            rc = td.main(["--work-dir", str(self.root / "absent"), "--stack", "neuf"])
        self.assertEqual(rc, 2)
        self.assertIn("illisible", err.getvalue())

    def test_cli_outputs_json(self):
        self.add("a", "a")
        out = io.StringIO()
        with redirect_stdout(out):
            rc = td.main(["--work-dir", str(self.root), "--stack", "neuf"])
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(out.getvalue())["defauts"]["icons"]["valeur"], "neuf")


if __name__ == "__main__":
    unittest.main()
