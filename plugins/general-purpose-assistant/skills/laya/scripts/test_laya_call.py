"""Tests de laya_call : faux serveur local, aucun réseau externe."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import laya_call  # noqa: E402

ANSWERS = {"q1": {"type": "noul", "noul": 0.9}}


def make_server(status: int = 200, body: object = None):
    seen: dict[str, object] = {}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            length = int(self.headers.get("content-length", 0))
            seen["path"] = self.path
            seen["auth"] = self.headers.get("authorization")
            seen["body"] = json.loads(self.rfile.read(length))
            self.send_response(status)
            self.end_headers()
            payload = {"answers": ANSWERS} if body is None else body
            self.wfile.write(payload if isinstance(payload, bytes) else json.dumps(payload).encode())

        def log_message(self, *args: object) -> None:
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, seen


class LayaCallTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.contract = self.dir / "contract.json"
        self.contract.write_text(
            json.dumps({"questions": {"q1": {"type": "noul"}}, "min_confidence": 0.5, "max_len": 512}),
            encoding="utf-8",
        )
        self.doc = self.dir / "doc.txt"
        self.doc.write_text("x" * (laya_call.MAX_STATE_CHARS + 10), encoding="utf-8")
        env = mock.patch.dict(os.environ, {}, clear=False)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("LAYA_API_KEY", None)
        os.environ.pop("LAYA_API_KEY_FILE", None)

    def serve(self, **kwargs):
        server, seen = make_server(**kwargs)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return f"http://127.0.0.1:{server.server_address[1]}", seen

    def run_cli(self, url: str, *extra: str) -> int:
        out = self.dir / "out.json"
        with mock.patch("sys.stderr"):
            return laya_call.main(
                ["--contract", str(self.contract), "--doc", str(self.doc), "--url", url, "--out", str(out), *extra]
            )

    def test_success_sends_contract_and_truncates_document(self) -> None:
        url, seen = self.serve()
        self.assertEqual(self.run_cli(url), 0)
        self.assertEqual(seen["path"], "/v1/systemone")
        body = seen["body"]
        self.assertEqual(len(body["state"]["documentation"]), laya_call.MAX_STATE_CHARS)
        self.assertEqual(body["max_len"], 512)
        self.assertIsNone(seen["auth"])
        self.assertEqual(json.loads((self.dir / "out.json").read_text())["answers"], ANSWERS)

    def test_key_from_file_sent_as_bearer(self) -> None:
        key_file = self.dir / "key"
        key_file.write_text("secret-value\n", encoding="utf-8")
        os.environ["LAYA_API_KEY_FILE"] = str(key_file)
        url, seen = self.serve()
        self.assertEqual(self.run_cli(url), 0)
        self.assertEqual(seen["auth"], "Bearer secret-value")

    def test_unreachable_server(self) -> None:
        self.assertEqual(self.run_cli("http://127.0.0.1:1"), laya_call.EXIT_FAILURE)

    def test_http_error_and_invalid_answers(self) -> None:
        url, _ = self.serve(status=500, body={})
        self.assertEqual(self.run_cli(url), laya_call.EXIT_FAILURE)
        url, _ = self.serve(body={"answers": {}})
        self.assertEqual(self.run_cli(url), laya_call.EXIT_FAILURE)
        url, _ = self.serve(body=b"pas du json")
        self.assertEqual(self.run_cli(url), laya_call.EXIT_FAILURE)

    def test_invalid_contract(self) -> None:
        url, _ = self.serve()
        self.contract.write_text("{}", encoding="utf-8")
        self.assertEqual(self.run_cli(url), laya_call.EXIT_FAILURE)
        self.contract.unlink()
        self.assertEqual(self.run_cli(url), laya_call.EXIT_FAILURE)

    def test_model_sent(self) -> None:
        self.contract.write_text(
            json.dumps({"questions": {"q1": {"type": "noul"}}, "min_confidence": 0.5, "max_len": 512, "model": "multilingual"}),
            encoding="utf-8",
        )
        url, seen = self.serve()
        self.assertEqual(self.run_cli(url), 0)
        self.assertEqual(seen["body"]["model"], "multilingual")
        self.assertEqual(seen["body"]["questions"], {"q1": {"type": "noul"}})

    def test_contract_only_fields_not_sent(self) -> None:
        self.contract.write_text(
            json.dumps({"questions": {"q1": {"type": "noul", "instructions": "?", "preuve": "terme"}},
                        "min_confidence": 0.5, "max_len": 512}),
            encoding="utf-8",
        )
        url, seen = self.serve()
        self.assertEqual(self.run_cli(url), 0)
        self.assertEqual(seen["body"]["questions"], {"q1": {"type": "noul", "instructions": "?"}})

    def test_no_model_without_contract_key(self) -> None:
        url, seen = self.serve()
        self.assertEqual(self.run_cli(url), 0)
        self.assertNotIn("model", seen["body"])

    def test_truncated_document_fails_closed(self) -> None:
        for usage in ({"truncated": True}, {"state_tokens_dropped": 3}, {"truncated_questions": ["q1"]}):
            url, _ = self.serve(body={"answers": ANSWERS, "usage": usage})
            self.assertEqual(self.run_cli(url), laya_call.EXIT_FAILURE)


if __name__ == "__main__":
    unittest.main()
