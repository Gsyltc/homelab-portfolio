#!/usr/bin/env python3
"""Tests hors ligne de authentik_read.py."""
import json
import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))
import authentik_read as ar  # noqa: E402

SECRET = "s3cr3t-client"


def fake_get(path, **params):
    return {
        "core/applications/grafana/": {"pk": "u1", "name": "Grafana", "slug": "grafana", "group": "Monitoring",
                                       "meta_launch_url": "https://g.example", "provider": 7,
                                       "provider_obj": {"meta_model_name": "authentik_providers_oauth2.oauth2provider"}},
        "policies/bindings/": {"results": [{"group_obj": {"name": "Canada"}, "enabled": True, "negate": False}]},
        "providers/oauth2/7/": {"client_secret": SECRET, "client_id": "id",
                                "redirect_uris": [{"matching_mode": "strict", "url": "https://g.example/cb"}],
                                "property_mappings": ["m1"]},
        "propertymappings/provider/scope/": {"results": [{"pk": "m1", "name": "email", "expression": "x"}]},
    }.get(path)


def identity_get(path, **params):
    # Renvoie aussi des objets étrangers : un filtre ignoré par l'API ne doit rien laisser passer.
    return {"results": {
        "core/users/": [
            {"username": "autre", "attributes": {"intrus": 1}},
            {"username": "agent-x", "type": "service_account", "is_active": True,
             "attributes": {"cle": SECRET}, "groups_obj": [{"name": "kestra-users", "attributes": {"k": SECRET}}]}],
        "core/tokens/": [
            {"identifier": "x-app", "intent": "app_password", "key": SECRET, "user_obj": {"username": "agent-x"}},
            {"identifier": "x-api", "intent": "api", "user_obj": {"username": "agent-x"}},
            {"identifier": "autre-app", "intent": "app_password", "user_obj": {"username": "autre"}}],
        "core/groups/": [
            {"name": "autre", "attributes": {"intrus": 1}},
            {"name": "kestra-users", "attributes": {"kestra_username": SECRET, "kestra_password": SECRET},
             "users_obj": [{"attributes": {"cle": SECRET}}]}],
    }[path]}


class ReadTest(unittest.TestCase):
    def test_user_names_only(self):
        out = ar.read_user(identity_get, "agent-x")
        self.assertNotIn(SECRET, json.dumps(out))
        self.assertEqual(out, {"found": True, "type": "service_account", "is_active": True,
                               "groups": ["kestra-users"], "attribute_names": ["cle"],
                               "app_passwords": ["x-app"]})
        self.assertEqual(ar.read_user(identity_get, "absent"), {"found": False})

    def test_group_attribute_names_only(self):
        out = ar.read_group(identity_get, "kestra-users")
        self.assertNotIn(SECRET, json.dumps(out))
        self.assertEqual(out["attribute_names"], ["kestra_password", "kestra_username"])
        self.assertEqual(ar.read_group(identity_get, "absent"), {"found": False})

    def test_proxy_basic_auth_fields(self):
        def get(path, **params):
            return {"core/applications/kestra/": {"pk": "u2", "provider": 3, "provider_obj": {
                        "meta_model_name": "authentik_providers_proxy.proxyprovider"}},
                    "providers/proxy/3/": {"intercept_header_auth": True, "basic_auth_enabled": True,
                                           "basic_auth_user_attribute": "kestra_username", "client_secret": SECRET},
                    }.get(path, {"results": []})

        out = ar.read_app(get, "kestra")
        self.assertNotIn(SECRET, json.dumps(out))
        self.assertTrue(out["provider"]["intercept_header_auth"])
        self.assertTrue(out["provider"]["basic_auth_enabled"])
        self.assertEqual(out["provider"]["basic_auth_user_attribute"], "kestra_username")

    def test_only_listed_fields_no_secret(self):
        out = ar.read_app(fake_get, "grafana")
        self.assertNotIn(SECRET, json.dumps(out))
        self.assertEqual(out["provider"]["property_mappings"], ["email"])
        self.assertEqual(out["bindings"], [{"group": "Canada", "enabled": True, "negate": False}])

    def test_unknown_app(self):
        self.assertEqual(ar.read_app(fake_get, "absent"), {"found": False})

    def test_partial_page_rejected(self):
        with self.assertRaises(ar.ReadError):
            ar._results(lambda p, **k: {"pagination": {"next": 2}, "results": []}, "x/")

    def test_get_only(self):
        source = (SCRIPTS / "authentik_read.py").read_text(encoding="utf-8")
        self.assertIn('method="GET"', source)
        for verb in ("POST", "PUT", "PATCH", "DELETE", "data="):
            self.assertNotIn(verb, source)

    def test_bad_slug_rejected(self):
        self.assertEqual(ar.main(["../core/users"]), 2)
        self.assertEqual(ar.main(["--user", "a&b=c"]), 2)


if __name__ == "__main__":
    unittest.main()
