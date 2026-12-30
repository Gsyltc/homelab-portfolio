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


class ReadTest(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
