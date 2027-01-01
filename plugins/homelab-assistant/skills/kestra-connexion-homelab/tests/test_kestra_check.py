"""Tests hors ligne : un faux curl enregistre ses arguments et son entrée standard."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "kestra_check.py"
PASSWORD = 'p4ss"w\\ord'

FAKE_CURL = r'''#!/usr/bin/env python3
import json, os, sys
args, stdin = sys.argv[1:], sys.stdin.read()
body = json.loads(args[args.index("--data") + 1]) if "--data" in args else None
with open(os.environ["LOG"], "a") as log:
    log.write(json.dumps({"args": args, "stdin": stdin, "body": body}) + "\n")
status = int(os.environ.get("STATUS", "200"))
if body is None:
    answer = json.dumps({"version": "2.1.3", "secret": "NE-PAS-AFFICHER"})
else:
    tools = [{"name": os.environ.get("TOOL", "deploy_stack"),
              "inputSchema": {"properties": {"mode": {}}}}]
    answer = "event: message\ndata: " + json.dumps(
        {"jsonrpc": "2.0", "id": body.get("id"), "result": {"tools": tools}})
sys.stdout.write(f"HTTP/2 {status}\r\nmcp-session-id: s1\r\n\r\n{answer}\n")
'''


class KestraCheck(unittest.TestCase):
    def run_check(self, **extra):
        with tempfile.TemporaryDirectory() as folder:
            curl = Path(folder, "curl")
            curl.write_text(FAKE_CURL)
            curl.chmod(0o755)
            log = Path(folder, "log")
            env = {"PATH": folder + os.pathsep + os.environ["PATH"], "LOG": str(log),
                   "HOMELAB_DOMAIN": "example.test", "AUTHENTIK_APP_USER": "agent",
                   "AUTHENTIK_APP_PASSWORD": PASSWORD, **extra}
            done = subprocess.run([sys.executable, str(SCRIPT)], env=env,
                                  capture_output=True, text=True, check=False)
            calls = [json.loads(x) for x in log.read_text().splitlines()] if log.exists() else []
        for text in (done.stdout, done.stderr):
            self.assertNotIn(PASSWORD, text)
            self.assertNotIn("example.test", text)
            self.assertNotIn("NE-PAS-AFFICHER", text)
        return done, calls

    def test_access(self):
        done, calls = self.run_check()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(done.stdout)["tools"],
                         [{"name": "deploy_stack", "inputs": ["mode"]}])
        self.assertEqual([c["body"] and c["body"]["method"] for c in calls],
                         [None, "initialize", "notifications/initialized", "tools/list"])
        for call in calls:
            self.assertEqual(call["stdin"], 'user = "agent:p4ss\\"w\\\\ord"\n')
            self.assertNotIn(PASSWORD, " ".join(call["args"]))
            self.assertFalse({"-u", "-L", "-v"} & set(call["args"]))
            self.assertNotIn("/flows", call["args"][-1])

    def test_missing_tool(self):
        self.assertEqual(self.run_check(TOOL="hello_world")[0].returncode, 1)

    def test_redirect_stops_at_first_request(self):
        done, calls = self.run_check(STATUS="302")
        self.assertEqual((done.returncode, len(calls)), (2, 1))
        self.assertIn("302", done.stderr)

    def test_missing_variable_sends_nothing(self):
        done, calls = self.run_check(AUTHENTIK_APP_PASSWORD="")
        self.assertEqual((done.returncode, calls), (2, []))
        self.assertIn("AUTHENTIK_APP_PASSWORD", done.stderr)
        self.assertIn("AGENT_OIDC_APP_PASSWORD", done.stderr)

    def test_agent_identity_used_without_app_variables(self):
        done, calls = self.run_check(AUTHENTIK_APP_USER="", AUTHENTIK_APP_PASSWORD="",
                                     AGENT_OIDC_USERNAME="judith", AGENT_OIDC_APP_PASSWORD="autre")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual({c["stdin"] for c in calls}, {'user = "judith:autre"\n'})

    def test_app_variables_win_and_no_second_attempt(self):
        done, calls = self.run_check(STATUS="401", AGENT_OIDC_USERNAME="judith",
                                     AGENT_OIDC_APP_PASSWORD="autre")
        self.assertEqual((done.returncode, len(calls)), (2, 1))
        self.assertTrue(calls[0]["stdin"].startswith('user = "agent:'))

    def test_pairs_are_never_mixed(self):
        done, calls = self.run_check(AUTHENTIK_APP_PASSWORD="", AGENT_OIDC_USERNAME="judith",
                                     AGENT_OIDC_APP_PASSWORD="autre")
        self.assertEqual({c["stdin"] for c in calls}, {'user = "judith:autre"\n'})

    def test_domain_cannot_redirect_credentials(self):
        done, calls = self.run_check(HOMELAB_DOMAIN="x.test/@evil")
        self.assertEqual((done.returncode, calls), (2, []))


if __name__ == "__main__":
    unittest.main()
