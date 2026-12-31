import unittest, copy, json, threading, urllib.request, urllib.error
from http.server import ThreadingHTTPServer
from atlas import load, analyze, digest
from workload import execute
from demo import run
from server import Handler


class TestAtlas(unittest.TestCase):
    def setUp(self):
        self.s = execute(["invoice", "order"], "db_schema")

    def test_real_sql_error(self):
        a = analyze(self.s)
        self.assertEqual(a["selected"], "ledger-db")
        self.assertEqual(
            next(x for x in a["hypotheses"] if x["service"] == "ledger-db")["witnesses"][0][
                "error_kind"
            ],
            "OperationalError",
        )

    def test_propagated_not_local(self):
        a = analyze(self.s)
        h = {x["service"]: x for x in a["hypotheses"]}
        self.assertEqual(h["gateway"]["local_errors"], 0)
        self.assertEqual(h["gateway"]["propagated_errors"], 1)

    def test_order_invariant(self):
        self.assertEqual(
            analyze(self.s)["trace_digest"], analyze(list(reversed(self.s)))["trace_digest"]
        )

    def test_identical_retry_dedup(self):
        self.assertEqual(analyze(self.s + self.s)["span_count"], len(self.s))

    def test_conflicting_retry(self):
        r = dict(self.s[0])
        r["operation"] = "modified"
        with self.assertRaisesRegex(ValueError, "conflicting"):
            load(self.s + [r])

    def test_missing_parent(self):
        a = analyze([s for s in self.s if s["service"] != "billing"])
        self.assertIsNone(a["selected"])
        self.assertTrue(a["missing_parents"])

    def test_missing_failed_leaf(self):
        a = analyze([s for s in self.s if s["service"] != "ledger-db"])
        self.assertIsNone(a["selected"])
        self.assertTrue(a["unresolved_dependency_errors"])

    def test_rootless(self):
        a = analyze([s for s in self.s if s["service"] != "gateway"])
        self.assertIsNone(a["selected"])
        self.assertTrue(a["rootless_traces"])

    def test_temporal_parent_cycle(self):
        r = copy.deepcopy(self.s)
        r[0]["parent_id"] = r[0]["span_id"]
        with self.assertRaisesRegex(ValueError, "nesting"):
            load(r)

    def test_invalid_tick(self):
        r = copy.deepcopy(self.s)
        r[0]["start_tick"] = True
        with self.assertRaisesRegex(ValueError, "time"):
            load(r)

    def test_unexpected_fields(self):
        r = copy.deepcopy(self.s)
        r[0]["truth"] = "gateway"
        with self.assertRaisesRegex(ValueError, "schema"):
            load(r)

    def test_wrong_trace_id(self):
        r = copy.deepcopy(self.s)
        r[0]["trace_id"] = "invalid"
        with self.assertRaisesRegex(ValueError, "identifier"):
            load(r)

    def test_multiple_roots(self):
        r = copy.deepcopy(self.s)
        r[1]["parent_id"] = None
        with self.assertRaisesRegex(ValueError, "multiple roots"):
            load(r)

    def test_fault_mode_variants(self):
        for mode, expected in [
            ('auth_scope', 'identity'),
            ('catalog_parse', 'catalog'),
            ('stock_missing', 'inventory'),
            ('pricing_zero', 'pricing'),
            ('delivery_ack', 'dispatch'),
        ]:
            self.assertEqual(analyze(execute(['order'], mode))['selected'], expected)

    def test_multiple_ambiguous(self):
        a = analyze(execute(['order', 'invoice'], ['catalog_parse', 'db_schema']))
        self.assertIsNone(a["selected"])
        self.assertEqual(a["status"], "INSUFFICIENT_OR_AMBIGUOUS")

    def test_healthy(self):
        self.assertEqual(analyze(execute(["order"], "healthy"))["status"], "NO_ERROR_OBSERVED")

    def test_graph_exact_links(self):
        a = analyze(self.s)
        edges = {(r["caller"], r["callee"]): r for r in a["edges"]}
        self.assertEqual(edges[('billing', 'ledger-db')]['errors'], 1)
        self.assertEqual(edges[('gateway', 'identity')]['calls'], 2)
        self.assertGreater(
            edges[('billing', 'ledger-db')]['last_tick'],
            edges[('billing', 'ledger-db')]['first_tick'],
        )

    def test_timeline(self):
        a = analyze(self.s)
        self.assertEqual([x["status"] for x in a["timeline"]], ["ERROR", "OK"])
        self.assertEqual(a["timeline"][0]["local_error_services"], ["ledger-db"])

    def test_reference_observed(self):
        a = analyze(self.s, execute(["invoice"], "db_schema", epoch=1000))
        self.assertEqual(a["hypotheses"][0]["reference_local_errors"], 1)

    def test_repeat_and_heldout(self):
        a = run()
        self.assertEqual(digest(a), digest(run()))
        self.assertEqual(
            a["metrics"],
            {
                "holdout_faults": 6,
                "atlas_top1": 6,
                "baseline_top1": 0,
                "leaf_baseline_top1": 6,
                "negative_cases": 3,
                "correct_no_hypothesis": 3,
            },
        )


class TestApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.t = threading.Thread(target=cls.srv.serve_forever, daemon=True)
        cls.t.start()
        cls.base = f"http://127.0.0.1:{cls.srv.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.t.join()

    def query(self, path, body=None):
        req = urllib.request.Request(
            self.base + path, data=body, headers={"Content-Type": "application/json"}
        )
        return urllib.request.urlopen(req, timeout=5)

    def test_ui(self):
        self.assertIn(b"Incident Atlas", self.query("/").read())

    def test_api_recompute(self):
        raw = json.load(self.query("/api/evidence"))
        c = raw["cases"][3]
        a = json.load(
            self.query(
                "/api/analyze",
                json.dumps({"spans": c["spans"], "normal": raw["baseline_spans"]}).encode(),
            )
        )
        self.assertEqual(a, c["result"])

    def test_api_invalid(self):
        for b in (b'{}', b'{"spans":[]}', b'{"spans":[],"spans":[]}', b'{"spans":[],"extra":true}'):
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                self.query("/api/analyze", b)
            self.assertEqual(ctx.exception.code, 400)


if __name__ == '__main__':
    unittest.main()
