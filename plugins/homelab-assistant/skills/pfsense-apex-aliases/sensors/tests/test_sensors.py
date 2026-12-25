"""Tests hors ligne des sensors et de l'orchestrateur `pfsense-apex-aliases`.

Aucun accès réseau, aucun secret, aucune config réelle du homelab.
Exécution :
  python3 -m unittest discover -s plugins/homelab-assistant/skills/pfsense-apex-aliases/sensors/tests
"""

from __future__ import annotations

import copy
import struct
import sys
import tempfile
import unittest
import socket
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(SCRIPTS / "sensors"))

import _nexus as nx  # noqa: E402
import apex_alias_dns as dns_sensor  # noqa: E402
import apex_alias_state as state_sensor  # noqa: E402
import apex_config_backup as backup_sensor  # noqa: E402
import pfsense_apex_aliases as orchestrator  # noqa: E402

DOMAIN = "example.test"
APEX_IP = "192.0.2.20"


def sample_config() -> dict:
    return {
        "enable": True,
        "hosts": [
            {
                "host": "",
                "domain": DOMAIN,
                "ip": APEX_IP,
                "descr": "Datacenter",
                "aliases": [
                    {"host": "alpha", "domain": DOMAIN, "description": "Alpha"},
                    {"host": "beta", "domain": DOMAIN, "description": "Beta"},
                ],
            },
            {"host": "autre", "domain": DOMAIN, "ip": "192.0.2.30", "descr": "Autre", "aliases": []},
        ],
        "domainoverrides": [],
    }


def sample_backup(tmp: Path, config: dict | None = None) -> Path:
    cfg = config or sample_config()
    path = tmp / "backup.json"
    nx.write_backup(path, {
        "schema": nx.BACKUP_SCHEMA,
        "created_at_utc": nx.now_utc(),
        "nexus_host": "firewall.test:8443",
        "device_id": "localhost",
        "apex_domain": DOMAIN,
        "config_sha256": nx.config_hash(cfg),
        "config": cfg,
    })
    return path


class TestOperation(unittest.TestCase):
    def test_add_and_delete_touch_only_one_alias(self):
        before = sample_config()
        added, changed = orchestrator.apply_operation(before, "gamma", DOMAIN, "Gamma", "add")
        self.assertTrue(changed)
        self.assertEqual(before, sample_config(), "la config source ne doit pas être mutée")
        apex = nx.find_apex(added)
        self.assertEqual(len(apex["aliases"]), 3)
        self.assertEqual(apex["aliases"][-1]["description"], "Gamma")

        removed, changed = orchestrator.apply_operation(added, "alpha", DOMAIN, "", "delete")
        self.assertTrue(changed)
        keys = [nx.alias_key(a) for a in nx.find_apex(removed)["aliases"]]
        self.assertNotIn(("alpha", DOMAIN), keys)
        self.assertIn(("beta", DOMAIN), keys)
        self.assertIn(("gamma", DOMAIN), keys)
        self.assertEqual(removed["hosts"][1], before["hosts"][1])

    def test_idempotence_and_invalid_label(self):
        before = sample_config()
        _, changed = orchestrator.apply_operation(before, "ALPHA", DOMAIN, "", "add")
        self.assertFalse(changed)
        _, changed = orchestrator.apply_operation(before, "inconnu", DOMAIN, "", "delete")
        self.assertFalse(changed)
        with self.assertRaises(nx.NexusError):
            orchestrator.apply_operation(before, "bad.label", DOMAIN, "", "add")


class TestBackupSensor(unittest.TestCase):
    def test_backup_integrity(self):
        with tempfile.TemporaryDirectory() as d:
            path = sample_backup(Path(d))
            res = backup_sensor.evaluer(str(path))
            self.assertEqual(res["verdict"], nx.OK)
            self.assertEqual(Path(path).stat().st_mode & 0o777, 0o600)

    def test_backup_bad_hash_and_missing(self):
        with tempfile.TemporaryDirectory() as d:
            path = sample_backup(Path(d))
            payload = nx.read_backup(path)
            payload["config_sha256"] = "0" * 64
            path.write_text(__import__("json").dumps(payload), encoding="utf-8")
            self.assertEqual(backup_sensor.evaluer(str(path))["verdict"], nx.UNAVAILABLE)
            self.assertEqual(backup_sensor.evaluer(str(Path(d) / "absent.json"))["verdict"], nx.UNAVAILABLE)


class TestStateSensor(unittest.TestCase):
    def test_add_then_delete_verdicts(self):
        before = sample_config()
        added, _ = orchestrator.apply_operation(before, "gamma", DOMAIN, "Gamma", "add")
        res = state_sensor.evaluer(added, {"dirty_subsystems": {}}, before, "gamma", DOMAIN, "present")
        self.assertEqual(res["verdict"], nx.OK, res["details"])

        deleted, _ = orchestrator.apply_operation(added, "gamma", DOMAIN, "", "delete")
        res = state_sensor.evaluer(deleted, {"dirty_subsystems": {}}, before, "gamma", DOMAIN, "absent")
        self.assertEqual(res["verdict"], nx.OK, res["details"])

    def test_detects_missing_alias_orphan_and_dirty(self):
        before = sample_config()
        res = state_sensor.evaluer(before, {"dirty_subsystems": {}}, before, "gamma", DOMAIN, "present")
        self.assertEqual(res["verdict"], nx.GAP)

        tampered = copy.deepcopy(before)
        nx.find_apex(tampered)["ip"] = "192.0.2.99"
        res = state_sensor.evaluer(tampered, {"dirty_subsystems": {}}, before, "alpha", DOMAIN, "present")
        self.assertEqual(res["verdict"], nx.GAP)

        res = state_sensor.evaluer(before, {"dirty_subsystems": {"unbound": True}}, before, "alpha", DOMAIN, "present")
        self.assertEqual(res["verdict"], nx.GAP)


class TestDnsSensor(unittest.TestCase):
    def test_name_roundtrip_and_response_parsing(self):
        name = dns_sensor._encode_name("alpha.example.test")
        decoded, offset = dns_sensor._decode_name(name, 0)
        self.assertEqual(decoded, "alpha.example.test")
        self.assertEqual(offset, len(name))

        ident = 0x1234
        rr = dns_sensor._encode_name("alpha.example.test") + struct.pack("!HHIH", 1, 1, 60, 4) + socket.inet_aton(APEX_IP)
        message = struct.pack("!HHHHHH", ident, 0x8180, 1, 1, 0, 0) + dns_sensor._encode_name("alpha.example.test") + struct.pack("!HH", 1, 1) + rr
        ips, cname = dns_sensor._parse_response(message, ident)
        self.assertEqual(ips, [APEX_IP])
        self.assertIsNone(cname)
        self.assertEqual(dns_sensor.evaluer(ips, "present", APEX_IP, "alpha.example.test", "dns.test")["verdict"], nx.OK)
        self.assertEqual(dns_sensor.evaluer(ips, "absent", APEX_IP, "alpha.example.test", "dns.test")["verdict"], nx.GAP)
        self.assertEqual(dns_sensor.evaluer([], "absent", APEX_IP, "alpha.example.test", "dns.test")["verdict"], nx.OK)


if __name__ == "__main__":
    unittest.main()
