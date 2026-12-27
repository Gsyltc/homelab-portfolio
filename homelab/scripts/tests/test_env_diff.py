"""Tests de `env_diff.py` : `python3 -m unittest discover -s homelab/scripts/tests`."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import env_diff  # noqa: E402


class TestEnvDiff(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.dir.cleanup()

    def diff(self, before: str, after: str):
        a, b = Path(self.dir.name, "a"), Path(self.dir.name, "b")
        a.write_text(before, encoding="utf-8")
        b.write_text(after, encoding="utf-8")
        return env_diff.compare(a, b)

    def test_dotenv(self):
        self.assertEqual(self.diff("A=1\nB=2\n# OPT=x\n", "export A=3\n# OPT=x\n# NEW=\n"),
                         [("modifiee", "A"), ("supprimee", "B"), ("ajoutee", "NEW")])
        self.assertEqual(self.diff("A=1\n", "# commentaire\nA=1\n"), [])

    def test_compose_listes_cartes_et_interpolation(self):
        before = "services:\n  app:\n    environment:\n    - A=1\n    - B\n  db:\n    image: x:${TAG:-1}\n    environment:\n      C: x\n"
        after = "services:\n  app:\n    environment:\n    - A=2\n    - B\n  db:\n    image: x:${TAG:-2}\n    environment:\n      D: x\n"
        self.assertEqual(self.diff(before, after),
                         [("modifiee", "A"), ("supprimee", "C"), ("ajoutee", "D"), ("modifiee", "TAG")])

    def test_retrait_partiel_et_commentaire(self):
        one = "services:\n  a:\n    environment:\n      H: x\n  b:\n    environment:\n      H: x\n"
        self.assertEqual(self.diff(one, "services:\n  a:\n    environment:\n      H: x\n"), [("modifiee", "H")])
        self.assertEqual(self.diff("A=1\n", "# A=1\n"), [("modifiee", "A")])

    def test_services_guillemetes_et_interpolation_sans_accolades(self):
        compose = '"services":\n  a:\n    image: x:$TAG\n    environment:\n      A: 1\n'
        self.assertEqual(self.diff(compose, compose.replace("$TAG", "$TAG2")), [("supprimee", "TAG"), ("ajoutee", "TAG2")])

    def test_cle_etiquetee_ou_ancree_et_bom(self):
        for key in ("!!str environment:", "&k environment:", "- !x environment:", "*k :", "- - !x environment:",
                    "!" + "t" * 200 + " environment:", "&a !b !c !d !e environment:", "!!str\n    environment:"):
            text = f"services:\n  a:\n    image: x:${{TAG}}\n    {key}\n      NEW: 2\n"
            with self.subTest(key=key), self.assertRaises(env_diff.Unavailable):
                self.diff(text, text)
        before = "\ufeffservices:\n  a:\n    environment:\n      A: 1\n"
        self.assertEqual(self.diff(before, before + "      B: 2\n"), [("ajoutee", "B")])
        script = "services:\n  a:\n    environment:\n      A: &v 1\n    command: |\n      && echo ok\n"
        self.assertEqual(self.diff(script, script), [])

    def test_services_cache_et_double_bom(self):
        body = "\n  a:\n    command: |\n      FOO=1\n    environment:\n      A: 1\n"
        for head in ("? services\n:", "&s services:", "!!str services:", "{services:", "  services:", '"servic\\x65s":'):
            with self.subTest(head=head), self.assertRaises(env_diff.Unavailable):
                self.diff(head + body, head + body + "      NEW: 2\n")
        with self.assertRaises(env_diff.Unavailable):
            self.diff("\ufeff\ufeffA=1\n", "\ufeff\ufeffA=2\n")
        with self.assertRaises(env_diff.Unavailable):
            self.diff("X=1\n\ufeffA=1\n", "X=1\n\ufeffA=2\n")

    def test_sources_non_lues_et_bornes(self):
        for extra in ("    env_file: .env\n", "    extends:\n      file: b.yml\n", "include:\n  - b.yml\n"):
            with self.subTest(extra=extra), self.assertRaises(env_diff.Unavailable):
                self.diff("services:\n  a:\n" + extra, "services:\n  a:\n" + extra)
        hidden = ('    "env_file": .env\n', "    'env_file':\n      - a\n", "    <<: {env_file: [a]}\n", '    "extends": {service: b}\n',
                  '    "environment":\n      B: 2\n', "  b: {environment: [B=2]}\n", "    ? env_file\n    : a\n",
                  "    ?\n      env_file\n    : a\n", '    "env\\x5ffile": a\n')
        for extra in hidden:
            text = "services:\n  a:\n    environment:\n      A: 1\n" + extra
            with self.subTest(extra=extra), self.assertRaises(env_diff.Unavailable):
                self.diff(text, text)
        for text in ("A=" + "${a" * 60_000, "A" * 65 + "=1"):
            with self.assertRaises(env_diff.Unavailable):
                self.diff(text, text)

    def test_indisponible(self):
        cases = (("", ""), ("A=1", "services:\n  a:\n    image: ${A}\n"),
                 ("services:\n  a:\n    environment: *env\n", "services:\n  a:\n    environment: *env\n"),
                 ("services:\n  a:\n    environment:\n      <<: *env\n",) * 2)
        for before, after in cases:
            with self.subTest(before=before):
                with self.assertRaises(env_diff.Unavailable):
                    self.diff(before, after)
        with self.assertRaises(env_diff.Unavailable):
            env_diff.compare(Path(self.dir.name, "absent"), Path(self.dir.name, "absent"))


if __name__ == "__main__":
    unittest.main()
