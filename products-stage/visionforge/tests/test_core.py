import unittest, tempfile, threading, json, urllib.request, urllib.error
from pathlib import Path
import numpy as np
import core, server


class TestVision(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e = core.run(24)
        cls.m = cls.e["manifest"]

    def test_reproducibility_and_split(self):
        data = {s: [core.image_data(s, i)[1] for i in range(n)] for s, n in core.SPLITS.items()}
        for s, n in core.SPLITS.items():
            self.assertEqual(data[s][0], core.image_data(s, 0)[1])
        all_ids = [x["pixel_sha256"] for d in data.values() for x in d if x["quality"] == "usable"]
        self.assertEqual(len(all_ids), len(set(all_ids)))
        train = [x for s in ("seed", "pool", "calibration") for x in data[s]]
        held = data["heldout"]
        self.assertFalse({r["condition"] for r in train} & {r["condition"] for r in held})
        self.assertIn("scuff", {r["defect"] for r in held})
        self.assertNotIn("scuff", {r["defect"] for r in train})

    def test_label_budget_and_metrics(self):
        for p, m in self.m["metrics"].items():
            self.assertEqual(m["initial_labels"], 20)
            self.assertEqual(m["active_labels"], 24)
            self.assertEqual(m["calibration_labels"], 80)
            c = m["auto_confusion"]
            self.assertEqual(sum(c.values()) + m["review_count"], 120)
            self.assertEqual(c["fn"], m["defect_escapes"])
            self.assertEqual(m["negative_review_count"], 16)
        for p, s in self.m["selected_pool_ids"].items():
            self.assertEqual(len(set(s)), 24)

    def test_negative_and_budget(self):
        for i in range(16):
            self.assertFalse(core.quality_ok(core.image_data("negative", i)[0]))
        for b in (True, 17, 0, [], 10000):
            with self.assertRaises(ValueError):
                core.run(b)

    def test_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            p = core.persist(d, self.e)
            self.assertEqual(core.sha(json.loads(p.read_bytes())["manifest"]), self.e["sha256"])
            core.persist(d, self.e)
            p.write_text("{}")
            with self.assertRaises(RuntimeError):
                core.persist(d, self.e)

    def test_api(self):
        with tempfile.TemporaryDirectory() as d:
            s = server.make_server(0, d)
            t = threading.Thread(target=s.serve_forever, daemon=True)
            t.start()
            url = "http://127.0.0.1:" + str(s.server_port)

            def req(body, headers=None):
                try:
                    with urllib.request.urlopen(
                        urllib.request.Request(
                            url + "/run", data=body, headers=headers or {"Content-Type": "application/json"}
                        ),
                        timeout=15,
                    ) as r:
                        return r.status, json.load(r)
                except urllib.error.HTTPError as e:
                    return e.code, None

            try:
                status, e = req(b'{"budget":12}')
                self.assertEqual(status, 200)
                with urllib.request.urlopen(url + "/runs/" + e["sha256"]) as r:
                    self.assertEqual(json.load(r), e)
                with urllib.request.urlopen(url + "/image/heldout/0.png") as r:
                    self.assertEqual(r.read()[:8], b"\x89PNG\r\n\x1a\n")
                for b in (
                    b'{"budget":true}',
                    b'{"budget":24,"code":"x"}',
                    b'{"budget":24,"budget":12}',
                    b'{"budget":99999}',
                ):
                    self.assertEqual(req(b)[0], 400)
                self.assertEqual(
                    req(
                        b'{"budget":12}',
                        {"Content-Type": "application/json", "Origin": "https://bad.invalid"},
                    )[0],
                    403,
                )
            finally:
                s.shutdown()
                s.server_close()
                t.join()


if __name__ == "__main__":
    unittest.main()
