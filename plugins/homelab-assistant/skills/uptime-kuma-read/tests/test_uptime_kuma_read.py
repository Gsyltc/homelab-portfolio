#!/usr/bin/env python3
"""Tests hors ligne de uptime_kuma_read.py (faux serveur Socket.IO)."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import uptime_kuma_read as uk  # noqa: E402

MONITORS = {"1": {"id": 1, "name": "Applications", "type": "group"},
            "2": {"id": 2, "name": "SearxNG", "type": "http", "url": "https://u:pw@s.example/x", "parent": 1,
                  "interval": 20, "basic_auth_pass": "top-secret", "headers": "top-secret",
                  "tags": [{"name": "FATAL", "value": "applications"}], "notificationIDList": {"3": True}}}


def server(ok=True):
    sent = []
    replies = iter(["40{}" + uk.SEPARATOR + "2", uk.SEPARATOR.join([
        "430" + json.dumps([{"ok": ok, "token": "jwt"}]),
        "42" + json.dumps(["monitorList", MONITORS]),
        "42" + json.dumps(["notificationList", [{"id": 3, "name": "nodered", "config": "top-secret"}]])])])

    def send(url, body=None):
        if body is not None:
            sent.append(body)
            return "ok"
        return '0{"sid":"abc"}' if "sid=" not in url else next(replies)

    return send, sent


class KumaTest(unittest.TestCase):
    def test_read_without_secrets(self):
        send, sent = server()
        out = uk.select(uk.fetch(send, "https://k.example", "u", "p"), ["searxng"])
        text = json.dumps(out)
        for secret in ("top-secret", "jwt", "u:pw"):
            self.assertNotIn(secret, text)
        monitor = out["monitors"][0]
        self.assertEqual((monitor["group"], monitor["notifications"]), ("Applications", ["nodered"]))
        for body in sent:
            uk.check_frame(body)
        events = [json.loads(b[3:])[0] for b in sent if b.startswith("42")]
        self.assertEqual(events, ["login"])

    def test_write_events_refused(self):
        self.assertEqual(uk.READ_EVENTS, frozenset({"login"}))
        for event in ("add", "editMonitor", "deleteMonitor", "pauseMonitor", "setSettings"):
            with self.assertRaises(uk.ReadError):
                uk.packet(event, {})

    def test_without_authentication(self):
        sent = []
        replies = iter(["40{}", uk.SEPARATOR.join([
            "42" + json.dumps(["autoLogin"]),
            "42" + json.dumps(["monitorList", MONITORS]),
            "42" + json.dumps(["notificationList", []])])])

        def send(url, body=None):
            if body is not None:
                sent.append(body)
                return "ok"
            return '0{"sid":"abc"}' if "sid=" not in url else next(replies)

        out = uk.select(uk.fetch(send, "https://k.example"), ["searxng"])
        self.assertEqual(out["monitors"][0]["interval"], 20)
        self.assertEqual(sent, ["40", "1"])

    def test_authentication_required(self):
        replies = iter(["40{}", "42" + json.dumps(["loginRequired"])])

        def send(url, body=None):
            if body is not None:
                return "ok"
            return '0{"sid":"abc"}' if "sid=" not in url else next(replies)

        with self.assertRaisesRegex(uk.ReadError, "UPTIME_KUMA_PASSWORD"):
            uk.fetch(send, "https://k.example")

    def test_environment(self):
        self.assertIsNone(uk.check_environment("https://k", "", ""))
        self.assertIsNone(uk.check_environment("https://k", "u", "p"))
        self.assertIn("UPTIME_KUMA_PASSWORD non", uk.check_environment("https://k", "u", ""))
        self.assertIn("UPTIME_KUMA_USERNAME non", uk.check_environment("https://k", "", "p"))
        self.assertIn("UPTIME_KUMA_URL", uk.check_environment("http://k", "", ""))

    def test_frames_refused_at_transport(self):
        for body in ('42["add",{}]', '420["deleteMonitor",1]', "41", uk.packet("login", {}) + uk.SEPARATOR + "3"):
            with self.assertRaises((uk.ReadError, ValueError)):
                uk.check_frame(body)
        with self.assertRaises(uk.ReadError):
            uk.http_transport()("https://k.invalid", '420["add",{}]')

    def test_url_secrets_masked(self):
        self.assertEqual(uk._strip_userinfo("https://u:p@h.example/a?token=x@y"), "https://h.example/a?***")
        self.assertEqual(uk._strip_userinfo("https://h.example?mail=a@b"), "https://h.example?***")

    def test_refused_login(self):
        send, _ = server(ok=False)
        with self.assertRaises(uk.ReadError):
            uk.fetch(send, "https://k.example", "u", "p")


if __name__ == "__main__":
    unittest.main()
