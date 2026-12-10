"""Tests de laya_ensure et laya_call : faux serveur local, aucun réseau externe, aucun vrai laya-serve."""

from __future__ import annotations

import json
import os
import shlex
import socket
import sys
import tempfile
import textwrap
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import laya_ensure  # noqa: E402

# Faux serveur : journalise chaque démarrage, attend DELAY s, puis répond 200 sur /health.
FAKE_SERVER = textwrap.dedent(
    """
    import sys, time
    from http.server import BaseHTTPRequestHandler, HTTPServer
    port, delay, marker = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
    with open(marker, "a") as handle:
        handle.write("start\\n")
    time.sleep(delay)
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200 if self.path == "/health" else 404)
            self.end_headers()
            self.wfile.write(b"{}")
        def log_message(self, *args):
            pass
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()
    """
)


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class LayaEnsureTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.marker = self.dir / "starts.log"
        self.script = self.dir / "fake_server.py"
        self.script.write_text(FAKE_SERVER, encoding="utf-8")
        self.port = free_port()
        self.url = f"http://127.0.0.1:{self.port}"
        env = mock.patch.dict(os.environ, {"LAYA_STATE_DIR": str(self.dir / "state")})
        env.start()
        self.addCleanup(env.stop)
        self.addCleanup(self._stop_server)

    def _start_cmd(self, delay: float) -> None:
        cmd = [sys.executable, str(self.script), str(self.port), str(delay), str(self.marker)]
        patcher = mock.patch.dict(os.environ, {"LAYA_START_CMD": shlex.join(cmd)})
        patcher.start()
        self.addCleanup(patcher.stop)

    def _stop_server(self) -> None:
        try:
            result = laya_ensure.stop()
            if "pid" in result:
                os.waitpid(result["pid"], 0)
        except (OSError, ChildProcessError):
            pass

    def starts(self) -> int:
        return len(self.marker.read_text().splitlines()) if self.marker.exists() else 0

    def test_already_running_never_starts(self) -> None:
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                self.send_response(200)
                self.end_headers()

            def log_message(self, *args: object) -> None:
                pass

        server = HTTPServer(("127.0.0.1", self.port), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self._start_cmd(0)
        state = laya_ensure.ensure(self.url, timeout=5, poll=0.05)
        self.assertEqual(state["etat"], "deja_demarre")
        self.assertEqual(self.starts(), 0)

    def test_slow_start_waits_for_health(self) -> None:
        self._start_cmd(1.0)
        state = laya_ensure.ensure(self.url, timeout=15, poll=0.1)
        self.assertEqual(state["etat"], "demarre")
        self.assertTrue(laya_ensure.probe(self.url))
        self.assertEqual(self.starts(), 1)

    def test_second_call_does_not_start_again(self) -> None:
        self._start_cmd(0.5)
        laya_ensure.ensure(self.url, timeout=15, poll=0.1)
        state = laya_ensure.ensure(self.url, timeout=15, poll=0.1)
        self.assertEqual(state["etat"], "deja_demarre")
        self.assertEqual(self.starts(), 1)

    def test_start_without_wait_then_ensure_reuses_process(self) -> None:
        self._start_cmd(1.0)
        first = laya_ensure.ensure(self.url, timeout=15, wait=False, poll=0.1)
        self.assertEqual(first["etat"], "demarre")
        second = laya_ensure.ensure(self.url, timeout=15, poll=0.1)
        self.assertEqual(second["etat"], "demarrage_en_cours")
        self.assertEqual(second["pid"], first["pid"])
        self.assertEqual(self.starts(), 1)

    def test_concurrent_calls_start_once(self) -> None:
        self._start_cmd(1.0)
        results: list[object] = []

        def worker() -> None:
            try:
                results.append(laya_ensure.ensure(self.url, timeout=20, poll=0.1))
            except laya_ensure.EnsureError as exc:
                results.append(exc)

        threads = [threading.Thread(target=worker) for _ in range(4)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertTrue(all(isinstance(item, dict) for item in results), results)
        self.assertEqual(self.starts(), 1)

    def test_never_available_fails_after_timeout(self) -> None:
        self._start_cmd(60)  # ne répond jamais pendant le test
        with self.assertRaises(laya_ensure.EnsureError) as caught:
            laya_ensure.ensure(self.url, timeout=1.5, poll=0.1)
        self.assertIn("indisponible", str(caught.exception))
        self.assertEqual(self.starts(), 1)

    def test_exit_before_ready_fails_without_restart_loop(self) -> None:
        patcher = mock.patch.dict(os.environ, {"LAYA_START_CMD": shlex.join([sys.executable, "-c", "pass"])})
        patcher.start()
        self.addCleanup(patcher.stop)
        with self.assertRaises(laya_ensure.EnsureError):
            laya_ensure.ensure(self.url, timeout=10, poll=0.1)

    def test_missing_binary_fails(self) -> None:
        patcher = mock.patch.dict(os.environ, {"LAYA_START_CMD": str(self.dir / "absent")})
        patcher.start()
        self.addCleanup(patcher.stop)
        with self.assertRaises(laya_ensure.EnsureError):
            laya_ensure.ensure(self.url, timeout=2, poll=0.1)

    def test_non_loopback_host_never_started(self) -> None:
        self._start_cmd(0)
        with self.assertRaises(laya_ensure.EnsureError):
            laya_ensure.ensure("http://laya-serve.invalid:8000", timeout=1, poll=0.1)
        self.assertEqual(self.starts(), 0)

    def test_cli_unavailable_exit_code(self) -> None:
        self._start_cmd(60)
        with mock.patch("sys.stdout") as stdout:
            code = laya_ensure.main(["ensure", "--url", self.url, "--timeout", "1", "--poll", "0.1"])
        self.assertEqual(code, laya_ensure.EXIT_UNAVAILABLE)
        payload = json.loads("".join(call.args[0] for call in stdout.write.call_args_list))
        self.assertEqual(payload["etat"], "indisponible")

    def test_cli_ensure_then_stop(self) -> None:
        self._start_cmd(0.2)
        with mock.patch("sys.stdout"):
            self.assertEqual(laya_ensure.main(["ensure", "--url", self.url, "--timeout", "15", "--poll", "0.1"]), 0)
        self.assertTrue(laya_ensure.probe(self.url))
        self.assertEqual(laya_ensure.stop()["etat"], "arrete")


if __name__ == "__main__":
    unittest.main()
