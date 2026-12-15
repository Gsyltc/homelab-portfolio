"""Tests de detect_forge.py (pytest ou unittest)."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import detect_forge as d  # noqa: E402

SCRIPT = Path(__file__).parent / "detect_forge.py"


class ForgeOf(unittest.TestCase):
    def test_urls(self):
        cases = {
            "git@github.com:Gsyltc/homelab-portfolio.git": "github",
            "https://github.com/Gsyltc/homelab-portfolio.git": "github",
            "ssh://git@github.com/Gsyltc/x.git": "github",
            "git@gitlab.com:Gsyltc/jeedom.git": "gitlab",
            "https://gitlab.com/Gsyltc/jeedom.git": "gitlab",
            "https://gitlab.example.org/grp/sous/depot.git": "gitlab",
            "git@bitbucket.org:team/repo.git": "bitbucket",
            "https://git.example.org/x.git": "unknown",
            "https://notgithub.com/x.git": "unknown",
            "": "unknown",
        }
        for url, expected in cases.items():
            with self.subTest(url=url):
                self.assertEqual(d.forge_of(d.host_of(url)), expected)

    def test_host_insensible_a_la_casse(self):
        self.assertEqual(d.host_of("https://GitHub.com/a/b.git"), "github.com")


class Cli(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args], capture_output=True, text=True
        )

    def test_depuis_git_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["git", "init", "-q", tmp], check=True)
            subprocess.run(
                ["git", "-C", tmp, "remote", "add", "origin",
                 "git@gitlab.com:Gsyltc/jeedom.git"],
                check=True,
            )
            res = self.run_cli(tmp)
            self.assertEqual((res.returncode, res.stdout.strip()), (0, "gitlab"))

    def test_sans_remote(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["git", "init", "-q", tmp], check=True)
            res = self.run_cli(tmp)
            self.assertEqual(res.returncode, 2)
            self.assertEqual(res.stdout.strip(), "")

    def test_url_inconnue(self):
        res = self.run_cli("--url", "https://git.example.org/x.git")
        self.assertEqual((res.returncode, res.stdout.strip()), (2, "unknown"))

    def test_forge_forcee_par_git_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["git", "init", "-q", tmp], check=True)
            subprocess.run(["git", "-C", tmp, "remote", "add", "origin",
                            "https://git.example.org/x.git"], check=True)
            self.assertEqual(self.run_cli(tmp).returncode, 2)
            subprocess.run(["git", "-C", tmp, "config", "git-delivery.forge", "gitlab"], check=True)
            res = self.run_cli(tmp)
            self.assertEqual((res.returncode, res.stdout.strip()), (0, "gitlab"))

    def test_forge_forcee_par_variable_prime(self):
        env = {**os.environ, "GIT_DELIVERY_FORGE": "github"}
        res = subprocess.run([sys.executable, str(SCRIPT), "--url", "https://git.example.org/x.git"],
                             capture_output=True, text=True, env=env)
        self.assertEqual((res.returncode, res.stdout.strip()), (0, "github"))

    def test_forge_forcee_invalide(self):
        env = {**os.environ, "GIT_DELIVERY_FORGE": "svn"}
        res = subprocess.run([sys.executable, str(SCRIPT), "--url", "https://github.com/a/b.git"],
                             capture_output=True, text=True, env=env)
        self.assertEqual(res.returncode, 2)

    def test_url_github(self):
        res = self.run_cli("--url", "https://github.com/a/b.git")
        self.assertEqual((res.returncode, res.stdout.strip()), (0, "github"))


if __name__ == "__main__":
    unittest.main()
