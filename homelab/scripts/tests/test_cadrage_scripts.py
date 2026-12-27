"""Tests des contrôles déterministes du Cadrage : `python3 -m unittest discover -s homelab/scripts/tests`."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(SCRIPTS / "sensors"))

import adr_status  # noqa: E402
import existing_config  # noqa: E402
import fqdn  # noqa: E402
import preselection_complete  # noqa: E402
import required_parameters  # noqa: E402
from sensorlib.secrets import secret_gaps  # noqa: E402

TFVARS = '''name = "sync-in"
# kuma_level = "FATAL"
kuma_level = "WARN"
main_group = "Canada"
service_url = [ "https://sync.example.test" ]
client_secret = "S3cr3tValue"
'''
COMPOSE = '''services:
  web:
    environment:
      - PAPERLESS_REDIS=redis://valkey:6379
    deploy:
      labels:
        - traefik.swarm.network=traefik_admin
'''


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        patcher = mock.patch.dict(os.environ, {"HOMELAB_DOMAIN": "example.test"})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.tmp.cleanup)

    def write(self, rel: str, text: str) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


class TestAdrStatus(Base):
    REL = "architecture/decisions/apps/sync-in/0001-installation.md"

    def code(self, rel: str = REL) -> int:
        return adr_status.check(self.root, Path(rel))[0]

    def test_statuses(self):
        for status, expected in (("Accepted", 0), ("Proposed", 1), ("Rejected", 1), ("Autre", 2)):
            self.write(self.REL, self.adr(status))
            self.assertEqual(self.code(), expected, status)

    @staticmethod
    def adr(status: str = "Accepted") -> str:
        return f"---\nauteurs: x\n---\n\n# T\n\n## Status\n\n{status}\n\n## Contexte\n\nc\n"

    def test_ambiguous_documents(self):
        for text in (self.adr("Proposed") + "\n## Status\n\nAccepted\n", "## Status\n\nAccepted\n"):
            self.write(self.REL, text)
            self.assertEqual(self.code(), 2, text)
        self.write("architecture/decisions/apps/note.md", self.adr())
        self.assertEqual(self.code("architecture/decisions/apps/note.md"), 2)

    def test_link_outside(self):
        self.write("ailleurs.md", self.adr())
        (self.root / self.REL).parent.mkdir(parents=True)
        (self.root / self.REL).symlink_to(self.root / "ailleurs.md")
        self.assertEqual(self.code(), 2)

    def test_missing_or_outside(self):
        self.assertEqual(self.code(), 2)
        self.write("note.md", "## Status\n\nAccepted\n")
        self.assertEqual(self.code("note.md"), 2)
        self.assertEqual(self.code("architecture/decisions/../../note.md"), 2)


class TestExistingConfig(Base):
    def setUp(self):
        super().setUp()
        self.write("terraform/swarm/sync-in/config.tfvars", TFVARS)
        self.write("docker/stacks/apps/sync-in.yml", COMPOSE)

    def read(self, target: str = "docker-swarm") -> dict:
        return existing_config.read(self.root, "sync-in", target)

    def test_values(self):
        out = self.read()
        values = {k: v.get("recommande", v.get("propositions")) for k, v in out["sections"].items()}
        self.assertEqual(values, {"kuma": "WARN", "fqdn": "sync.example.test", "main_group": "Canada",
                                  "groupe_additionnel": [], "reseau": "traefik_admin", "valkey": "true"})
        self.assertEqual(out["non_lues"], {})
        self.assertNotIn("S3cr3tValue", json.dumps(out))

    def test_ambiguous_or_unknown_gives_no_proposal(self):
        self.write("terraform/swarm/sync-in/config.tfvars",
                   'main_group = "Inconnu"\nservice_url = ["https://a.example.test", "https://b.example.test"]\n')
        self.write("docker/stacks/autre/sync-in.yaml", COMPOSE)
        out = self.read()
        self.assertEqual(set(out["non_lues"]), {"kuma", "fqdn", "main_group", "reseau", "valkey"})

    def test_foreign_domain_is_not_proposed(self):
        self.write("terraform/swarm/sync-in/config.tfvars", 'service_url = ["https://sync.other.test"]\n')
        self.assertIn("fqdn", self.read()["non_lues"])

    def test_proxmox_reads_tfvars_only(self):
        self.write("terraform/services/sync-in/config.tfvars", 'kuma_level = "ERROR"\n')
        out = self.read("proxmox")
        self.assertEqual(set(out["sections"]), {"kuma", "main_group", "groupe_additionnel"})
        self.assertIn("sans_objet", out["sections"]["main_group"])
        self.assertEqual(set(out["non_lues"]), {"fqdn"})

    def test_partial_network_comments_and_valkey(self):
        self.write("terraform/swarm/sync-in/config.tfvars",
                   '/* kuma_level = "FATAL" */\nskip_path_regex = ["^/api/*"]\nkuma_level = "WARN" # x\n')
        self.write("docker/stacks/apps/sync-in.yml",
                   'NO_REDIS: "1"  # redis://x\nlabels:\n  - traefik.swarm.network=traefik_admin.evil\n')
        out = self.read()
        self.assertEqual(out["sections"]["kuma"]["recommande"], "WARN")
        self.assertIn("reseau", out["non_lues"])
        self.assertEqual(out["non_lues"]["valkey"], "non déterminé")
        self.write("terraform/swarm/sync-in/config.tfvars", 'kuma_level = "WARN"\n/* ouvert\n')
        self.assertIn("kuma", self.read()["non_lues"])

    def test_link_outside_is_not_read(self):
        with tempfile.TemporaryDirectory() as other:
            target = Path(other) / "config.tfvars"
            target.write_text(TFVARS, encoding="utf-8")
            link = self.root / "terraform/swarm/sync-in/config.tfvars"
            link.unlink()
            link.symlink_to(target)
            self.assertIn("kuma", self.read()["non_lues"])

    def test_linked_compose_outside_is_not_read(self):
        with tempfile.TemporaryDirectory() as other:
            (Path(other) / "sync-in.yml").write_text(COMPOSE, encoding="utf-8")
            compose = self.root / "docker/stacks/apps/sync-in.yml"
            compose.unlink()
            compose.symlink_to(Path(other) / "sync-in.yml")
            self.assertIn("reseau", self.read()["non_lues"])
            compose.unlink()
            compose.parent.rmdir()
            compose.parent.symlink_to(other)
            self.assertIn("reseau", self.read()["non_lues"])

    def test_missing_domain_reason(self):
        with mock.patch.dict(os.environ, {"HOMELAB_DOMAIN": ""}):
            self.assertIn("HOMELAB_DOMAIN", self.read()["non_lues"]["fqdn"])

    def test_unknown_stack(self):
        self.assertIsNone(existing_config.read(self.root, "absente", "docker-swarm"))
        self.assertEqual(existing_config.main(["--work-dir", str(self.root), "--stack", "../x",
                                               "--cible", "proxmox"]), 2)


class TestFqdn(Base):
    def test_derive(self):
        self.assertEqual(fqdn.derive("sync-in"), "sync-in.example.test")
        self.assertEqual(fqdn.derive("a.sync"), "a.sync.example.test")

    def test_invalid(self):
        self.assertEqual(fqdn.main(["--stack", "sync-in", "--sous-domaine", ""]), 2)
        for bad in ("", "Sync", "a b", "x.example.test", "example.test", "a..b", "-a"):
            with self.assertRaises(ValueError, msg=bad):
                fqdn.derive(bad)

    def test_unknown_domain(self):
        with mock.patch.dict(os.environ, {"HOMELAB_DOMAIN": ""}):
            self.assertEqual(fqdn.main(["--stack", "sync-in"]), 2)


class TestInducedKeysAndSecrets(Base):
    @staticmethod
    def gaps(params: dict, scope: str | None = None) -> str:
        return " ".join(required_parameters.check(params, scope)[0])

    def test_version_key_on_swarm(self):
        params = {"cible": "swarm", "vault": {"secrets": [], "variables": []}}
        self.assertIn("clé de version", self.gaps(params, "new-stack"))
        self.assertNotIn("clé de version", self.gaps(params, "infra-terraform"))
        self.assertNotIn("clé de version", self.gaps({**params, "cible": "proxmox"}))

    def test_oidc_needs_a_secret(self):
        params = {"auth_type": "oidc", "vault": {"secrets": [], "variables": []}}
        self.assertIn("au moins un secret", self.gaps(params))

    def test_secrets_reported_without_value(self):
        for bad in ("postgres://app:S3cr3t@db/x", "mot de passe : Abc123!x", "-----BEGIN PRIVATE KEY-----",
                    "glpat-" + "a" * 20):
            found = secret_gaps({"vault": {"variables": [{"besoin": bad}]}})
            self.assertTrue(found, bad)
            self.assertNotIn(bad, " ".join(found))

    def test_bypasses_are_closed(self):
        for bad in ("redis://:MotDePasse99@valkey:6379/0", "SECRET_KEY=abc123def", "DB_PASSWORD_PROD=abc123def",
                    "secretKey: abc123def", "pwd=abc123def", 'password: "deux mots secrets"', "password: $Abc12345",
                    "pass\u200bword: abc123def", "password：abc123def", "hvs." + "a1" * 12, "Bearer abc123def456ghi789",
                    "ghu_" + "a" * 24, "-----BEGIN PGP PRIVATE KEY BLOCK-----"):
            self.assertTrue(secret_gaps({"besoin": bad}), bad)

    def test_references_durations_versions(self):
        for ok in ("token: 300000ms", "token: v1.2.3-rc1", "DB_PASSWORD_FILE=/run/secrets/db1", "password: ${DB_PASS}",
                   "password: $DB_PASSWORD", "password: <à fournir>", "token : lecture seule"):
            self.assertEqual(secret_gaps({"besoin": ok}), [], ok)

    def test_key_names_are_not_echoed(self):
        token = "ghp_" + "a1" * 12
        found = " ".join(secret_gaps({token: "password: abc123def"}))
        self.assertIn("<clé>", found)
        self.assertNotIn(token, found)

    def test_preselection_reports_secrets_too(self):
        found = preselection_complete.check({"auth": {"source": "https://app:S3cr3t@doc.example.test/"}})
        self.assertIn("auth.source : identifiant en clair", " ".join(found))

    def test_plain_text_is_not_a_secret(self):
        for ok in ("jeton API, token : lecture seule", "client secret OIDC", "https://sync.example.test/cb",
                   "/mnt/datas/${ENVIRONMENT}/services/nom-de-stack-tres-long-pour-le-test"):
            self.assertEqual(secret_gaps({"besoin": ok}), [], ok)


if __name__ == "__main__":
    unittest.main()
