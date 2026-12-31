#!/usr/bin/env python3
"""Tests hors ligne de provision_agent_accounts.py : Authentik et Multica sont simulés."""
import contextlib
import io
import re
import sys
import unittest
from pathlib import Path

import os  # noqa: E402

# Tests hermétiques : l'environnement réel (accessor, jetons) ne doit pas influencer les résultats.
for _k in ("VAULT_JWT_ACCESSOR", "VAULT_JWT_ROLE", "VAULT_TOKEN", "VAULT_WRITE_APPROLE_ROLE_ID",
           "VAULT_WRITE_APPROLE_SECRET_ID", "VAULT_ADDR"):
    os.environ.pop(_k, None)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import provision_agent_accounts as pa  # noqa: E402

SECRET_KEY = "S3CRET-APP-PASSWORD-VALUE"
CLIENT_SECRET = "S3CRET-CLIENT-SECRET"
GROUP_PK = "g-1"


def page(items):
    return 200, {"pagination": {"next": 0}, "results": items}


class FakeAuthentik:
    """Transport simulé : état en mémoire, journal des écritures."""

    def __init__(self):
        self.groups = [{"pk": GROUP_PK, "name": "gaston-agents"}]
        self.users = []
        self.tokens = []
        self.providers = []
        self.apps = []
        self.bindings = []
        self.writes = []
        self.fail_view_key = False
        self.me_superuser = True
        self.force_token_owner = None  # simule POST core/tokens/ par un non-superutilisateur
        self.key_reads = 0
        self.fail_add_user = False

    def __call__(self, method, path, params, body):
        params = params or {}
        if method != "GET":
            self.writes.append((method, path, body))
        if path == "core/users/me/":
            return 200, {"user": {"username": "sylvain", "is_superuser": self.me_superuser}}
        if path == "core/groups/":
            if method == "POST":
                g = {"pk": f"g-{len(self.groups) + 1}", **body}
                self.groups.append(g)
                return 201, g
            return page([g for g in self.groups if g["name"] == params.get("name")])
        if path == "core/users/service_account/" and method == "POST":
            pk = 100 + len(self.users)
            u = {"pk": pk, "username": body["name"], "name": body["name"], "type": "service_account",
                 "path": "goauthentik.io/service-accounts", "groups": []}
            self.users.append(u)
            self.tokens.append({"identifier": f"service-account-{body['name']}-password", "intent": "app_password",
                                "user": pk, "user_obj": {"username": body["name"]}, "key": SECRET_KEY,
                                "expiring": body.get("expiring"), "expires": body.get("expires")})
            return 200, {"username": body["name"], "user_uid": f"uid-{pk}", "user_pk": pk, "token": SECRET_KEY}
        m = re.fullmatch(r"core/groups/([^/]+)/add_user/", path)
        if m and method == "POST":
            if self.fail_add_user:
                return 403, {"detail": "refusé"}
            u = next(u for u in self.users if u["pk"] == body["pk"])
            u["groups"].append(m.group(1))
            return 204, None
        if path == "core/users/":
            if method == "POST":
                u = {"pk": 100 + len(self.users), **body}
                self.users.append(u)
                return 201, u
            return page([u for u in self.users if u["username"] == params.get("username")])
        m = re.fullmatch(r"core/users/(\d+)/", path)
        if m and method == "PATCH":
            u = next(u for u in self.users if u["pk"] == int(m.group(1)))
            u.update(body)
            return 200, u
        if path == "core/tokens/":
            if method == "POST":
                user = self.force_token_owner or next(u for u in self.users if u["pk"] == body["user"])
                body = {**body, "user": user["pk"]}
                t = {**body, "user_obj": {"username": user["username"]}, "key": SECRET_KEY}
                self.tokens.append(t)
                return 201, {k: v for k, v in t.items() if k != "key"}
            return page([{k: v for k, v in t.items() if k != "key"} for t in self.tokens
                         if t["user_obj"]["username"] == params.get("user__username")])
        m = re.fullmatch(r"core/tokens/([^/]+)/(view_key/)?", path)
        if m:
            t = next((t for t in self.tokens if t["identifier"] == m.group(1)), None)
            if t is None or (m.group(2) and self.fail_view_key):
                return 404, None
            if method == "DELETE":
                self.tokens.remove(t)
                return 204, None
            self.key_reads += 1
            return 200, {"key": t["key"]}
        if path == "providers/oauth2/":
            if method == "POST":
                p = {"pk": 7, "client_id": "cid-123", "client_secret": CLIENT_SECRET, **body}
                self.providers.append(p)
                return 201, p
            return page([p for p in self.providers if p["name"] == params.get("name")])
        if path == "propertymappings/provider/scope/":
            return page([{"pk": "m-profile", "scope_name": "profile"}])
        if path == "crypto/certificatekeypairs/":
            return page([{"pk": "k-1", "name": "authentik Self-signed Certificate"}])
        if path.startswith("flows/instances/"):
            return 200, {"pk": "f-1"}
        if path == "core/applications/" and method == "POST":
            a = {"pk": "app-1", **body}
            self.apps.append(a)
            return 201, a
        m = re.fullmatch(r"core/applications/([^/]+)/", path)
        if m:
            a = next((a for a in self.apps if a["slug"] == m.group(1)), None)
            return (200, a) if a else (404, None)
        if path == "policies/bindings/":
            if method == "POST":
                self.bindings.append(body)
                return 201, body
            return page([b for b in self.bindings if b["target"] == params.get("target")])
        return 500, {"detail": "route inconnue"}


class FakeMultica(pa.Multica):
    def __init__(self, agents, envs=None, fail_set=False):
        super().__init__("multica-fake")
        self.agents = agents
        self.envs = envs or {}
        self.fail_set = fail_set
        self.set_calls = []
        self.list_only = False

    def list_agents(self):
        return self.agents

    def get_env(self, agent_id):
        if self.list_only:
            raise AssertionError("accounts ne doit pas appeler multica agent env")
        return dict(self.envs.get(agent_id, {}))

    def set_env(self, agent_id, env):
        if self.list_only:
            raise AssertionError("accounts ne doit pas appeler multica agent env")
        if self.fail_set:
            raise pa.ApiError("multica agent env : code 1")
        self.set_calls.append((agent_id, dict(env)))
        # Simule la réponse masquée de `env get` : les valeurs deviennent ****.
        self.envs[agent_id] = {k: pa.MASK for k in env}


AGENTS = [
    {"id": "id-stuart", "name": "Stuart - Tech Lead Homelab", "archived_at": None},
    {"id": "id-marilyne", "name": "Marilyne - Analyste QA Homelab", "archived_at": None},
    {"id": "id-andre", "name": "André - Expert n8n", "archived_at": None},
    {"id": "id-kestra", "name": "Spécialiste Kestra", "archived_at": None},
    {"id": "id-old", "name": "Ancien - Archivé", "archived_at": "2026-01-01T00:00:00Z"},
]
BASE_ARGS = ["--authentik-url", "https://auth.example"]
PROV_ARGS = ["provision", *BASE_ARGS, "--vault-addr", "https://vault.example", "--client-id", "cid-123"]


def run(argv, ak, mc=None):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = pa.main(argv, transport=ak, multica=mc)
    return code, out.getvalue() + err.getvalue()


def add_provider(ak):
    ak.providers.append({"pk": 7, "name": "vault", "client_id": "cid-123", "client_secret": CLIENT_SECRET,
                         "client_type": "confidential", "signing_key": "k-1",
                         "include_claims_in_id_token": True, "property_mappings": ["m-profile"]})


class NamesTest(unittest.TestCase):
    def test_slugs(self):
        self.assertEqual(pa.derive_slug("Stuart - Tech Lead Homelab"), "stuart")
        self.assertEqual(pa.derive_slug("André - Expert n8n"), "andre")
        self.assertEqual(pa.derive_slug("Spécialiste Kestra"), "kestra")
        self.assertEqual(pa.derive_slug("Zoé Marie – QA"), "zoe")

    def test_archived_excluded_and_collision(self):
        self.assertEqual(len(pa.build_agents(AGENTS, {})), 4)
        rows = [{"id": "1", "name": "Léa - A"}, {"id": "2", "name": "Lea - B"}]
        with self.assertRaises(pa.Fatal):
            pa.build_agents(rows, {})
        self.assertEqual(len(pa.build_agents(rows, {"lea - b": "lea-b"})), 2)

    def test_selection(self):
        agents = pa.build_agents(AGENTS, {})
        self.assertEqual([a.slug for a in pa.select_agents(agents, ["Marilyne"], [])], ["marilyne"])
        self.assertEqual([a.slug for a in pa.select_agents(agents, [], ["andré", "kestra"])], ["stuart", "marilyne"])
        with self.assertRaises(pa.Fatal):
            pa.select_agents(agents, ["inconnu"], [])


class ProvisionTest(unittest.TestCase):
    def test_dry_run_writes_nothing(self):
        ak, mc = FakeAuthentik(), FakeMultica(AGENTS)
        code, out = run([*PROV_ARGS, "--all", "--dry-run"], ak, mc)
        self.assertEqual(code, 0, out)
        self.assertEqual(ak.writes, [])
        self.assertEqual(mc.set_calls, [])
        self.assertIn("agent-stuart", out)
        self.assertIn("créerait le compte", out)

    def test_dry_run_missing_group_and_provider_still_reads_only(self):
        ak, mc = FakeAuthentik(), FakeMultica(AGENTS)
        ak.groups = []
        code, out = run(["provision", *BASE_ARGS, "--vault-addr", "https://vault.example", "--dry-run", "--all"], ak, mc)
        self.assertEqual(code, 0, out)
        self.assertEqual(ak.writes, [])
        self.assertIn("à créer", out)

    def test_single_agent_full_flow_and_no_secret_leak(self):
        ak = FakeAuthentik()
        existing = {"N8N_API_KEY": pa.MASK}
        mc = FakeMultica(AGENTS, envs={"id-marilyne": existing})
        code, out = run([*PROV_ARGS, "--only", "Marilyne"], ak, mc)
        self.assertEqual(code, 0, out)
        self.assertNotIn(SECRET_KEY, out)
        user = ak.users[0]
        self.assertEqual((user["username"], user["name"], user["type"], user["path"], user["groups"]),
                         ("agent-marilyne", "Marilyne - Analyste QA Homelab", "service_account",
                          "goauthentik.io/service-accounts/agents", [GROUP_PK]))
        self.assertEqual(len(ak.users), 1)
        token = ak.tokens[0]
        self.assertEqual(token["intent"], "app_password")
        self.assertTrue(token["expiring"])
        self.assertRegex(token["expires"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        (agent_id, env), = mc.set_calls
        self.assertEqual(agent_id, "id-marilyne")
        self.assertEqual(env["N8N_API_KEY"], pa.MASK)  # existant conservé
        self.assertEqual(env[pa.KEY_APP_PASSWORD], SECRET_KEY)
        self.assertEqual(env[pa.KEY_USERNAME], "agent-marilyne")
        self.assertEqual(env[pa.KEY_VAULT_ADDR], "https://vault.example")
        self.assertEqual(env[pa.KEY_TOKEN_URL], "https://auth.example/application/o/token/")
        self.assertEqual(env[pa.KEY_CLIENT_ID], "cid-123")

    def test_second_run_is_idempotent(self):
        ak = FakeAuthentik()
        mc = FakeMultica(AGENTS)
        run([*PROV_ARGS, "--only", "Marilyne"], ak, mc)
        writes, sets = len(ak.writes), len(mc.set_calls)
        code, out = run([*PROV_ARGS, "--only", "Marilyne"], ak, mc)
        self.assertEqual(code, 0, out)
        self.assertEqual((len(ak.writes), len(mc.set_calls)), (writes, sets))
        self.assertIn("[skip]", out)

    def test_existing_token_not_in_env_requires_rotation(self):
        ak = FakeAuthentik()
        mc = FakeMultica(AGENTS)
        run([*PROV_ARGS, "--only", "Marilyne"], ak, mc)
        mc.envs["id-marilyne"] = {}
        writes = len(ak.writes)
        code, out = run([*PROV_ARGS, "--only", "Marilyne"], ak, mc)
        self.assertEqual(code, 1)
        self.assertIn("--rotate-token", out)
        self.assertEqual(len(ak.writes), writes)

    def test_rotate_replaces_token(self):
        ak = FakeAuthentik()
        mc = FakeMultica(AGENTS)
        run([*PROV_ARGS, "--only", "Marilyne"], ak, mc)
        code, out = run([*PROV_ARGS, "--only", "Marilyne", "--rotate-token"], ak, mc)
        self.assertEqual(code, 0, out)
        self.assertEqual(len(ak.tokens), 1)
        self.assertEqual([w[0] for w in ak.writes[-2:]], ["DELETE", "POST"])
        self.assertEqual(len(mc.set_calls), 2)
        self.assertNotIn(SECRET_KEY, out)

    def test_env_failure_rolls_back_token_and_hides_secret(self):
        ak = FakeAuthentik()
        mc = FakeMultica(AGENTS, fail_set=True)
        code, out = run([*PROV_ARGS, "--only", "Marilyne"], ak, mc)
        self.assertEqual(code, 1)
        self.assertEqual(ak.tokens, [])
        self.assertIn("[échec]", out)
        self.assertNotIn(SECRET_KEY, out)

    def test_unreadable_key_deletes_token(self):
        ak = FakeAuthentik()
        ak.fail_view_key = True
        code, out = run([*PROV_ARGS, "--only", "Marilyne"], ak, FakeMultica(AGENTS))
        self.assertEqual(code, 1)
        self.assertEqual(ak.tokens, [])

    def test_existing_account_of_wrong_type_is_refused(self):
        ak = FakeAuthentik()
        ak.users.append({"pk": 1, "username": "agent-marilyne", "type": "internal", "path": "users", "groups": []})
        code, out = run([*PROV_ARGS, "--only", "Marilyne"], ak, FakeMultica(AGENTS))
        self.assertEqual(code, 1)
        self.assertEqual(ak.writes, [])

    def test_existing_account_drift_needs_option(self):
        ak = FakeAuthentik()
        ak.users.append({"pk": 1, "username": "agent-marilyne", "type": "service_account",
                         "path": "goauthentik.io/service-accounts", "groups": []})
        ak.tokens.append({"identifier": "x", "intent": "app_password", "user_obj": {"username": "agent-marilyne"},
                          "key": "k", "expires": "2027-01-01T00:00:00Z"})
        mc = FakeMultica(AGENTS, envs={"id-marilyne": {k: pa.MASK for k in pa.ENV_KEYS}})
        code, out = run([*PROV_ARGS, "--only", "Marilyne"], ak, mc)
        self.assertEqual(code, 1)
        self.assertIn("--repair-account", out)
        self.assertEqual(ak.writes, [])
        code, out = run([*PROV_ARGS, "--only", "Marilyne", "--repair-account"], ak, mc)
        self.assertEqual(code, 0, out)
        self.assertEqual(ak.users[0]["path"], "goauthentik.io/service-accounts/agents")
        self.assertEqual(ak.users[0]["groups"], [GROUP_PK])

    def test_exclude_and_names(self):
        ak, mc = FakeAuthentik(), FakeMultica(AGENTS)
        code, out = run([*PROV_ARGS, "--all", "--exclude", "Stuart", "--exclude", "Marilyne"], ak, mc)
        self.assertEqual(code, 0, out)
        self.assertEqual(sorted(u["username"] for u in ak.users), ["agent-andre", "agent-kestra"])

    def test_missing_group_is_created(self):
        ak = FakeAuthentik()
        ak.groups = []
        code, out = run([*PROV_ARGS, "--only", "Marilyne"], ak, FakeMultica(AGENTS))
        self.assertEqual(code, 0, out)
        self.assertEqual(ak.groups[0]["name"], "gaston-agents")
        self.assertEqual(ak.users[0]["groups"], [ak.groups[0]["pk"]])

    def test_requires_https_and_token(self):
        ak = FakeAuthentik()
        code, _ = run(["provision", "--all", "--authentik-url", "http://x", "--vault-addr", "https://v"], ak, FakeMultica(AGENTS))
        self.assertEqual(code, 2)
        code, _ = run(["provision", "--all", *BASE_ARGS, "--vault-addr", "http://v", "--client-id", "c"], ak, FakeMultica(AGENTS))
        self.assertEqual(code, 2)


ACC_ARGS = ["accounts", *BASE_ARGS]


class AgentSelectionTest(unittest.TestCase):
    def test_creation_commands_refuse_to_target_everyone_implicitly(self):
        for command in ("accounts", "vault-identities", "onboard", "provision"):
            for extra in ([], ["--exclude", "Stuart"], ["--only", "Marilyne", "--all"]):
                with self.subTest(command=command, extra=extra):
                    ak, mc = FakeAuthentik(), FakeMultica(AGENTS)
                    code, out = run([command, *BASE_ARGS, *extra], ak, mc)
                    self.assertEqual(code, 2, out)
                    self.assertIn("--all", out)


class SuperuserGuardTest(unittest.TestCase):
    def test_non_superuser_stops_before_any_write(self):
        ak = FakeAuthentik()
        ak.me_superuser = False
        mc = FakeMultica(AGENTS)
        code, out = run([*PROV_ARGS, "--only", "Marilyne"], ak, mc)
        self.assertEqual(code, 2)
        self.assertIn("superutilisateur", out)
        self.assertEqual(ak.writes, [])
        self.assertEqual(mc.set_calls, [])
        self.assertEqual(ak.key_reads, 0)

    def test_non_superuser_stops_in_dry_run_too(self):
        ak = FakeAuthentik()
        ak.me_superuser = False
        code, _ = run([*PROV_ARGS, "--all", "--dry-run"], ak, FakeMultica(AGENTS))
        self.assertEqual(code, 2)

    def test_token_owned_by_someone_else_is_deleted_and_key_not_read(self):
        ak = FakeAuthentik()
        ak.force_token_owner = {"pk": 1, "username": "sylvain"}
        mc = FakeMultica(AGENTS)
        code, out = run([*PROV_ARGS, "--only", "Marilyne"], ak, mc)
        self.assertEqual(code, 1)
        self.assertIn("n'appartient pas à agent-marilyne", out)
        self.assertEqual(ak.key_reads, 0)
        self.assertEqual(ak.tokens, [])
        self.assertEqual(mc.set_calls, [])
        self.assertNotIn(SECRET_KEY, out)

    def test_setup_does_not_require_superuser_check(self):
        ak = FakeAuthentik()
        ak.me_superuser = False
        code, _ = run(["setup", *BASE_ARGS, "--dry-run"], ak)
        self.assertEqual(code, 0)


class AccountsTest(unittest.TestCase):
    def mc(self):
        mc = FakeMultica(AGENTS)
        mc.list_only = True
        return mc

    def test_creates_account_with_app_password_and_never_reads_the_key(self):
        ak, mc = FakeAuthentik(), self.mc()
        code, out = run([*ACC_ARGS, "--only", "Marilyne"], ak, mc)
        self.assertEqual(code, 0, out)
        self.assertEqual([(m, p) for m, p, _ in ak.writes],
                         [("POST", "core/users/service_account/"), ("POST", f"core/groups/{GROUP_PK}/add_user/"),
                          ("PATCH", "core/users/100/")])
        user = ak.users[0]
        self.assertEqual((user["username"], user["name"], user["type"], user["path"], user["groups"]),
                         ("agent-marilyne", "Marilyne - Analyste QA Homelab", "service_account",
                          "goauthentik.io/service-accounts/agents", [GROUP_PK]))
        self.assertEqual(ak.writes[0][2]["create_group"], False)
        self.assertTrue(ak.writes[0][2]["expiring"])
        self.assertEqual(len(ak.tokens), 1)
        self.assertEqual(ak.tokens[0]["identifier"], "service-account-agent-marilyne-password")
        self.assertEqual(ak.key_reads, 0)
        self.assertEqual(mc.set_calls, [])
        self.assertNotIn(SECRET_KEY, out)
        self.assertIn("clé ni lue ni affichée", out)

    def test_expiry_follows_expires_days(self):
        ak = FakeAuthentik()
        code, out = run([*ACC_ARGS, "--only", "Marilyne", "--expires-days", "30"], ak, self.mc())
        self.assertEqual(code, 0, out)
        from datetime import datetime, timezone
        exp = datetime.strptime(ak.tokens[0]["expires"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        self.assertAlmostEqual((exp - datetime.now(timezone.utc)).days, 29, delta=1)

    def test_expires_days_must_be_positive(self):
        code, out = run([*ACC_ARGS, "--all", "--expires-days", "0"], FakeAuthentik(), self.mc())
        self.assertEqual(code, 2)
        self.assertIn("--expires-days", out)

    def test_existing_account_gets_no_app_password(self):
        ak = FakeAuthentik()
        ak.users.append({"pk": 1, "username": "agent-marilyne", "type": "service_account",
                         "path": "goauthentik.io/service-accounts/agents", "groups": [GROUP_PK]})
        code, out = run([*ACC_ARGS, "--only", "Marilyne"], ak, self.mc())
        self.assertEqual(code, 0, out)
        self.assertEqual(ak.writes, [])
        self.assertEqual(ak.tokens, [])
        self.assertIn("App Password non créé", out)

    def test_failure_after_creation_is_reported_and_next_run_flags_the_drift(self):
        ak = FakeAuthentik()
        ak.fail_add_user = True
        code, out = run([*ACC_ARGS, "--only", "Marilyne"], ak, self.mc())
        self.assertEqual(code, 1)
        self.assertIn("[échec]", out)
        self.assertIn("compte créé", out)
        ak.fail_add_user = False
        code, out = run([*ACC_ARGS, "--only", "Marilyne"], ak, self.mc())
        self.assertEqual(code, 1)
        self.assertIn("hors du groupe", out)

    def test_dry_run_writes_nothing(self):
        ak = FakeAuthentik()
        code, out = run([*ACC_ARGS, "--all", "--dry-run"], ak, self.mc())
        self.assertEqual(code, 0, out)
        self.assertEqual(ak.writes, [])
        self.assertIn("agent-stuart", out)

    def test_idempotent(self):
        ak = FakeAuthentik()
        run([*ACC_ARGS, "--all"], ak, self.mc())
        writes = len(ak.writes)
        code, out = run([*ACC_ARGS, "--all"], ak, self.mc())
        self.assertEqual(code, 0, out)
        self.assertEqual(len(ak.writes), writes)

    def test_drift_is_reported_not_fixed(self):
        ak = FakeAuthentik()
        ak.users.append({"pk": 1, "username": "agent-marilyne", "type": "service_account",
                         "path": "goauthentik.io/service-accounts", "groups": []})
        code, out = run([*ACC_ARGS, "--only", "Marilyne"], ak, self.mc())
        self.assertEqual(code, 1)
        self.assertIn("à corriger à la main", out)
        self.assertEqual(ak.writes, [])

    def test_missing_group_stops_without_creating_it(self):
        ak = FakeAuthentik()
        ak.groups = []
        code, out = run([*ACC_ARGS, "--all"], ak, self.mc())
        self.assertEqual(code, 2)
        self.assertIn("gaston-agents", out)
        self.assertEqual(ak.writes, [])

    def test_superuser_group_refused(self):
        ak = FakeAuthentik()
        ak.groups[0]["is_superuser"] = True
        code, _ = run([*ACC_ARGS, "--all"], ak, self.mc())
        self.assertEqual(code, 2)
        self.assertEqual(ak.writes, [])

    def test_exclude(self):
        ak = FakeAuthentik()
        code, out = run([*ACC_ARGS, "--all", "--exclude", "Stuart", "--exclude", "Marilyne"], ak, self.mc())
        self.assertEqual(code, 0, out)
        self.assertEqual(sorted(u["username"] for u in ak.users), ["agent-andre", "agent-kestra"])

    def test_write_allowlist_blocks_anything_else(self):
        ak = pa.Authentik(FakeAuthentik(), allowed_writes=pa.ACCOUNTS_WRITES)
        for method, path in (("POST", "core/users/"), ("POST", "core/tokens/"), ("POST", "core/groups/"),
                             ("DELETE", "core/users/1/"), ("DELETE", "core/tokens/x/"), ("PATCH", "core/groups/g/"),
                             ("POST", "core/groups/g/add_user/extra/")):
            with self.assertRaises(RuntimeError):
                ak._call(method, path, None, {})

    def test_token_variable_has_no_fallback(self):
        import os
        old = {k: os.environ.pop(k, None) for k in ("AUTHENTIK_PROVISION_TOKEN", "AUTHENTIK_API_TOKEN")}
        os.environ["AUTHENTIK_API_TOKEN"] = "other-token"
        try:
            code, out = run([*ACC_ARGS, "--all", "--dry-run"], None, self.mc())
            self.assertEqual(code, 2)
            self.assertIn("AUTHENTIK_PROVISION_TOKEN manquant", out)
        finally:
            for k in ("AUTHENTIK_PROVISION_TOKEN", "AUTHENTIK_API_TOKEN"):
                os.environ.pop(k, None)
                if old[k] is not None:
                    os.environ[k] = old[k]


class SetupTest(unittest.TestCase):
    def test_setup_creates_then_is_idempotent(self):
        ak = FakeAuthentik()
        ak.groups = []
        code, out = run(["setup", *BASE_ARGS], ak)
        self.assertEqual(code, 0, out)
        self.assertNotIn(CLIENT_SECRET, out)
        prov = ak.providers[0]
        self.assertEqual((prov["client_type"], prov["signing_key"], prov["include_claims_in_id_token"],
                          prov["property_mappings"]), ("confidential", "k-1", True, ["m-profile"]))
        self.assertEqual(ak.apps[0]["slug"], "vault")
        self.assertEqual(ak.bindings[0]["group"], ak.groups[0]["pk"])
        self.assertIn("cid-123", out)
        writes = len(ak.writes)
        code, out = run(["setup", *BASE_ARGS], ak)
        self.assertEqual(code, 0, out)
        self.assertEqual(len(ak.writes), writes)
        self.assertNotIn(CLIENT_SECRET, out)

    def test_setup_dry_run(self):
        ak = FakeAuthentik()
        code, out = run(["setup", *BASE_ARGS, "--dry-run"], ak)
        self.assertEqual(code, 0, out)
        self.assertEqual(ak.writes, [])

    def test_setup_flags_drifted_provider(self):
        ak = FakeAuthentik()
        add_provider(ak)
        ak.providers[0]["signing_key"] = None
        code, out = run(["setup", *BASE_ARGS], ak)
        self.assertIn("À CORRIGER", out)
        self.assertNotIn(CLIENT_SECRET, out)


class SafetyTest(unittest.TestCase):
    def test_dry_run_client_refuses_writes(self):
        ak = pa.Authentik(FakeAuthentik(), dry_run=True)
        with self.assertRaises(RuntimeError):
            ak.post("core/groups/", {"name": "x"})

    def test_error_message_has_no_body(self):
        def transport(method, path, params, body):
            return 400, {"password": ["valeur-sensible-123"]}
        with self.assertRaises(pa.ApiError) as ctx:
            pa.Authentik(transport).post("core/users/", {})
        self.assertNotIn("valeur-sensible-123", str(ctx.exception))

    def test_redact(self):
        self.assertEqual(pa.redact("a SECRET b", ["SECRET"]), "a **** b")


class RealPlumbingTest(unittest.TestCase):
    def test_multica_cli_uses_stdin_and_never_show_values(self):
        import json, os, stat, tempfile
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "log.json"
            cli = Path(d) / "multica"
            cli.write_text(
                "#!/usr/bin/env python3\nimport sys, json\n"
                f"open({str(log)!r}, 'a').write(json.dumps({{'argv': sys.argv[1:], 'stdin': sys.stdin.read() if '--custom-env-stdin' in sys.argv else ''}}) + '\\n')\n"
                "print(json.dumps({'A': '****'}) if sys.argv[1:4] == ['agent', 'env', 'get'] else '[]')\n")
            cli.chmod(cli.stat().st_mode | stat.S_IXUSR)
            mc = pa.Multica(str(cli))
            self.assertEqual(mc.get_env("x"), {"A": "****"})
            mc.set_env("x", {"A": "****", "B": SECRET_KEY})
            calls = [json.loads(line) for line in log.read_text().splitlines()]
            for c in calls:
                self.assertNotIn("--show-values", c["argv"])
                self.assertNotIn(SECRET_KEY, " ".join(c["argv"]))
            self.assertEqual(json.loads(calls[1]["stdin"]), {"A": "****", "B": SECRET_KEY})

    def test_http_transport_headers_and_no_redirect(self):
        import threading
        from http.server import BaseHTTPRequestHandler, HTTPServer

        seen = {}

        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                seen["auth"], seen["path"] = self.headers.get("Authorization"), self.path
                if self.path.startswith("/api/v3/redir"):
                    self.send_response(302)
                    self.send_header("Location", "/elsewhere")
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"ok": true}')

            def log_message(self, *a):
                pass

        srv = HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            t = pa.http_transport(f"http://127.0.0.1:{srv.server_port}", "TOK")
            status, data = t("GET", "core/users/", {"username": "a"}, None)
            self.assertEqual((status, data), (200, {"ok": True}))
            self.assertEqual(seen["auth"], "Bearer TOK")
            self.assertIn("username=a", seen["path"])
            self.assertEqual(t("GET", "redir/", None, None)[0], 302)
        finally:
            srv.shutdown()


VAULT_TOKEN = "S.VAULT-TOKEN-SECRET"
ACCESSOR = "auth_jwt_abc12345"


class FakeVault:
    """Transport Vault simulé : entités, alias et groupe en mémoire ; capacités réglables."""

    def __init__(self, caps=None, group_exists=True, accessor_readable=True):
        self.entities = {}  # nom -> {"id", "name", "aliases"}
        self.group = {"name": "gaston-agents", "id": "grp-1", "member_entity_ids": ["old-1", "old-2"]} \
            if group_exists else None
        self.caps = caps
        self.accessor_readable = accessor_readable
        self.writes = []
        self.seq = 0
        self.actor_in_manager = False

    def __call__(self, method, path, params, body):
        if method != "GET" and path != "sys/capabilities-self":
            self.writes.append((method, path, body))
        if path == "auth/token/lookup-self":
            return 200, {"data": {"entity_id": "me-1"}}
        if path == "identity/entity/id/me-1":
            return 200, {"data": {"id": "me-1", "name": "agent-stuart",
                                  "group_ids": ["g-mgr"] if self.actor_in_manager else []}}
        if path == "identity/group/name/gaston-agent-manager":
            return 200, {"data": {"id": "g-mgr", "name": "gaston-agent-manager", "member_entity_ids": []}}
        if path == "sys/capabilities-self":
            paths = body["paths"]
            if self.caps is not None:
                return 200, {p: self.caps.get(p, ["deny"]) for p in paths}
            return 200, {p: ["create", "read", "update"] for p in paths}
        if path == "sys/auth/agent-jwt":
            return (200, {"data": {"accessor": ACCESSOR}}) if self.accessor_readable else (403, None)
        m = re.fullmatch(r"identity/entity/name/(.+)", path)
        if m:
            e = self.entities.get(m.group(1))
            if not e:
                return 404, None
            e = dict(e)
            e["group_ids"] = [self.group["id"]] if self.group and e["id"] in self.group["member_entity_ids"] else []
            return 200, {"data": e}
        if path == "identity/entity" and method == "POST":
            self.seq += 1
            e = {"id": f"ent-{self.seq}", "name": body["name"], "aliases": []}
            self.entities[body["name"]] = e
            return 200, {"data": {"id": e["id"], "name": e["name"]}}
        if path == "identity/entity-alias" and method == "POST":
            e = next(e for e in self.entities.values() if e["id"] == body["canonical_id"])
            e["aliases"].append({"name": body["name"], "mount_accessor": body["mount_accessor"]})
            return 200, {"data": {"id": "al-1"}}
        if path == "identity/group/name/gaston-agents":
            if method == "POST":
                self.group["member_entity_ids"] = body["member_entity_ids"]
                return 204, None
            return (200, {"data": self.group}) if self.group else (404, None)
        return 500, {"errors": ["route inconnue"]}


VI_ARGS = ["vault-identities", "--vault-addr", "https://vault.example", "--client-id", "cid-123"]


def run_vault(argv, vault, mc=None):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = pa.main(argv, multica=mc or FakeMultica(AGENTS), vault=pa.Vault(vault))
    return code, out.getvalue() + err.getvalue()


class VaultIdentitiesTest(unittest.TestCase):
    def test_creates_entity_alias_and_membership_keeping_old_members(self):
        v = FakeVault()
        code, out = run_vault([*VI_ARGS, "--only", "Marilyne"], v)
        self.assertEqual(code, 0, out)
        e = v.entities["agent-marilyne"]
        self.assertEqual(e["aliases"], [{"name": "agent-marilyne", "mount_accessor": ACCESSOR}])
        self.assertEqual(sorted(v.group["member_entity_ids"]), sorted(["old-1", "old-2", e["id"]]))
        self.assertEqual([(m, p) for m, p, _ in v.writes],
                         [("POST", "identity/entity"), ("POST", "identity/entity-alias"),
                          ("POST", "identity/group/name/gaston-agents")])

    def test_link_to_group_is_checked_on_the_entity_and_reported(self):
        v = FakeVault()
        code, out = run_vault([*VI_ARGS, "--only", "Marilyne"], v)
        self.assertEqual(code, 0, out)
        self.assertIn("Lien au groupe gaston-agents (relu sur chaque entité)", out)
        self.assertIn("[ok] agent-marilyne -> groupe gaston-agents : lié", out)

    def test_already_linked_entity_is_still_verified(self):
        v = FakeVault()
        run_vault([*VI_ARGS, "--only", "Marilyne"], v)
        code, out = run_vault([*VI_ARGS, "--only", "Marilyne"], v)
        self.assertEqual(code, 0, out)
        self.assertIn("agent-marilyne -> groupe gaston-agents : lié", out)

    def test_group_policies_are_shown_and_attached_rights_are_flagged(self):
        v = FakeVault()
        v.group["policies"] = ["read_own_agent_secrets", "read_services_secrets"]
        v.actor_in_manager = True
        code, out = run_vault([*VI_ARGS, "--only", "Marilyne"], v)
        self.assertEqual(code, 0, out)
        self.assertIn("read_own_agent_secrets, read_services_secrets", out)
        self.assertIn("encore membre de « gaston-agent-manager »", out)
        self.assertIn("6. Détacher", out)

    def test_no_detach_warning_when_actor_is_not_member(self):
        code, out = run_vault([*VI_ARGS, "--only", "Marilyne"], FakeVault())
        self.assertEqual(code, 0, out)
        self.assertNotIn("encore membre", out)

    def test_missing_link_is_a_failure(self):
        class Unlinked(FakeVault):
            def __call__(self, method, path, params, body):
                if method == "POST" and path == "identity/group/name/gaston-agents":
                    self.writes.append((method, path, body))
                    return 204, None  # l'écriture est acceptée mais ne lie rien
                return super().__call__(method, path, params, body)
        code, out = run_vault([*VI_ARGS, "--only", "Marilyne"], Unlinked())
        self.assertEqual(code, 1)
        self.assertIn("vérification du groupe échouée", out)

    def test_second_run_is_idempotent(self):
        v = FakeVault()
        run_vault([*VI_ARGS, "--only", "Marilyne"], v)
        n = len(v.writes)
        code, out = run_vault([*VI_ARGS, "--only", "Marilyne"], v)
        self.assertEqual(code, 0, out)
        self.assertEqual(len(v.writes), n)
        self.assertIn("non modifié", out)

    def test_existing_entity_only_gets_the_missing_alias(self):
        v = FakeVault()
        v.entities["agent-kevin"] = {"id": "ent-k", "name": "agent-kevin",
                                     "aliases": [{"name": "role-id", "mount_accessor": "auth_approle_x"}]}
        v.group["member_entity_ids"].append("ent-k")
        mc = FakeMultica([{"id": "id-kevin", "name": "Kevin - Dev", "archived_at": None}])
        code, out = run_vault([*VI_ARGS, "--all"], v, mc)
        self.assertEqual(code, 0, out)
        self.assertEqual([(m, p) for m, p, _ in v.writes], [("POST", "identity/entity-alias")])
        self.assertEqual(len(v.entities["agent-kevin"]["aliases"]), 2)

    def test_dry_run_writes_nothing(self):
        v = FakeVault()
        code, out = run_vault([*VI_ARGS, "--all", "--dry-run"], v)
        self.assertEqual(code, 0, out)
        self.assertEqual(v.writes, [])
        self.assertIn("créerait l'entité", out)

    def test_missing_rights_stop_before_any_write_and_ask(self):
        v = FakeVault(caps={"identity/entity": ["read"]})
        code, out = run_vault([*VI_ARGS, "--only", "Marilyne"], v)
        self.assertEqual(code, 1)
        self.assertEqual(v.writes, [])
        self.assertIn("droit create/update manquant sur identity/entity", out)
        self.assertIn("gaston-agent-manager", out)
        self.assertIn("détache", out)
        self.assertIn("agent-stuart", out)  # acteur identifié

    def test_actor_already_in_rights_group_is_told_the_policy_is_missing_the_right(self):
        v = FakeVault(accessor_readable=False)
        v.actor_in_manager = True
        code, out = run_vault([*VI_ARGS, "--only", "Marilyne"], v)
        self.assertEqual(code, 1)
        self.assertEqual(v.writes, [])
        self.assertIn("DÉJÀ membre", out)
        self.assertIn('path "sys/auth/agent-jwt"', out)
        self.assertNotIn("Ajouter l'entité Vault de l'acteur au groupe", out)

    def test_actor_not_in_rights_group_is_asked_to_join(self):
        v = FakeVault(accessor_readable=False)
        code, out = run_vault([*VI_ARGS, "--only", "Marilyne"], v)
        self.assertIn("Ajouter l'entité Vault de l'acteur au groupe", out)
        self.assertNotIn("DÉJÀ membre", out)

    def test_unreadable_accessor_asks_for_flag(self):
        v = FakeVault(accessor_readable=False)
        code, out = run_vault([*VI_ARGS, "--only", "Marilyne"], v)
        self.assertEqual(code, 1)
        self.assertEqual(v.writes, [])
        self.assertIn("--auth-accessor", out)

    def test_explicit_accessor_replaces_the_read(self):
        v = FakeVault(accessor_readable=False)
        code, out = run_vault([*VI_ARGS, "--only", "Marilyne", "--auth-accessor", "auth_jwt_given"], v)
        self.assertEqual(code, 0, out)
        self.assertEqual(v.entities["agent-marilyne"]["aliases"][0]["mount_accessor"], "auth_jwt_given")

    def test_missing_group_is_not_created(self):
        v = FakeVault(group_exists=False)
        code, out = run_vault([*VI_ARGS, "--only", "Marilyne"], v)
        self.assertEqual(code, 2)
        self.assertEqual(v.writes, [])

    def test_write_allowlist_blocks_anything_else(self):
        vault = pa.Vault(FakeVault())
        with self.assertRaises(RuntimeError):
            vault._call("POST", "sys/policies/acl/root", {"policy": "x"})
        with self.assertRaises(RuntimeError):
            vault._call("DELETE", "identity/entity/name/agent-x")

    def test_final_reminder_for_human_app_password_and_env(self):
        v = FakeVault()
        code, out = run_vault([*VI_ARGS, "--only", "Marilyne"], v)
        self.assertIn("RAPPEL", out)
        self.assertIn("MANUELLEMENT", out)
        self.assertIn("AGENT_OIDC_APP_PASSWORD", out)
        for key in ("VAULT_ADDR=https://vault.example", "AGENT_OIDC_CLIENT_ID=cid-123",
                    "AGENT_OIDC_TOKEN_URL="):
            self.assertIn(key, out)
        self.assertIn("env get", out)
        self.assertIn("agents_secrets", out)
        self.assertNotIn("AGENT_VAULT_AUTH_MOUNT", out)
        self.assertIn("portés par la skill", out)

    def test_no_token_in_output(self):
        v = FakeVault()
        code, out = run_vault([*VI_ARGS, "--all"], v)
        self.assertNotIn(VAULT_TOKEN, out)


class RightsTest(unittest.TestCase):
    def run_rights(self, vault, mc, ak=None):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = pa.main(["rights", *BASE_ARGS, "--vault-addr", "https://vault.example", "--only", "Marilyne"],
                           transport=ak or FakeAuthentik(), multica=mc, vault=pa.Vault(vault))
        return code, out.getvalue() + err.getvalue()

    def test_agent_actor_cannot_write_env(self):
        class Denied(FakeMultica):
            def get_env(self, agent_id):
                raise pa.ApiError("multica agent env : code 3 HTTP 403")
        code, out = self.run_rights(FakeVault(), Denied(AGENTS))
        self.assertEqual(code, 1)
        self.assertIn("jamais possible pour un agent", out)
        self.assertIn("RAPPEL", out)
        self.assertIn("MANUELLEMENT", out)

    def test_all_rights_present(self):
        code, out = self.run_rights(FakeVault(), FakeMultica(AGENTS))
        self.assertEqual(code, 0, out)
        self.assertIn("Tous les droits contrôlés sont présents", out)

    def test_rights_never_writes(self):
        v, ak = FakeVault(), FakeAuthentik()
        self.run_rights(v, FakeMultica(AGENTS), ak)
        self.assertEqual(v.writes, [])
        self.assertEqual(ak.writes, [])


class ProvisionGuardTest(unittest.TestCase):
    def test_provision_by_actor_without_env_right_stops_before_any_write(self):
        class Denied(FakeMultica):
            def get_env(self, agent_id):
                raise pa.ApiError("multica agent env : code 3 HTTP 403")
        ak = FakeAuthentik()
        add_provider(ak)
        code, out = run([*PROV_ARGS, "--only", "Marilyne"], ak, Denied(AGENTS))
        self.assertEqual(code, 2)
        self.assertEqual(ak.writes, [])
        self.assertIn("accounts", out)
        self.assertIn("vault-identities", out)

    def test_provision_writes_the_auth_mount_variable(self):
        ak, mc = FakeAuthentik(), FakeMultica(AGENTS)
        add_provider(ak)
        code, out = run([*PROV_ARGS, "--only", "Marilyne"], ak, mc)
        self.assertEqual(code, 0, out)
        self.assertEqual(sorted(mc.envs["id-marilyne"]), sorted(pa.ENV_KEYS))
        written = mc.set_calls[0][1]
        self.assertNotIn("AGENT_VAULT_AUTH_MOUNT", written)
        self.assertEqual(len(pa.ENV_KEYS), 5)


class AccountsReminderTest(unittest.TestCase):
    def test_accounts_ends_with_reminder(self):
        mc = FakeMultica(AGENTS)
        mc.list_only = True
        code, out = run([*ACC_ARGS, "--only", "Marilyne"], FakeAuthentik(), mc)
        self.assertEqual(code, 0, out)
        self.assertIn("RAPPEL", out)
        self.assertIn("MANUELLEMENT", out)
        self.assertIn("App Password", out)


class VaultConnectTest(unittest.TestCase):
    def cfg(self):
        return pa.build_parser().parse_args(["vault-identities", "--vault-addr", "https://vault.example"])

    def test_approle_login_then_revoke_and_no_secret_in_output(self):
        calls = []

        def factory(base, token):
            def t(method, path, params, body):
                calls.append((token, method, path))
                if path == "auth/approle/login":
                    assert body == {"role_id": "R-ID", "secret_id": "S-ID"}
                    return 200, {"auth": {"client_token": VAULT_TOKEN}}
                return 204, None
            return t

        import os
        old = dict(os.environ)
        os.environ.pop("VAULT_TOKEN", None)
        os.environ.update({"VAULT_WRITE_APPROLE_ROLE_ID": "R-ID", "VAULT_WRITE_APPROLE_SECRET_ID": "S-ID"})
        try:
            vault, revoke = pa.vault_connect(self.cfg(), factory)
            self.assertTrue(revoke)
            pa.vault_revoke(vault)
        finally:
            os.environ.clear()
            os.environ.update(old)
        self.assertEqual(calls[-1], (VAULT_TOKEN, "POST", "auth/token/revoke-self"))

    def test_missing_credentials_is_fatal(self):
        import os
        old = dict(os.environ)
        for k in ("VAULT_TOKEN", "VAULT_WRITE_APPROLE_ROLE_ID", "VAULT_WRITE_APPROLE_SECRET_ID"):
            os.environ.pop(k, None)
        try:
            with self.assertRaises(pa.Fatal):
                pa.vault_connect(self.cfg())
        finally:
            os.environ.clear()
            os.environ.update(old)

    def test_vault_transport_uses_token_header_without_prefix(self):
        import threading
        from http.server import BaseHTTPRequestHandler, HTTPServer
        seen = {}

        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                seen["tok"], seen["path"] = self.headers.get("X-Vault-Token"), self.path
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"data": {}}')

            def log_message(self, *a):
                pass

        srv = HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            t = pa.vault_transport(f"http://127.0.0.1:{srv.server_port}", "TOK")
            self.assertEqual(t("GET", "identity/entity/name/agent-x", None, None)[0], 200)
            self.assertEqual((seen["tok"], seen["path"]), ("TOK", "/v1/identity/entity/name/agent-x"))
        finally:
            srv.shutdown()
            srv.server_close()


class OnboardTest(unittest.TestCase):
    ARGS = ["onboard", *BASE_ARGS, "--vault-addr", "https://vault.example", "--client-id", "cid-123"]

    def go(self, ak, v, extra=None):
        out, err = io.StringIO(), io.StringIO()
        mc = FakeMultica(AGENTS)
        mc.list_only = True
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = pa.main([*self.ARGS, *(extra or ["--only", "Marilyne"])], transport=ak, multica=mc, vault=pa.Vault(v))
        return code, out.getvalue() + err.getvalue()

    def test_full_flow_in_order_with_single_reminder(self):
        ak, v = FakeAuthentik(), FakeVault()
        code, out = self.go(ak, v)
        self.assertEqual(code, 0, out)
        self.assertEqual([(m, p) for m, p, _ in ak.writes],
                         [("POST", "core/users/service_account/"), ("POST", f"core/groups/{GROUP_PK}/add_user/"),
                          ("PATCH", "core/users/100/")])
        self.assertEqual([(m, p) for m, p, _ in v.writes],
                         [("POST", "identity/entity"), ("POST", "identity/entity-alias"),
                          ("POST", "identity/group/name/gaston-agents")])
        self.assertLess(out.index("Étape 1/3"), out.index("Étape 2/3"))
        self.assertLess(out.index("Étape 2/3"), out.index("Étape 3/3"))
        self.assertEqual(out.count("== RAPPEL"), 1)
        self.assertIn("MANUELLEMENT", out)
        self.assertIn("OBLIGATOIRES", out)
        self.assertIn("halt-and-ask", out)
        self.assertIn("service-account-agent-<nom>-password", out)
        self.assertNotIn(SECRET_KEY, out)

    def test_missing_vault_rights_stop_before_any_write_anywhere(self):
        ak, v = FakeAuthentik(), FakeVault(caps={"identity/entity": ["read"]})
        code, out = self.go(ak, v)
        self.assertEqual(code, 1)
        self.assertEqual(ak.writes, [])
        self.assertEqual(v.writes, [])
        self.assertIn("gaston-agent-manager", out)

    def test_authentik_step_needing_a_decision_halts_before_vault(self):
        ak, v = FakeAuthentik(), FakeVault()
        ak.users.append({"pk": 5, "username": "agent-marilyne", "type": "internal", "path": "x", "groups": []})
        code, out = self.go(ak, v)
        self.assertEqual(code, 1)
        self.assertEqual(v.writes, [])
        self.assertIn("ARRÊT", out)

    def test_dry_run_writes_nothing(self):
        ak, v = FakeAuthentik(), FakeVault()
        code, out = self.go(ak, v, ["--only", "Marilyne", "--dry-run"])
        self.assertEqual(code, 0, out)
        self.assertEqual((ak.writes, v.writes), ([], []))


class AccessorSourceTest(unittest.TestCase):
    def parse(self, env):
        import os
        old = dict(os.environ)
        for k in ("VAULT_JWT_ACCESSOR", "VAULT_JWT_ROLE"):
            os.environ.pop(k, None)
        os.environ.update(env)
        try:
            return pa.build_parser().parse_args(["vault-identities"]).auth_accessor
        finally:
            os.environ.clear()
            os.environ.update(old)

    def test_default_from_vault_jwt_accessor(self):
        self.assertEqual(self.parse({"VAULT_JWT_ACCESSOR": "auth_jwt_aaa"}), "auth_jwt_aaa")

    def test_legacy_variable_vault_jwt_role_is_accepted(self):
        self.assertEqual(self.parse({"VAULT_JWT_ROLE": "auth_jwt_bbb"}), "auth_jwt_bbb")

    def test_accessor_variable_wins_over_legacy(self):
        self.assertEqual(self.parse({"VAULT_JWT_ACCESSOR": "auth_jwt_aaa", "VAULT_JWT_ROLE": "auth_jwt_bbb"}), "auth_jwt_aaa")

    def test_no_variable_means_read_from_vault(self):
        self.assertEqual(self.parse({}), "")

    def test_malformed_accessor_is_refused_before_any_write(self):
        v = FakeVault()
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = pa.main([*VI_ARGS, "--all", "--auth-accessor", "un-nom-de-role"], multica=FakeMultica(AGENTS), vault=pa.Vault(v))
        self.assertEqual(code, 2)
        self.assertEqual(v.writes, [])
        self.assertIn("accessor du montage invalide", out.getvalue() + err.getvalue())


if __name__ == "__main__":
    unittest.main()
