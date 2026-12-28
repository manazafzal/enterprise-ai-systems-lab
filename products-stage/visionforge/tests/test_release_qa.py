import unittest, tempfile, threading, urllib.request, urllib.error, json
from pathlib import Path
from unittest.mock import patch
import numpy as np
import core, server


class ReleaseQA(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = core.run(24)["manifest"]

    def test_nonfinite_verdict_never_accepts(self):
        p = np.array([-np.inf, np.inf, np.nan, -1.0, 1.1, 0.0, 0.2, 0.5, 0.8, 1.0])
        self.assertEqual(
            core.verdict(p, np.ones(len(p), dtype=bool)).tolist(),
            ["review"] * 5 + ["accept", "accept", "review", "reject", "reject"],
        )
        for p in [
            np.array(["0.1", "0.9"]),
            np.array([True, False]),
            np.array([1 + 2j, 1 + 0j]),
            np.array([None, "0.1"], dtype=object),
        ]:
            self.assertEqual(core.verdict(p, np.ones(2, dtype=bool)).tolist(), ["review", "review"])

    def test_invalid_quality_and_thresholds(self):
        self.assertEqual(core.verdict(np.array([0.1, 0.9]), np.array([1, 0])).tolist(), ["review", "review"])
        self.assertEqual(
            core.verdict(np.array([0.1, 0.9]), np.array([False, False])).tolist(), ["review", "review"]
        )
        for lo, hi in [
            (float("nan"), 0.8),
            (0.2, float("inf")),
            (0, 0),
            (0.9, 0.1),
            (-1, 0.8),
            (0.2, 2),
            ("0.2", 0.8),
        ]:
            self.assertEqual(
                core.verdict(np.array([0.1, 0.9]), np.ones(2, dtype=bool), lo, hi).tolist(),
                ["review", "review"],
            )
        with self.assertRaises(ValueError):
            core.verdict(np.array([0.1, 0.9]), np.array([True]))

    def test_invalid_raster_fails_closed(self):
        for x in [
            np.full((64, 64), float("nan")),
            np.full((64, 64), float("-inf")),
            np.full((64, 64), float("inf")),
            np.zeros((65, 64)),
            np.full((64, 64), 300),
            np.full((64, 64), -1),
            np.full((64, 64), "10"),
            np.full((64, 64), True),
        ]:
            self.assertFalse(core.quality_ok(x))
            with self.assertRaises(ValueError):
                core.featurize(x)

    def test_probability_calibration_rejects_invalid(self):
        for p in [
            np.array([0.1, np.nan]),
            np.array([0.1, -np.inf]),
            np.array([0.1, np.inf]),
            np.array([0.1, 1.2]),
            np.array([0.1, -0.1]),
        ]:
            with self.assertRaises(ValueError):
                core.checked_probabilities(p)
            with self.assertRaises(ValueError):
                core.calibration(p, [0, 1])

    def test_frozen_real_evidence_gate(self):
        e = core.real_release_evidence()
        self.assertTrue(e["verified"])
        self.assertEqual(e["decision"], "BLOCK")
        self.assertTrue(e["no_auto_release"])
        self.assertEqual(
            [
                (a["method"], a["defect_provisional_pass"], a["normal_review_or_block"])
                for a in e["algorithms"]
            ],
            [("global_knn", 10, 14), ("patch_knn", 3, 16)],
        )
        self.assertEqual(sum(g["defect_provisional_pass"] for g in e["algorithms"][1]["groups"]), 3)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "e.json"
            self.assertEqual(core.real_release_evidence(p)["decision"], "BLOCK")
            p.write_text("{}")
            self.assertFalse(core.real_release_evidence(p)["verified"])

    def test_group_coverage_and_release_gate(self):
        self.assertFalse(self.m["release_qa"]["automatic_release_enabled"])
        self.assertEqual(self.m["release_qa"]["synthetic"]["decision"], "BLOCK")
        for policy, groups in self.m["release_qa"]["synthetic"]["groups"].items():
            self.assertEqual(sum(g["n"] for g in groups), 120)
            self.assertEqual(
                sum(g["defect_escapes"] for g in groups), self.m["metrics"][policy]["defect_escapes"]
            )
            self.assertEqual(sum(g["defects"] for g in groups), 80)
        fake = {
            "policy": [
                {"split": "heldout", "condition": "a", "label": 1, "decision": "reject"},
                {"split": "heldout", "condition": "a", "label": 0, "decision": "accept"},
            ]
        }
        self.assertEqual(core.synthetic_release_gate(fake)["decision"], "REVIEW")

    def test_http_gate_and_invalid_evidence(self):
        with tempfile.TemporaryDirectory() as d:
            s = server.make_server(0, d)
            t = threading.Thread(target=s.serve_forever, daemon=True)
            t.start()
            url = "http://127.0.0.1:" + str(s.server_port)
            try:
                with urllib.request.urlopen(url + "/release-evidence") as r:
                    real = json.load(r)
                    self.assertEqual(real["decision"], "BLOCK")
                    self.assertTrue(real["verified"])
                with patch("core.run", side_effect=ValueError("internal invalid evidence")):
                    req = urllib.request.Request(
                        url + "/run", data=b'{"budget":12}', headers={"Content-Type": "application/json"}
                    )
                    with self.assertRaises(urllib.error.HTTPError) as exc:
                        urllib.request.urlopen(req)
                    self.assertEqual(exc.exception.code, 422)
                    self.assertEqual(json.load(exc.exception)["release_decision"], "BLOCK")
                self.assertEqual(list(Path(d).glob("*.json")), [])
            finally:
                s.shutdown()
                s.server_close()
                t.join()
