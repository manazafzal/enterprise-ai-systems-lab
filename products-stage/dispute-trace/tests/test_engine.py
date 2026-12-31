import unittest, copy, json, threading, urllib.request, urllib.error
from engine import analyze, hash_
from fixtures import rows, case
from demo import run
from server import Handler
from http.server import ThreadingHTTPServer


def fixture(name):
    return next(x["case"] for x in rows() if x["id"] == name)


class Tests(unittest.TestCase):
    def test_expected_states(self):
        for x in rows():
            self.assertEqual(analyze(x["case"])["state"], x["expected"], x["id"])

    def test_silence_not_satisfaction(self):
        self.assertEqual(analyze(fixture("silence"))["review"], "REVIEW")

    def test_unelapsed_window(self):
        self.assertEqual(analyze(fixture("window-open"))["state"], "PENDING_WINDOW")

    def test_exact_window(self):
        c = fixture("silence")
        c["coverage_through"] = "2026-12-03T00:01:00Z"
        self.assertEqual(analyze(c)["state"], "ASSUMED_NO_FURTHER_HELP")

    def test_after_close_followup(self):
        self.assertEqual(analyze(fixture("followup-after-close"))["review"], "REVIEW")

    def test_handoff_queue_not_confirmed(self):
        self.assertIn("PROCEDURE_QUEUE_POLICY_MISMATCH", analyze(fixture("wrong-queue"))["gaps"])

    def test_acceptance_missing(self):
        self.assertIn("HANDOFF_ACCEPTANCE_MISSING", analyze(fixture("handoff-missing"))["gaps"])

    def test_expired_policy(self):
        self.assertIn("POLICY_NOT_EFFECTIVE_AT_OPEN", analyze(fixture("policy-expired"))["gaps"])

    def test_policy_change_window(self):
        c = fixture("silence")
        c["policy"]["effective_until"] = "2026-12-02T00:00:00Z"
        self.assertIn("WINDOW_CROSSES_POLICY_VERSION", analyze(c)["gaps"])

    def test_timeline_order(self):
        c = fixture("configured")
        r = analyze(c)
        c["events"].reverse()
        self.assertEqual(analyze(c), r)

    def test_exact_duplicate_dedup(self):
        c = fixture("configured")
        r = analyze(c)
        c["events"].append(c["events"][2])
        self.assertEqual(analyze(c), r)

    def test_conflicting_duplicate(self):
        c = fixture("configured")
        e = copy.deepcopy(c["events"][2])
        e["procedure"] = "different"
        c["events"].append(e)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            analyze(c)

    def test_actor_mismatch(self):
        c = fixture("configured")
        c["events"][2]["actor"] = "customer"
        with self.assertRaises(ValueError):
            analyze(c)

    def test_unknown_event_field(self):
        c = fixture("configured")
        c["events"][0]["text"] = "private data"
        with self.assertRaises(ValueError):
            analyze(c)

    def test_missing_open(self):
        c = fixture("configured")
        c["events"].pop(0)
        with self.assertRaises(ValueError):
            analyze(c)

    def test_timestamp_after_coverage(self):
        c = fixture("configured")
        c["coverage_through"] = "2026-12-01T00:01:00Z"
        with self.assertRaises(ValueError):
            analyze(c)

    def test_no_claim_when_same_timestamp(self):
        self.assertIn("SAME_TIMESTAMP_ORDER_UNPROVEN", analyze(fixture("ambiguous-order"))["gaps"])

    def test_no_false_human_resolution(self):
        self.assertIn(
            "HUMAN_OUTCOME_WITHOUT_CONFIRMED_HANDOFF",
            analyze(fixture("human-claim-unlinked"))["gaps"],
        )

    def test_evidence_receipts(self):
        r = analyze(fixture("configured"))
        self.assertIn("e3", [x["event"]["id"] for x in r["evidence"]])
        for e in r["evidence"]:
            self.assertEqual(e["event_digest"], hash_(e["event"]))
        h = r.pop("packet_digest")
        self.assertEqual(hash_(r), h)

    def late(self, hours=49):
        return case(
            'late-reply',
            [('opened', 0), ('ai_answer', 1), ('followup', 2870), ('ai_answer', 2880)],
            'PENDING_WINDOW',
            hours=hours,
        )['case']

    def test_independent_audit_p0_latest_answer_controls(self):
        r = analyze(self.late())
        self.assertEqual(r['state'], 'PENDING_WINDOW')
        self.assertFalse(r['observation_window']['elapsed'])
        self.assertEqual(r['observation_window']['controlling_answer_id'], 'e3')
        self.assertEqual(r['observation_window']['required_through'], '2026-12-05T00:00:00Z')

    def test_latest_answer_exact_boundary(self):
        c = self.late(96)
        self.assertEqual(analyze(c)['state'], 'ASSUMED_NO_FURTHER_HELP')
        c['coverage_through'] = '2026-12-04T23:59:59Z'
        self.assertEqual(analyze(c)['state'], 'PENDING_WINDOW')

    def test_late_out_of_order_and_exact_duplicate(self):
        c = self.late()
        r = analyze(c)
        c['events'] = list(reversed(c['events'])) + [c['events'][-1]]
        self.assertEqual(analyze(c), r)

    def test_late_conflicting_duplicate(self):
        c = self.late()
        d = copy.deepcopy(c['events'][-1])
        d['at'] = '2026-12-02T23:59:59Z'
        c['events'].append(d)
        with self.assertRaisesRegex(ValueError, 'conflicting event duplicate'):
            analyze(c)

    def test_latest_window_crosses_policy_version(self):
        c = self.late()
        c['policy']['effective_until'] = '2026-12-04T00:00:00Z'
        r = analyze(c)
        self.assertIn('WINDOW_CROSSES_POLICY_VERSION', r['gaps'])
        self.assertEqual(r['first_missing_evidence']['owner_role'], 'QA policy owner')

    def test_unsupported_window_basis(self):
        c = self.late()
        c['policy']['window_basis'] = 'first_answer'
        with self.assertRaisesRegex(ValueError, 'policy schema'):
            analyze(c)

    def test_old_human_request_not_overridden(self):
        c = case(
            'request-before-answer',
            [
                ('opened', 0),
                ('human_requested', 1),
                ('ai_answer', 2),
                ('followup', 3),
                ('customer_confirmed', 4),
            ],
            'UNRESOLVED',
        )['case']
        self.assertEqual(analyze(c)['state'], 'UNRESOLVED')

    def test_incomplete_procedure_requires_route(self):
        c = case(
            'route-missing',
            [
                ('opened', 0),
                ('ai_answer', 1),
                ('procedure_completed', 2, {'procedure': 'billing-review'}),
                ('crm_closed', 3),
            ],
            'INSUFFICIENT_EVIDENCE',
        )['case']
        r = analyze(c)
        self.assertEqual(r['state'], 'INSUFFICIENT_EVIDENCE')
        self.assertEqual(r['first_missing_evidence']['code'], 'PROCEDURE_ROUTE_MISSING')
        self.assertEqual(r['first_missing_evidence']['event_ids'], ['e2'])

    def test_precise_first_handoff_requirement(self):
        r = analyze(fixture('handoff-missing'))
        t = r['first_missing_evidence']
        self.assertEqual(t['code'], 'HANDOFF_ACCEPTANCE_MISSING')
        self.assertEqual(t['owner_role'], 'Queue owner')
        self.assertEqual(t['event_ids'], ['e2', 'e3'])
        self.assertEqual(
            r['review_tasks'][-1]['code'], 'CRM_CLOSED_NOT_PROOF_OF_CUSTOMER_RESOLUTION'
        )

    def test_trigger_before_acceptance_requirement(self):
        r = analyze(fixture('missing-trigger'))
        self.assertEqual(r['first_missing_evidence']['code'], 'HANDOFF_TRIGGER_UNVERIFIED')

    def test_successful_handoff_still_not_resolution(self):
        r = analyze(fixture('configured'))
        self.assertEqual(r['first_missing_evidence']['code'], 'LINKED_HANDOFF_ACCEPTANCE')

    def test_confirmed_needs_no_missing_evidence(self):
        self.assertIsNone(analyze(fixture('dev-confirm'))['first_missing_evidence'])

    def test_followup_after_handoff(self):
        c = fixture('configured')
        e = copy.deepcopy(c['events'][1])
        e.update(
            id='late',
            kind='followup',
            actor='customer',
            source='customer-fixture',
            at='2026-12-01T01:00:00Z',
        )
        c['events'].append(e)
        r = analyze(c)
        self.assertEqual(r['state'], 'UNRESOLVED')
        self.assertEqual(r['first_missing_evidence']['code'], 'FURTHER_HELP_AFTER_HANDOFF')

    def test_reproducibility(self):
        self.assertEqual(hash_(run()), hash_(run()))
        self.assertEqual(run()["metrics"]["exact_state_matches"], 17)


class Api(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.t = threading.Thread(target=cls.s.serve_forever, daemon=True)
        cls.t.start()
        cls.base = f"http://127.0.0.1:{cls.s.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.s.shutdown()
        cls.s.server_close()
        cls.t.join()

    def request(self, path, body=None):
        return urllib.request.urlopen(
            urllib.request.Request(
                self.base + path, data=body, headers={"Content-Type": "application/json"}
            ),
            timeout=5,
        )

    def test_entry(self):
        self.assertIn(b"DisputeTrace", self.request("/").read())

    def test_api_replay(self):
        c = fixture("configured")
        self.assertEqual(
            json.load(self.request("/api/analyze", json.dumps(c).encode())), analyze(c)
        )

    def test_host_origin_denied(self):
        for headers in ({'Host': 'attacker.example'}, {'Origin': 'http://attacker.example'}):
            for path, body in [
                ('/', None),
                ('/api/analyze', json.dumps(fixture('configured')).encode()),
            ]:
                req = urllib.request.Request(
                    self.base + path,
                    data=body,
                    headers={'Content-Type': 'application/json', **headers},
                )
                with self.assertRaises(urllib.error.HTTPError) as ctx:
                    urllib.request.urlopen(req, timeout=5)
                self.assertEqual(ctx.exception.code, 403)

    def test_bad_payload(self):
        for b in (b'{}', b'{"id":"x","id":"y"}'):
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                self.request("/api/analyze", b)
            self.assertEqual(ctx.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
