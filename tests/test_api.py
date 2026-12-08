"""HTTP 客户端测试：用本地 mock 服务验证 gzip、重试与鉴权错误分类。

运行::

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import gzip
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from wacai_export.api import ApiError, AuthError, WacaiClient

TOKEN = "test-token-value"


class _Handler(BaseHTTPRequestHandler):
    attempts: dict = {}
    last_request: dict = {}

    def log_message(self, *args):  # noqa: D102 - 静音测试输出
        return

    def _respond(self, status: int, payload: dict, use_gzip: bool = True) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        if use_gzip:
            body = gzip.compress(body)
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        if use_gzip:
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # noqa: N802
        self._handle("GET")

    def do_POST(self):  # noqa: N802
        self._handle("POST")

    def _handle(self, method: str) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        _Handler.last_request = {
            "method": method,
            "path": self.path,
            "headers": {k.lower(): v for k, v in self.headers.items()},
            "body": raw.decode("utf-8") if raw else "",
        }
        _Handler.attempts[self.path] = _Handler.attempts.get(self.path, 0) + 1
        attempt = _Handler.attempts[self.path]

        if self.path.startswith("/ok"):
            self._respond(200, {"code": 0, "data": {"value": 42}})
        elif self.path.startswith("/flaky"):
            if attempt < 3:
                self._respond(200, {"code": 1, "error": "服务异常, 请稍后重试"})
            else:
                self._respond(200, {"code": 0, "data": {"attempt": attempt}})
        elif self.path.startswith("/unauthorized"):
            self._respond(401, {"message": "token invalid"})
        elif self.path.startswith("/badrequest"):
            self._respond(400, {"message": "bad param"})
        elif self.path.startswith("/plain"):
            self._respond(200, {"code": 0, "data": {"plain": True}}, use_gzip=False)
        else:
            self._respond(404, {"message": "not found"})


class TestWacaiClient(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        cls.base_url = "http://127.0.0.1:{}".format(cls.server.server_address[1])
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        _Handler.attempts = {}
        _Handler.last_request = {}
        self.client = WacaiClient(token=TOKEN, base_url=self.base_url, retries=4, timeout=10)

    def test_requires_token(self):
        with self.assertRaises(AuthError):
            WacaiClient(token="   ", base_url=self.base_url)

    def test_gzip_response_is_decoded(self):
        data = self.client.get("/ok")
        self.assertEqual(data["data"]["value"], 42)
        self.assertIn("gzip", _Handler.last_request["headers"]["accept-encoding"])

    def test_token_header_is_sent(self):
        self.client.get("/ok")
        self.assertEqual(_Handler.last_request["headers"]["x-access-token"], TOKEN)

    def test_plain_response_is_supported(self):
        data = self.client.get("/plain")
        self.assertTrue(data["data"]["plain"])

    def test_retry_on_transient_error(self):
        with mock.patch("wacai_export.api.time.sleep", return_value=None):
            data = self.client.get("/flaky")
        self.assertEqual(data["data"]["attempt"], 3)

    def test_auth_error_not_retried(self):
        with mock.patch("wacai_export.api.time.sleep", return_value=None):
            with self.assertRaises(AuthError):
                self.client.get("/unauthorized")
        self.assertEqual(_Handler.attempts["/unauthorized"], 1)

    def test_non_retryable_status(self):
        with mock.patch("wacai_export.api.time.sleep", return_value=None):
            with self.assertRaises(ApiError) as ctx:
                self.client.get("/badrequest")
        self.assertIn("不可重试", str(ctx.exception))

    def test_token_is_redacted_in_errors(self):
        with mock.patch("wacai_export.api.time.sleep", return_value=None):
            with self.assertRaises(ApiError) as ctx:
                self.client.get("/badrequest")
        self.assertNotIn(TOKEN, str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
