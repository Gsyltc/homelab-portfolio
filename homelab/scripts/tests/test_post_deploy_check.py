#!/usr/bin/env python3
"""Tests de post_deploy_check.py."""
import contextlib
import copy
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import post_deploy_check as pdc  # noqa: E402

TFVARS = '''
name = "searxng"   # commentaire
domain = "applications"
service_url = [ "https://search.example.org" ]
main_group = "Canada"
forwardauth = [ "SearxNG" ]
skip_path_regex = [ "/api(/.*)?$" ]
kuma_http_name = [ "SearxNG" ]
kuma_interval = [ 20 ]
kuma_max_retries = [ 1 ]
kuma_retry_interval = [ 20 ]
kuma_timeout = [ 8 ]
kuma_resend_interval = [ 15 ]
kuma_level = "FATAL"
'''
COMPOSE = '''
services:
  searxng:
    deploy:
      labels:
        - "traefik.http.routers.searxng.rule=Host(`search.example.org`)"
        - "traefik.http.routers.searxng.middlewares=securedWithForwardAuth@file"
        - "traefik.http.routers.searxng.entrypoints=websecure"
'''
AUTHENTIK = {"apps": {"searxng": {
    "found": True, "group": "Applications", "meta_launch_url": "https://search.example.org",
    "bindings": [{"group": "Canada", "enabled": True, "negate": False}], "provider_type": "proxy",
    "provider": {"external_host": "https://search.example.org", "mode": "forward_single",
                 "skip_path_regex": "/api(/.*)?$"}, "in_embedded_outpost": True}}}
KUMA = {"monitors": [{"name": "SearxNG", "type": "http", "url": "https://search.example.org", "interval": 20,
                      "retryInterval": 20, "resendInterval": 15, "maxretries": 1, "timeout": 8, "active": True,
                      "group": "Applications", "tags": [{"name": "FATAL", "value": "applications"}],
                      "notifications": ["nodered"]}]}
ROUTES = {"apps": [{"name": "searxng@swarm", "rule": "Host(`search.example.org`)", "enabled": True,
                    "middlewares": ["securedWithForwardAuth@file"], "entryPoints": ["websecure"],
                    "service_name": "searxng"}]}
SERVICES = {"reachable": True, "http": [{"name": "searxng@swarm", "status": "enabled",
                                         "serverStatus": {"0": "UP"}}]}


class CheckTest(unittest.TestCase):
    def run_check(self, env="prod", compose=COMPOSE, tfvars=TFVARS, **data):
        values = {"authentik": AUTHENTIK, "kuma": KUMA, "traefik_routes": ROUTES,
                  "traefik_config": {"configErrors": []}, "traefik_services": SERVICES, **data}
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "c.tfvars").write_text(tfvars, encoding="utf-8")
            argv = ["--tfvars", f"{tmp}/c.tfvars", "--environment", env,
                    "--since", "2000-01-01T00:00:00+00:00", "--report", f"{tmp}/rapport.json"]
            if compose is None:
                argv.append("--no-compose")
            else:
                (Path(tmp) / "s.yml").write_text(compose, encoding="utf-8")
                argv += ["--compose", f"{tmp}/s.yml"]
            for key, value in values.items():
                if value is None:
                    continue
                (Path(tmp) / key).write_text(json.dumps(value), encoding="utf-8")
                argv += [f"--{key.replace('_', '-')}", f"{tmp}/{key}"]
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = pdc.main(argv)
        return code, out.getvalue()

    def test_conforme(self):
        code, out = self.run_check()
        self.assertEqual(code, 0, out)

    def test_parse_nested_objects(self):
        parsed = pdc.parse_tfvars('allowed_redirect_uris = [\n [ {\n matching_mode = "strict",\n'
                                  ' url = "https://a/cb",\n } ]\n]\nsecrets = false\n')
        self.assertEqual(parsed["allowed_redirect_uris"][0][0]["url"], "https://a/cb")
        self.assertFalse(parsed["secrets"])

    def test_kuma_gap(self):
        kuma = copy.deepcopy(KUMA)
        kuma["monitors"][0]["interval"] = 60
        code, out = self.run_check(kuma=kuma)
        self.assertEqual(code, 1)
        self.assertIn("Kuma SearxNG interval : attendu 20, constaté 60", out)

    def test_notification_list(self):
        tfvars = TFVARS + 'kuma_notification_names = ["nodered", "Ntfy"]\n'
        kuma = copy.deepcopy(KUMA)
        kuma["monitors"][0]["notifications"] = ["Ntfy", "nodered"]
        self.assertEqual(self.run_check(tfvars=tfvars, kuma=kuma)[0], 0)
        self.assertEqual(self.run_check(tfvars=tfvars)[0], 1)  # une notification manque
        self.assertEqual(self.run_check(kuma=kuma)[0], 1)  # une notification non déclarée

    def test_missing_middleware(self):
        routes = copy.deepcopy(ROUTES)
        routes["apps"][0]["middlewares"] = []
        self.assertEqual(self.run_check(traefik_routes=routes)[0], 1)

    def test_missing_route_and_app(self):
        code, out = self.run_check(traefik_routes={"apps": []}, authentik={"apps": {"searxng": {"found": False}}})
        self.assertEqual(code, 1)
        self.assertIn("aucune route", out)
        self.assertIn("application absente", out)

    def test_missing_read_is_never_conforme(self):
        for key in ("authentik", "kuma", "traefik_routes", "traefik_config", "traefik_services"):
            self.assertEqual(self.run_check(**{key: None})[0], 2, key)

    def test_lab_skips_authentik_and_kuma(self):
        code, out = self.run_check(env="lab", authentik=None, kuma=None)
        self.assertEqual(code, 0, out)
        self.assertIn("hors production", out)

    def test_proxmox_without_compose(self):
        self.assertEqual(self.run_check(compose=None)[0], 0)

    def test_unreadable_tfvars(self):
        self.assertEqual(self.run_check(tfvars='name = [ "x"')[0], 2)

    def test_oauth(self):
        tfvars = TFVARS.replace('forwardauth = [ "SearxNG" ]', 'oauth = [ "SearxNG" ]\npublisher = [ "P" ]\n'
                                'allowed_redirect_uris = [[{ matching_mode = "strict", url = "https://s/cb" }]]')
        app = copy.deepcopy(AUTHENTIK)
        app["apps"]["searxng"].update(provider_type="oauth2", meta_publisher="P", provider={
            "redirect_uris": [{"matching_mode": "strict", "url": "https://s/other"}], "property_mappings": []})
        routes = copy.deepcopy(ROUTES)
        routes["apps"][0]["middlewares"] = []
        code, out = self.run_check(tfvars=tfvars, authentik=app, compose=None, traefik_routes=routes)
        self.assertEqual(code, 1)
        self.assertIn("URI de redirection", out)

    def test_unverified_points_are_named(self):
        services = {"http": [{"name": "searxng", "status": "enabled"}]}
        code, out = self.run_check(compose=None, traefik_services=services)
        self.assertIn("service joignable : non vérifiable", out)
        self.assertIn("aucun compose", out)
        self.assertIn("environnement prod, 2 point(s) sans objet", out)

    def test_compose_choice_required(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            pdc.main(["--tfvars", "x", "--environment", "prod", "--since", "x", "--report", "x"])

    def test_missing_expected_value_is_unavailable(self):
        for line in ('service_url = [ "https://search.example.org" ]',
                     "kuma_timeout = [ 8 ]"):
            tfvars = TFVARS.replace(line, "kuma_timeout = []" if "timeout" in line else "")
            self.assertEqual(self.run_check(tfvars=tfvars)[0], 2, line)

    def test_main_group_terraform_default(self):
        tfvars = TFVARS.replace('main_group = "Canada"', "")
        self.assertEqual(self.run_check(tfvars=tfvars)[0], 0)
        app = copy.deepcopy(AUTHENTIK)
        app["apps"]["searxng"]["bindings"][0]["group"] = "Autre"
        self.assertEqual(self.run_check(tfvars=tfvars, authentik=app)[0], 1)
        empty = TFVARS.replace('main_group = "Canada"', 'main_group = ""')
        self.assertEqual(self.run_check(tfvars=empty)[0], 2)

    def test_stale_read_and_report_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "c.tfvars").write_text('name = "x"\nservice_url = ["https://a.example"]\n', encoding="utf-8")
            (d / "r.json").write_text('{"apps": []}', encoding="utf-8")
            argv = ["--tfvars", f"{d}/c.tfvars", "--environment", "lab", "--no-compose", "--report",
                    f"{d}/rapport.json", "--traefik-routes", f"{d}/r.json", "--since"]
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(pdc.main(argv + ["2999-01-01T00:00:00+00:00"]), 2)
            self.assertIn("périmée", out.getvalue())
            report = {"verdict": "conforme", "code": 0, "environment": "lab",
                      "inputs": {str(d / "c.tfvars"): pdc.sha256(d / "c.tfvars")}}
            (d / "ok.json").write_text(json.dumps(report), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(pdc.verify(f"{d}/ok.json", "lab"), 0)
                self.assertEqual(pdc.verify(f"{d}/ok.json", "prod"), 1)
                self.assertEqual(pdc.verify(f"{d}/rapport.json", "lab"), 1)
                (d / "c.tfvars").write_text("name = \"y\"\n", encoding="utf-8")
                self.assertEqual(pdc.verify(f"{d}/ok.json", "lab"), 1)

    def test_reduce_drops_unused_fields(self):
        routes = pdc.reduce_traefik("routes", {"apps": [{"name": "a", "rule": "r", "target": "t"}],
                                                "middlewares": [{"basicAuth": "hash"}]})
        services = pdc.reduce_traefik("services", {"http": [{"name": "a", "serverStatus": {"http://u:p@h": "UP"},
                                                             "loadBalancer": {}}]})
        self.assertNotIn("hash", json.dumps(routes))
        self.assertNotIn("u:p", json.dumps(services))


if __name__ == "__main__":
    unittest.main()
