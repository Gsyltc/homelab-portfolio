"""Tests de `proxmox_script_lookup.py` : `python3 -m unittest discover -s homelab/scripts/tests`."""

from __future__ import annotations

import io
import json
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import proxmox_script_lookup as pl  # noqa: E402


def script(source: str | None) -> str:
    head = "#!/usr/bin/env bash\n# Author: x\n"
    return head + (f"# Source: {source}\n" if source else "") + 'APP="x"\n'


class FakeNet:
    """Dépôt simulé : `ct` = {slug: contenu}. `down` : URL qui lève OSError ; `status` : code forcé par URL."""

    def __init__(self, ct: dict[str, str], listing: bool = True, down: tuple[str, ...] = (), status: dict | None = None):
        self.ct, self.listing, self.down, self.status, self.calls = ct, listing, down, status or {}, []

    def __call__(self, url: str):
        self.calls.append(url)
        if any(d in url for d in self.down):
            raise OSError("réseau")
        if url in self.status:
            return self.status[url], ""
        if url == pl.LIST_URL:
            if not self.listing:
                return 403, ""
            return 200, json.dumps([{"name": f"{s}.sh"} for s in self.ct] + [{"name": "README.md"}])
        slug = url.rsplit("/", 1)[-1][:-3]
        return (200, self.ct[slug]) if slug in self.ct else (404, "")


class TestVariants(unittest.TestCase):
    def test_separators_case_and_upstream(self):
        v = pl.variants("Sync-In", "Sync-In-Dev/sync_in_app", ["Syncin2"])
        self.assertEqual(v[:3], ["sync-in", "sync_in", "syncin"])
        self.assertIn("sync-in-app", v)
        self.assertIn("syncin2", v)
        self.assertEqual(len(v), len(set(v)))

    def test_invalid_and_short_names_dropped(self):
        self.assertEqual(pl.variants("ab", None, []), [])
        self.assertEqual(pl.variants("../etc/passwd", None, []), [])
        self.assertEqual(pl.variants("a b", None, []), [])


class TestLookup(unittest.TestCase):
    def test_found_by_exact_name(self):
        net = FakeNet({"docker": script("https://www.docker.com/"), "other": script("https://x.org/")})
        r = pl.lookup("docker", None, [], net)
        self.assertEqual(r["resultat"], "trouve")
        self.assertEqual(r["script"], {"script": "https://raw.githubusercontent.com/community-scripts/ProxmoxVE/main/ct/docker.sh",
                                       "source": "https://www.docker.com/"})

    def test_found_with_variant_and_case(self):
        net = FakeNet({"syncin": script("https://github.com/Sync-In/server")})
        r = pl.lookup("Sync-In", "Sync-In/server", [], net)
        self.assertEqual(r["resultat"], "trouve")
        self.assertTrue(r["script"]["script"].endswith("/ct/syncin.sh"))

    def test_found_by_substring_filter(self):
        net = FakeNet({"homebox-server": script("https://github.com/hay-kot/homebox")})
        r = pl.lookup("homebox", None, [], net)
        self.assertEqual(r["resultat"], "trouve")
        self.assertEqual(r["candidats"][0]["slug"], "homebox-server")

    def test_direct_probe_when_listing_is_truncated(self):
        net = FakeNet({"wiki": script("https://wiki.example/wiki")})
        listing = pl.LIST_URL
        base = net.__call__

        def truncated(url):
            if url == listing:
                return 200, json.dumps([{"name": "docker.sh"}])
            return base(url)

        r = pl.lookup("wiki", None, [], truncated)
        self.assertEqual(r["resultat"], "trouve")

    def test_absent(self):
        net = FakeNet({"docker": script("https://www.docker.com/")})
        r = pl.lookup("sync-in", None, [], net)
        self.assertEqual(r["resultat"], "absent")
        self.assertIsNone(r["script"])
        self.assertEqual(r["variantes_testees"], ["sync-in", "sync_in", "syncin"])
        self.assertTrue(all(c["statut"] == "absent" for c in r["candidats"]))

    def test_homonym_rejected(self):
        net = FakeNet({"paperless": script("https://github.com/someone-else/unrelated-project")})
        r = pl.lookup("paperless", None, [], net)
        self.assertEqual(r["resultat"], "absent")
        self.assertEqual(r["candidats"][0]["statut"], "homonyme")

    def test_missing_source_line_is_not_confirmed(self):
        r = pl.lookup("wiki", None, [], FakeNet({"wiki": script(None)}))
        self.assertEqual(r["resultat"], "absent")
        self.assertEqual(r["candidats"][0]["statut"], "homonyme")

    def test_upstream_confirms_source(self):
        net = FakeNet({"cloud": script("https://github.com/acme/widget")})
        self.assertEqual(pl.lookup("cloud", None, [], net)["resultat"], "absent")
        self.assertEqual(pl.lookup("cloud", "acme/widget", [], net)["resultat"], "trouve")

    def test_listing_unavailable_is_never_absent(self):
        for net in (FakeNet({}, listing=False), FakeNet({}, down=("api.github.com",))):
            r = pl.lookup("docker", None, [], net)
            self.assertEqual(r["resultat"], "indisponible")
            self.assertIn("motif", r)

    def test_script_unreachable_is_never_absent(self):
        net = FakeNet({"docker": script("https://www.docker.com/")}, down=("raw.githubusercontent.com",))
        self.assertEqual(pl.lookup("docker", None, [], net)["resultat"], "indisponible")

    def test_unexpected_status_is_unavailable(self):
        url = pl.RAW_URL.format(slug="docker")
        net = FakeNet({"docker": script("https://www.docker.com/")}, status={url: 500})
        self.assertEqual(pl.lookup("docker", None, [], net)["resultat"], "indisponible")

    def test_found_wins_over_unreachable_candidate(self):
        net = FakeNet({"docker": script("https://www.docker.com/"), "docker-compose": script("https://docker.com/")},
                      down=("docker-compose.sh",))
        self.assertEqual(pl.lookup("docker", None, [], net)["resultat"], "trouve")

    def test_candidates_are_bounded(self):
        net = FakeNet({f"app{i:02d}": script("https://x.org/") for i in range(40)})
        r = pl.lookup("app", None, [], net)
        self.assertLessEqual(len(r["candidats"]), pl.MAX_CANDIDATES)

    def test_hostile_source_line_is_truncated_and_not_followed(self):
        net = FakeNet({"wiki": script("https://wiki.example/" + "a" * 500)})
        r = pl.lookup("wiki", None, [], net)
        self.assertLessEqual(len(r["script"]["source"]), 200)
        self.assertFalse([u for u in net.calls if "example" in u])


class TestMain(unittest.TestCase):
    def run_main(self, argv, net):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = pl.main(argv, net)
        return code, out.getvalue(), err.getvalue()

    def test_found_exit_0_json(self):
        code, out, _ = self.run_main(["--stack", "docker"], FakeNet({"docker": script("https://www.docker.com/")}))
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["resultat"], "trouve")

    def test_absent_exit_0(self):
        code, out, _ = self.run_main(["--stack", "inconnu"], FakeNet({}))
        self.assertEqual((code, json.loads(out)["resultat"]), (0, "absent"))

    def test_unavailable_exit_3(self):
        code, out, _ = self.run_main(["--stack", "docker"], FakeNet({}, listing=False))
        self.assertEqual((code, json.loads(out)["resultat"]), (3, "indisponible"))

    def test_invalid_input_exit_2_without_network(self):
        net = FakeNet({})
        for argv in (["--stack", "a"], ["--stack", "docker", "--upstream", "a b/c"], ["--stack", "docker", "--upstream", "x/y/z"]):
            code, out, err = self.run_main(argv, net)
            self.assertEqual(code, 2, argv)
            self.assertEqual(out, "")
        self.assertEqual(net.calls, [])

    def test_upstream_url_form(self):
        net = FakeNet({"widget": script("https://github.com/acme/widget")})
        code, out, _ = self.run_main(["--stack", "widget", "--upstream", "https://github.com/acme/widget.git"], net)
        self.assertEqual((code, json.loads(out)["resultat"]), (0, "trouve"))


if __name__ == "__main__":
    unittest.main()
