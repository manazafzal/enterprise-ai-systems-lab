import unittest, tempfile, json, copy, threading, urllib.request, urllib.error
from pathlib import Path
import core, server


class AuditManifest(unittest.TestCase):
    def rehash(self, e):
        e["sha256"] = core.digest(e["manifest"])
        return e

    def test_exact_audit_reproducer(self):
        e = core.run("heldout", "reference")
        e["manifest"]["pass_count"] = 9999
        self.rehash(e)
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                core.persist(d, e)
            self.assertEqual(list(Path(d).iterdir()), [])

    def test_both_self_rehashed_row_and_summary(self):
        e = core.run("heldout", "mutant")
        m = e["manifest"]
        m["results"][0]["outcome_pass"] = True
        m["results"][0]["answer"] = ["fake"]
        self.rehash(e)
        with self.assertRaises(ValueError):
            core.verify(e)

    def test_strict_provenance_and_schema(self):
        for path, value in [
            ("fixture_sha256", "0" * 64),
            ("core_sha256", "0" * 64),
            ("api_spend_usd", 1),
            ("elapsed_ns", True),
            ("unexpected", "x"),
        ]:
            e = core.run("heldout", "reference")
            e["manifest"][path] = value
            self.rehash(e)
            with self.assertRaises(ValueError):
                core.verify(e)
        e = core.run("heldout", "reference")
        e["manifest"]["results"].reverse()
        self.rehash(e)
        with self.assertRaises(ValueError):
            core.verify(e)

    def test_valid_all_modes(self):
        for split in core.FAMILIES:
            for mode in core.SOLVERS:
                self.assertTrue(core.verify(core.run(split, mode)))

    def test_timing_shape_not_authentic(self):
        e = core.run("heldout", "reference")
        m = e["manifest"]
        m["elapsed_ns"] *= 2
        self.rehash(e)
        self.assertTrue(core.verify(e))  # Timing deliberately not claimed authenticated.
        m["elapsed_ns"] = 1
        self.rehash(e)
        with self.assertRaises(ValueError):
            core.verify(e)

    def test_duplicate_manifest_json(self):
        with self.assertRaises(ValueError):
            core.strict_load(b'{"manifest":{},"manifest":{}}')

    def test_rehashed_disk_artifact_api_rejects(self):
        with tempfile.TemporaryDirectory() as d:
            e = core.run("heldout", "reference")
            e["manifest"]["pass_count"] = 9999
            self.rehash(e)
            p = Path(d) / (e["sha256"] + ".json")
            p.write_bytes(core.canonical(e))
            s = server.make_server(0, d)
            t = threading.Thread(target=s.serve_forever, daemon=True)
            t.start()
            try:
                with self.assertRaises(urllib.error.HTTPError) as r:
                    urllib.request.urlopen(f'http://127.0.0.1:{s.server_port}/runs/{e["sha256"]}')
                self.assertEqual(r.exception.code, 409)
            finally:
                s.shutdown()
                s.server_close()
                t.join()
