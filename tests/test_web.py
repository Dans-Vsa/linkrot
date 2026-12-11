import contextlib
import io
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

from linkrot import web
from linkrot.__main__ import main
from linkrot.checker import check


class Handler(BaseHTTPRequestHandler):
    hits: list[tuple[str, str]] = []

    def do_HEAD(self):
        self.reply("HEAD")

    def do_GET(self):
        self.reply("GET")

    def reply(self, method):
        self.hits.append((method, self.path))
        attempts = self.hits.count((method, self.path))
        status = {"/gone": 404, "/down": 500, "/busy": 429, "/old": 301, "/perm": 308}.get(self.path, 200)
        if self.path == "/no-head" and method == "HEAD":
            status = 405
        if self.path == "/flaky" and attempts == 1:
            status = 503
        self.send_response(status)
        if status in (301, 308):
            self.send_header("Location", "/ok")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *args):
        pass


class WebTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        Handler.hits.clear()
        patch = mock.patch.object(web, "BACKOFF", 0)
        patch.start()
        self.addCleanup(patch.stop)

    def result(self, path):
        return web.check_url(self.base + path, 5)

    def test_alive_redirect_and_unicode(self):
        for path in ("/ok", "/old", "/perm", "/café page"):
            self.assertIsNone(self.result(path), path)

    def test_head_failure_falls_back_to_get(self):
        self.assertIsNone(self.result("/no-head"))
        self.assertEqual(Handler.hits, [("HEAD", "/no-head"), ("GET", "/no-head")])

    def test_not_found_is_not_retried(self):
        self.assertEqual(self.result("/gone"), "HTTP 404")
        self.assertEqual(len(Handler.hits), 2)

    def test_server_errors_are_retried(self):
        self.assertIsNone(self.result("/flaky"))
        self.assertEqual(self.result("/down"), "HTTP 500")
        self.assertEqual(Handler.hits.count(("GET", "/down")), web.RETRIES + 1)

    def test_rate_limit_is_not_broken(self):
        self.assertIsNone(self.result("/busy"))

    def test_unreachable_and_invalid(self):
        closed = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        port = closed.server_port
        closed.server_close()
        self.assertTrue(web.check_url(f"http://127.0.0.1:{port}/", 5).startswith("unreachable"))
        self.assertEqual(web.check_url("http://[bad", 5), "invalid URL")

    def test_files_report_every_line_but_request_once(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder, "README.md")
            file.write_text(
                f"[a]({self.base}/gone#x)\n[b](missing.md)\n[c]({self.base}/gone)\n[m](mailto:a@b.c)",
                encoding="utf-8",
            )
            problems = check([file], Path(folder), external=True, timeout=5)
            self.assertEqual([(p.line, p.reason) for p in problems],
                             [(1, "HTTP 404"), (2, "file not found"), (3, "HTTP 404")])
            self.assertEqual(len(Handler.hits), 2)

            Handler.hits.clear()
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main([str(file)]), 1)
            self.assertEqual(Handler.hits, [], "no network without --external")

    def test_timeout_must_be_positive(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            main(["--timeout", "0"])


if __name__ == "__main__":
    unittest.main()
