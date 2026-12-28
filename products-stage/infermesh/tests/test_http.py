import unittest, threading, json, urllib.request, urllib.error
from http.server import ThreadingHTTPServer
from server import Handler


class TestHttp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def req(self, path, body=None, headers=None):
        if isinstance(body, dict):
            body = json.dumps(body).encode()
        req = urllib.request.Request(
            self.base + path, data=body, headers=headers or {"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, r.read(), r.headers
        except urllib.error.HTTPError as e:
            return e.code, e.read(), e.headers

    def test_ui_and_public_assets(self):
        for route in ["/", "/app.js", "/style.css", "/api/health", "/api/benchmark", "/api/cpu-probe"]:
            code, b, h = self.req(route)
            self.assertEqual(code, 200)
            self.assertGreater(len(b), 0)

    def test_real_api(self):
        code, b, _ = self.req("/api/simulate", {"seed": 31, "count": 12, "scenario": "mixed"})
        self.assertEqual(code, 200)
        x = json.loads(b)
        self.assertEqual(len(x["results"]), 4)
        self.assertEqual(x["results"][0]["metrics"]["requests"], 12)

    def test_duplicate_key_rejected(self):
        self.assertEqual(
            self.req("/api/simulate", b'{"seed":1,"seed":2,"count":10,"scenario":"mixed"}')[0], 400
        )

    def test_invalid_count(self):
        self.assertEqual(self.req("/api/simulate", {"seed": 1, "count": 1001, "scenario": "mixed"})[0], 400)

    def test_cross_origin(self):
        self.assertEqual(
            self.req(
                "/api/simulate",
                {"seed": 1, "count": 10, "scenario": "mixed"},
                {"Content-Type": "application/json", "Origin": "https://bad.invalid"},
            )[0],
            403,
        )

    def test_unsupported_media(self):
        self.assertEqual(self.req("/api/simulate", b"{}", {"Content-Type": "text/plain"})[0], 415)

    def test_not_found(self):
        self.assertEqual(self.req("/../engine.py")[0], 404)

    def test_oversized(self):
        from http.client import HTTPConnection

        c = HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        try:
            c.putrequest("POST", "/api/simulate")
            c.putheader("Content-Type", "application/json")
            c.putheader("Content-Length", "524289")
            c.endheaders()
            self.assertEqual(c.getresponse().status, 413)
        finally:
            c.close()


if __name__ == "__main__":
    unittest.main()
