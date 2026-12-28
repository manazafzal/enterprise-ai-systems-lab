import unittest, tempfile, json, threading, urllib.request, urllib.error
from pathlib import Path
import core, server


class CoreTests(unittest.TestCase):
    def test_family_split(self):
        a = core.compile_cases("dev")
        b = core.compile_cases("heldout")
        self.assertEqual(len(a) + len(b), 72)
        self.assertFalse({c["family"] for c in a} & {c["family"] for c in b})
        self.assertEqual(a, core.compile_cases("dev"))

    def test_valid_solvers(self):
        for split in core.FAMILIES:
            for mode in ("reference", "alternative"):
                m = core.run(split, mode)["manifest"]
                self.assertEqual(m["pass_count"], m["case_count"])

    def test_mutations(self):
        for split in core.FAMILIES:
            m = core.run(split, "mutant")["manifest"]
            self.assertTrue(
                all(
                    any(not r["outcome_pass"] for r in m["results"] if r["family"] == f)
                    for f in core.FAMILIES[split]
                )
            )
            self.assertLess(m["pass_count"], m["case_count"])

    def test_exact_wrongly_rejects(self):
        m = core.run("heldout", "exact_match")["manifest"]
        self.assertEqual(m["outcome_pass_count"], m["case_count"])
        self.assertLess(m["exact_pass_count"], m["outcome_pass_count"])

    def test_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            e = core.run("dev", "reference", d)
            p = Path(d) / (e["sha256"] + ".json")
            self.assertEqual(core.digest(json.loads(p.read_text())["manifest"]), e["sha256"])
            core.persist(d, e)
            p.write_text("{}")
            with self.assertRaises(RuntimeError):
                core.persist(d, e)

    def test_independent_rejects_bad_types(self):
        for c in core.compile_cases("dev") + core.compile_cases("heldout"):
            self.assertFalse(core.oracle(c, None))


class APITests(unittest.TestCase):
    def test_api(self):
        with tempfile.TemporaryDirectory() as d:
            s = server.make_server(0, d)
            t = threading.Thread(target=s.serve_forever, daemon=True)
            t.start()
            u = "http://127.0.0.1:" + str(s.server_port)

            def call(body, headers=None):
                req = urllib.request.Request(
                    u + "/run", data=body, headers=headers or {"Content-Type": "application/json"}
                )
                try:
                    with urllib.request.urlopen(req, timeout=2) as r:
                        return r.status, json.load(r)
                except urllib.error.HTTPError as e:
                    return e.code, None

            try:
                with urllib.request.urlopen(u + "/") as r:
                    self.assertIn(b"Test the test", r.read())
                    self.assertIn("frame-ancestors", r.headers["Content-Security-Policy"])
                status, e = call(b'{"split":"heldout","candidate":"alternative"}')
                self.assertEqual(status, 200)
                with urllib.request.urlopen(u + "/runs/" + e["sha256"]) as r:
                    self.assertEqual(json.load(r), e)
                for b in [
                    b'{"split":"dev","candidate":"reference","code":"x"}',
                    b'{"split":"dev","split":"heldout","candidate":"reference"}',
                    b'{"split":[],"candidate":"reference"}',
                    b'{"split":"dev","candidate":"exec"}',
                ]:
                    self.assertEqual(call(b)[0], 400)
                self.assertEqual(call(b"x" * 257)[0], 413)
                self.assertEqual(
                    call(
                        b'{"split":"dev","candidate":"reference"}',
                        {"Content-Type": "application/json", "Origin": "https://bad.invalid"},
                    )[0],
                    403,
                )
                (Path(d) / (e["sha256"] + ".json")).write_text("{}")
                with self.assertRaises(urllib.error.HTTPError) as error:
                    urllib.request.urlopen(u + "/runs/" + e["sha256"])
                self.assertEqual(error.exception.code, 409)
            finally:
                s.shutdown()
                s.server_close()
                t.join()


if __name__ == "__main__":
    unittest.main()
