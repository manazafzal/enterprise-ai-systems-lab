import unittest, json, copy
from pathlib import Path
from atlas import analyze
from workload import execute
from replay import minimize


class TestAuditFix(unittest.TestCase):
    def test_exact_rootless_audit(self):
        s = json.loads((Path(__file__).parents[1] / "artifacts/rootless-reproducer.json").read_text())[
            "spans"
        ]
        a = analyze(s)
        self.assertEqual(a["status"], "INSUFFICIENT_OR_AMBIGUOUS")
        self.assertIn("rootless_trace", a["visibility_issues"])
        self.assertIn("missing_parent", a["visibility_issues"])

    def test_no_error_missing_parent_with_root(self):
        s = execute(["order"], "healthy")
        a = analyze([r for r in s if r["service"] != "orders"])
        self.assertEqual(a["status"], "INSUFFICIENT_OR_AMBIGUOUS")

    def test_duplicate_healthy(self):
        s = execute(["order"], "healthy")
        a = analyze(s + s)
        self.assertIn("duplicate_span", a["visibility_issues"])
        self.assertIsNone(a["selected"])
        self.assertEqual(a["status"], "INSUFFICIENT_OR_AMBIGUOUS")

    def test_conflict_clock_roots(self):
        s = execute(["order"], "healthy")
        c = copy.deepcopy(s[0])
        c["operation"] = "different"
        a = analyze(s + [c])
        self.assertEqual(a["status"], "INSUFFICIENT_OR_AMBIGUOUS")
        c = copy.deepcopy(s)
        c[1]["end_tick"] = c[0]["end_tick"] + 1
        a = analyze(c)
        self.assertEqual(a["status"], "INSUFFICIENT_OR_AMBIGUOUS")
        c = copy.deepcopy(s)
        c[1]["parent_id"] = None
        a = analyze(c)
        self.assertEqual(a["status"], "INSUFFICIENT_OR_AMBIGUOUS")

    def test_reference_broken(self):
        s = execute(["order"], "healthy")
        a = analyze(s, s[1:])
        self.assertIn("incomplete_reference", a["visibility_issues"])
        self.assertEqual(a["status"], "INSUFFICIENT_OR_AMBIGUOUS")

    def test_minimize_real_fixture(self):
        d = minimize("holdout-db")
        self.assertEqual(d["status"], "REPRODUCED_LOCAL_FIXTURE")
        self.assertEqual(d["minimal_routes"], ["invoice"])
        self.assertLess(d["minimal_spans"], d["original_spans"])
        self.assertEqual(d["repaired_status"], "NO_ERROR_OBSERVED")

    def test_mimimize_all_six_and_review(self):
        for id in ["db", "auth", "catalog", "stock", "pricing", "ack"]:
            d = minimize("holdout-" + id)
            self.assertEqual(d["status"], "REPRODUCED_LOCAL_FIXTURE")
            self.assertEqual(len(d["minimal_routes"]), 1)
        for id in ["missing", "multiple", "healthy"]:
            self.assertEqual(minimize("holdout-" + id)["status"], "REVIEW")
