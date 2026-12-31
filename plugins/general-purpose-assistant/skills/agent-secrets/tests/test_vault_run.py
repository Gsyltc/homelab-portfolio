#!/usr/bin/env python3
"""Tests de vault-run.sh : faux curl, valeurs synthétiques, aucun réseau."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "vault-run.sh"

FAKE_CURL = r'''#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
url = args[-1]
body = sys.stdin.read() if "@-" in args else ""
header = open(args[args.index("-K") + 1]).read() if "-K" in args else ""
with open(os.environ["FAKE_LOG"], "a") as log:
    log.write(json.dumps({"args": args, "url": url, "body": body, "header": header}) + "\n")
for suffix, status, payload in json.loads(os.environ["FAKE_ROUTES"]):
    if url.endswith(suffix):
        print(json.dumps(payload) + "\n" + str(status), end="")
        sys.exit(0)
print("{}\n404", end="")
'''

PASSWORD = "synthetic-password &=+"
SECRET = {"N8N_API_KEY": "synthetic-value", "MULTI_LINE": "a\nb\n", "COUNT": 3}


def routes(secret=SECRET, name="agent-marilyne", **status):
    return [
        ["/application/o/token/", status.get("oidc", 200), {"access_token": "synthetic.jwt"}],
        ["/v1/auth/agent-jwt/login", status.get("login", 200),
         {"auth": {"client_token": "hvs.synthetic", "entity_id": "1111-2222"}}],
        ["/v1/identity/entity/id/1111-2222", status.get("entity", 200), {"data": {"name": name}}],
        ["/v1/agents_secrets/data/demo-workflow/agent-marilyne", status.get("read", 200),
         {"data": {"data": secret}}],
        ["/v1/auth/token/revoke-self", 204, {}],
    ]


class VaultRun(unittest.TestCase):
    def run_script(self, args=None, fake_routes=None, **env):
        with tempfile.TemporaryDirectory() as tmp:
            curl = Path(tmp) / "curl"
            curl.write_text(FAKE_CURL)
            curl.chmod(0o755)
            log = Path(tmp) / "log"
            full = {
                "PATH": f"{tmp}:{os.environ['PATH']}",
                "FAKE_LOG": str(log),
                "FAKE_ROUTES": json.dumps(fake_routes or routes()),
                "VAULT_ADDR": "https://vault.test/",
                "AGENT_OIDC_TOKEN_URL": "https://auth.test/application/o/token/",
                "AGENT_OIDC_CLIENT_ID": "client",
                "AGENT_OIDC_USERNAME": "agent-marilyne",
                "AGENT_OIDC_APP_PASSWORD": PASSWORD,
                **env,
            }
            if args is None:
                args = ["--workflow", "demo-workflow", "--", sys.executable, "-c",
                        "import json,os;print(json.dumps({k:os.environ.get(k) for k in "
                        "['N8N_API_KEY','MULTI_LINE','COUNT','AGENT_OIDC_APP_PASSWORD']}))"]
            result = subprocess.run(["bash", str(SCRIPT), *args], env=full,
                                    capture_output=True, text=True, timeout=30)
            calls = [json.loads(l) for l in log.read_text().splitlines()] if log.exists() else []
            return result, calls

    def test_exports_secret_to_command_only(self):
        result, calls = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {
            "N8N_API_KEY": "synthetic-value", "MULTI_LINE": "a\nb\n", "COUNT": "3",
            "AGENT_OIDC_APP_PASSWORD": None})
        self.assertEqual(result.stderr, "")
        # revoked once, after the secret read and before the command
        self.assertEqual([c["url"].rsplit("/", 1)[-1] for c in calls],
                         ["", "login", "1111-2222", "agent-marilyne", "revoke-self"])

    def test_no_secret_in_curl_arguments(self):
        _, calls = self.run_script()
        argv = " ".join(a for c in calls for a in c["args"])
        for value in (PASSWORD, "synthetic.jwt", "hvs.synthetic", "synthetic-value"):
            self.assertNotIn(value, argv)
        self.assertIn("password=synthetic-password%20%26%3D%2B", calls[0]["body"])
        self.assertIn("hvs.synthetic", calls[2]["header"])

    def test_keys_prints_names_only(self):
        result, _ = self.run_script(["--workflow", "demo-workflow", "--keys"])
        self.assertEqual(result.stdout.split(), ["COUNT", "MULTI_LINE", "N8N_API_KEY"])

    def test_command_exit_code_is_propagated(self):
        result, _ = self.run_script(["--workflow", "demo-workflow", "--", "sh", "-c", "exit 7"])
        self.assertEqual(result.returncode, 7)

    def assert_blocked(self, expected, fake_routes=None, args=None, revoked=True, **env):
        args = args or ["--workflow", "demo-workflow", "--", "echo", "LAUNCHED"]
        result, calls = self.run_script(args, fake_routes, **env)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertNotIn("LAUNCHED", result.stdout)
        self.assertIn(expected, result.stderr)
        for value in (PASSWORD, "synthetic.jwt", "hvs.synthetic", "synthetic-value"):
            self.assertNotIn(value, result.stdout + result.stderr)
        if revoked and any(c["header"] for c in calls):
            self.assertTrue(calls[-1]["url"].endswith("revoke-self"))
        return calls

    def test_unexpected_entity_name(self):
        self.assert_blocked("identité Vault", routes(name="entity_abc"))

    def test_entity_lookup_denied(self):
        self.assert_blocked("identité Vault", routes(entity=403))

    def test_secret_missing_or_denied(self):
        self.assert_blocked("aucun secret", routes(read=404))
        self.assert_blocked("lecture refusée", routes(read=403))

    def test_authentication_failures(self):
        self.assert_blocked("Authentik refuse", routes(oidc=400))
        self.assert_blocked("Vault refuse", routes(login=400))

    def test_reserved_or_invalid_key_blocks_everything(self):
        for key in ("PATH", "HOME", "BASH_ENV", "LD_PRELOAD", "MULTICA_TOKEN", "api-key",
                    "A=B", "OK\n", "_as_cmd", "ENV", "PS4", "IFS",
                    "PYTHONPATH", "NODE_OPTIONS", "GIT_SSH_COMMAND", "https_proxy", "NO_PROXY",
                    "SSL_CERT_FILE", "CURL_CA_BUNDLE", "DYLD_INSERT_LIBRARIES", "GCONV_PATH",
                    "AGENT_OIDC_TOKEN_URL"):
            with self.subTest(key=key):
                self.assert_blocked("refusée", routes({"GOOD": "synthetic-value", key: "x"}))

    def test_reserved_key_blocks_keys_listing(self):
        result, _ = self.run_script(["--workflow", "demo-workflow", "--keys"], routes({"_as_x": "x"}))
        self.assertEqual((result.returncode, result.stdout), (1, ""))
        self.assertIn('"_as_x"', result.stderr)

    def test_malformed_token_never_reaches_curl(self):
        bad = routes()
        bad[1][2]["auth"]["client_token"] = 'x"\noutput = "/tmp/x'
        result, calls = self.run_script(["--workflow", "demo-workflow", "--", "true"], bad)
        self.assertEqual(result.returncode, 1)
        self.assertEqual([c["header"] for c in calls], ["", ""])

    def test_invalid_value(self):
        for value in (None, {"a": 1}, ["a"], "a\u0000b"):
            with self.subTest(value=value):
                self.assert_blocked("valeur refusée", routes({"GOOD": value}))

    def test_every_required_variable_missing_halts_and_asks_the_human(self):
        for name in ("VAULT_ADDR", "AGENT_OIDC_TOKEN_URL", "AGENT_OIDC_CLIENT_ID",
                     "AGENT_OIDC_USERNAME", "AGENT_OIDC_APP_PASSWORD"):
            with self.subTest(name=name):
                calls = self.assert_blocked("demander à l'humain", revoked=False, **{name: ""})
                self.assertEqual(calls, [])

    def test_mount_and_role_default_then_override(self):
        _, calls = self.run_script()
        self.assertTrue(calls[1]["url"].endswith("/v1/auth/agent-jwt/login"))
        self.assertEqual(json.loads(calls[1]["body"])["role"], "agents")
        custom = [["/application/o/token/", 200, {"access_token": "synthetic.jwt"}],
                  ["/v1/auth/autre/login", 200, {"auth": {"client_token": "hvs.synthetic", "entity_id": "1111-2222"}}],
                  ["/v1/identity/entity/id/1111-2222", 200, {"data": {"name": "agent-marilyne"}}],
                  ["/v1/agents_secrets/data/demo-workflow/agent-marilyne", 200, {"data": {"data": SECRET}}],
                  ["/v1/auth/token/revoke-self", 204, {}]]
        result, calls = self.run_script(fake_routes=custom, AGENT_VAULT_AUTH_MOUNT="autre", AGENT_VAULT_ROLE="role-b")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(calls[1]["body"])["role"], "role-b")

    def test_requested_scopes_include_profile(self):
        _, calls = self.run_script()
        self.assertIn("scope=openid%20profile%20email", calls[0]["body"])

    def test_bad_input_makes_no_call(self):
        cases = [
            ({"args": ["--workflow", "../x", "--", "true"]}, "--workflow"),
            ({"args": ["--workflow", "demo-workflow"]}, "commande absente"),
            ({"AGENT_OIDC_USERNAME": "agent-a/../b"}, "agent-<nom>"),
            ({"AGENT_OIDC_APP_PASSWORD": ""}, "AGENT_OIDC_APP_PASSWORD"),
            ({"VAULT_ADDR": "http://vault.test"}, "https://"),
            ({"AGENT_VAULT_AUTH_MOUNT": "a/../b"}, "AGENT_VAULT_AUTH_MOUNT"),
            ({"AGENT_VAULT_ROLE": "x y"}, "AGENT_VAULT_ROLE"),
        ]
        for kwargs, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual(self.assert_blocked(expected, revoked=False, **kwargs), [])


if __name__ == "__main__":
    unittest.main()
