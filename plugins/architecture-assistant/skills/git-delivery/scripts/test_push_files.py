"""Tests de push_files.py (dépôt distant local, sans réseau)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import push_files as pf  # noqa: E402

SCRIPT = Path(__file__).parent / "push_files.py"


def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)


class Fixture(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.remote = self.root / "remote.git"
        git("init", "-q", "--bare", "-b", "master", str(self.remote))
        seed = self.root / "seed"
        git("clone", "-q", str(self.remote), str(seed))
        (seed / "README.md").write_text("seed\n")
        git("add", "README.md", cwd=seed)
        git("-c", "user.name=s", "-c", "user.email=s@s", "commit", "-q", "-m", "init", cwd=seed)
        git("push", "-q", "origin", "HEAD:master", cwd=seed)
        self.src = self.root / "overlook.yml"
        self.src.write_text("services: {}\n")
        self.url = f"file://{self.remote}"
        self.work = self.root / "work"

    def tearDown(self):
        self._tmp.cleanup()

    def run_cli(self, *extra, branch="overlook", base="master", files=None):
        files = files or [f"{self.src}:docker/stacks/monitoring/overlook.yml"]
        args = [sys.executable, str(SCRIPT), "--url", self.url, "--base", base,
                "--branch", branch, "--name", "nina-archivage", "--email", "n@example.org",
                "--message", "feat(overlook): test", "--workdir", str(self.work)]
        for f in files:
            args += ["--file", f]
        return subprocess.run(args + list(extra), capture_output=True, text=True)

    def heads(self):
        return git("branch", "--format=%(refname:short)", cwd=self.remote).stdout.split()


class Deliver(Fixture):
    def test_nominal(self):
        res = self.run_cli()
        self.assertEqual(res.returncode, 0, res.stderr)
        out = json.loads(res.stdout)
        self.assertTrue(out["pushed"])
        self.assertEqual(out["files"][0]["path"], "docker/stacks/monitoring/overlook.yml")
        self.assertEqual(out["files"][0]["sha256"], pf.sha256_of(self.src))
        self.assertEqual(sorted(self.heads()), ["master", "overlook"])
        tree = git("ls-tree", "-r", "--name-only", "overlook", cwd=self.remote).stdout.split()
        self.assertEqual(sorted(tree), ["README.md", "docker/stacks/monitoring/overlook.yml"])
        author = git("log", "-1", "--format=%an <%ae>", "overlook", cwd=self.remote).stdout.strip()
        self.assertEqual(author, "nina-archivage <n@example.org>")

    def test_clone_jetable_supprime(self):
        self.run_cli()
        self.assertEqual(list(self.work.iterdir()), [])

    def test_dry_run_ne_pousse_pas(self):
        res = self.run_cli("--dry-run")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertFalse(json.loads(res.stdout)["pushed"])
        self.assertEqual(self.heads(), ["master"])

    def test_base_absente(self):
        res = self.run_cli(base="multtica")
        self.assertEqual(res.returncode, 3)
        self.assertEqual(self.heads(), ["master"])

    def test_branche_existante(self):
        self.assertEqual(self.run_cli().returncode, 0)
        res = self.run_cli(files=[f"{self.src}:autre.yml"])
        self.assertEqual(res.returncode, 4)

    def test_pas_d_ecrasement(self):
        res = self.run_cli(files=[f"{self.src}:README.md"])
        self.assertEqual(res.returncode, 5)
        self.assertEqual(self.heads(), ["master"])

    def test_chemins_invalides(self):
        for dest in ("/etc/passwd", "../x.yml", ".git/config"):
            with self.subTest(dest=dest):
                res = self.run_cli(files=[f"{self.src}:{dest}"])
                self.assertEqual(res.returncode, 2)

    def test_source_absente(self):
        res = self.run_cli(files=[f"{self.root}/nope.yml:x.yml"])
        self.assertEqual(res.returncode, 2)

    def test_meme_destination_deux_fois(self):
        res = self.run_cli(files=[f"{self.src}:x.yml", f"{self.src}:x.yml"])
        self.assertEqual(res.returncode, 2)

    def test_branche_egale_base(self):
        self.assertEqual(self.run_cli(branch="master").returncode, 2)


class Ssh(unittest.TestCase):
    def test_is_ssh_et_hote(self):
        self.assertTrue(pf.is_ssh("git@gitlab.com:Gsyltc/jeedom.git"))
        self.assertTrue(pf.is_ssh("ssh://git@gitlab.com/Gsyltc/jeedom.git"))
        self.assertFalse(pf.is_ssh("https://gitlab.com/Gsyltc/jeedom.git"))
        self.assertFalse(pf.is_ssh("file:///tmp/x.git"))
        self.assertEqual(pf.ssh_host("git@gitlab.com:Gsyltc/jeedom.git"), "gitlab.com")
        self.assertEqual(pf.ssh_host("ssh://git@git.example.org:2222/a/b.git"), "git.example.org")

    def test_empreinte(self):
        with tempfile.TemporaryDirectory() as tmp:
            key = Path(tmp) / "k"
            subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)], check=True)
            known = Path(tmp) / "known_hosts"
            known.write_text("example.org " + (key.with_suffix(".pub")).read_text())
            found = pf.fingerprint_of(known)
            self.assertTrue(found.startswith("SHA256:"))
            self.assertIsNone(pf.fingerprint_of(Path(tmp) / "absent"))

    def test_empreinte_attendue_sans_ssh(self):
        res = subprocess.run(
            [sys.executable, str(SCRIPT), "--url", "https://x.example/a.git", "--base", "m",
             "--branch", "b", "--name", "n", "--email", "e@e", "--message", "m",
             "--file", f"{SCRIPT}:x.py", "--expected-fingerprint", "SHA256:abc"],
            capture_output=True, text=True)
        self.assertEqual(res.returncode, 2)


class Hooks(Fixture):
    """Faux `pre-commit` sur le PATH : son comportement est piloté par `FAKE_HOOK`."""

    def setUp(self):
        super().setUp()
        seed = self.root / "seed"
        (seed / ".pre-commit-config.yaml").write_text("repos: []\n")
        git("add", ".pre-commit-config.yaml", cwd=seed)
        git("-c", "user.name=s", "-c", "user.email=s@s", "commit", "-q", "-m", "hooks", cwd=seed)
        git("push", "-q", "origin", "HEAD:master", cwd=seed)
        self.bin = self.root / "bin"
        self.bin.mkdir()

    def hooks(self, body):
        fake = self.bin / "pre-commit"
        fake.write_text("#!/bin/sh\n" + body + "\n")
        fake.chmod(0o755)
        env = {"PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}", "SKIP": "x", "GITLAB_TOKEN": "t"}
        with mock.patch.dict(os.environ, env):
            return self.run_cli("--hooks")

    def test_conformes(self):
        res = self.hooks('test -z "$SKIP$GITLAB_TOKEN"')
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(json.loads(res.stdout)["hooks"], "conformes")

    def test_hook_en_erreur_ne_pousse_rien(self):
        res = self.hooks("echo 'yamllint Failed'; exit 1")
        self.assertEqual(res.returncode, 8)
        self.assertIn("overlook.yml", res.stderr)
        self.assertEqual(self.heads(), ["master"])

    def test_fichier_corrige_par_un_hook_refuse(self):
        res = self.hooks("echo fixed >> docker/stacks/monitoring/overlook.yml")
        self.assertEqual(res.returncode, 8)
        self.assertEqual(self.heads(), ["master"])

    def test_sortie_du_hook_jamais_recopiee(self):
        res = self.hooks("echo '- hook id: gitleaks'; echo 'docker/stacks/monitoring/overlook.yml:3: hunter2'; "
                         "echo 'Secret: hunter2'; echo '  4:1     error    hunter2  (key-duplicates)'; exit 1")
        self.assertEqual(res.returncode, 8)
        self.assertNotIn("hunter2", res.stderr)
        for attendu in ("hook gitleaks", "overlook.yml:3", "ligne 4:1 (key-duplicates)"):
            self.assertIn(attendu, res.stderr)

    def test_secret_absent_de_l_environnement_des_hooks(self):
        with mock.patch.dict(os.environ, {"AWS_ACCESS_KEY_ID": "x", "DATABASE_URL": "y", "HTTPS_PROXY": "http://u:p@h"}):
            res = self.hooks('test -z "$AWS_ACCESS_KEY_ID$DATABASE_URL$HTTPS_PROXY"')
        self.assertEqual(res.returncode, 0, res.stderr)

    def test_hook_impossible(self):
        res = self.hooks("echo 'Executable `terraform` not found'; exit 1")
        self.assertEqual(res.returncode, 9)
        self.assertEqual(self.heads(), ["master"])

    def test_configuration_livree_refusee(self):
        res = self.run_cli("--hooks", files=[f"{self.src}:.pre-commit-config.yaml"])
        self.assertIn(res.returncode, (2, 5))

    def test_chemin_avec_espace(self):
        fake = self.bin / "pre-commit"
        fake.write_text("#!/bin/sh\nexit 0\n")
        fake.chmod(0o755)
        with mock.patch.dict(os.environ, {"PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}"}):
            res = self.run_cli("--hooks", files=[f"{self.src}:docker/a b.yml"])
        self.assertEqual(res.returncode, 0, res.stderr)


class SansHook(Fixture):
    def test_depot_sans_hook(self):
        res = self.run_cli("--hooks")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(json.loads(res.stdout)["hooks"], "absents")


if __name__ == "__main__":
    unittest.main()
