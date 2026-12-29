import unittest, copy, random
from dataclasses import asdict
from engine import *


class TestEngine(unittest.TestCase):
    def r(
        self,
        id="a",
        arrival=0,
        tenant="t",
        model="small",
        adapter="base",
        prefix="p",
        prefix_tokens=64,
        prompt_tokens=80,
        output_tokens=16,
        deadline=300,
    ):
        return asdict(
            Request(
                id,
                arrival,
                tenant,
                model,
                adapter,
                prefix,
                prefix_tokens,
                prompt_tokens,
                output_tokens,
                deadline,
            )
        )

    def test_reproducible(self):
        x = workload(91, 100, "mixed")
        self.assertEqual(x, workload(91, 100, "mixed"))
        self.assertNotEqual(x, workload(92, 100, "mixed"))
        self.assertEqual(compare(x, 0), compare(x, 0))

    def test_shape_rejections(self):
        changes = {
            "arrival": True,
            "deadline": 0,
            "prompt_tokens": 0,
            "output_tokens": 513,
            "model": "invalid",
            "tenant": "<x>",
            "prefix_tokens": 81,
            "extra": True,
        }
        for k, v in changes.items():
            x = self.r()
            x[k] = v
            with self.subTest(k=k), self.assertRaises(ValueError):
                parse_trace([x])

    def test_duplicate_request(self):
        with self.assertRaises(ValueError):
            parse_trace([self.r(), self.r()])

    def test_conflicting_prefix_shape(self):
        with self.assertRaises(ValueError):
            parse_trace([self.r(), self.r(id="b", prefix_tokens=63)])

    def test_request_limit(self):
        with self.assertRaises(ValueError):
            workload(1, 1001)

    def test_synthetic_prefix_cache_hit(self):
        rows = simulate([self.r(), self.r("b", arrival=100)], "fcfs")["rows"]
        self.assertEqual(rows[0]["cached_tokens"], 0)
        self.assertEqual(rows[1]["cached_tokens"], 64)

    def test_tenant_adapter_model_isolation(self):
        for change in [{"tenant": "u"}, {"adapter": "other"}, {"model": "large"}]:
            trace = [self.r(), self.r("b", arrival=100, **change)]
            self.assertEqual(simulate(trace, "cache-fair")["rows"][1]["cached_tokens"], 0)

    def test_prefix_length_zero(self):
        trace = [self.r(prefix_tokens=0), self.r("b", arrival=100, prefix_tokens=0)]
        self.assertEqual(simulate(trace, "fcfs")["metrics"]["prefix_hit_rate"], 0)

    def test_deadline_equal_completion_on_time(self):
        # Worker-a: ceil(80/12)=7; two eight-token chunks ceil(8/3)=3 each; finish 13.
        r = simulate([self.r(deadline=13)], "fcfs")["rows"][0]
        self.assertEqual(r["finish"], 13)
        self.assertFalse(r["miss"])
        self.assertTrue(simulate([self.r(deadline=12)], "fcfs")["rows"][0]["miss"])

    def test_ttft_exists_and_ordered(self):
        for scenario in SCENARIOS:
            rs = compare(workload(17, 120, scenario), 300)
            for p in rs["results"]:
                with self.subTest(s=scenario, p=p["policy"]):
                    self.assertEqual(len(p["rows"]), 120)
                    self.assertEqual(len(set(x["id"] for x in p["rows"])), 120)
                    self.assertTrue(all(x["arrival"] <= x["first"] <= x["finish"] for x in p["rows"]))
                    self.assertTrue(all(w["peak_blocks"] <= w["capacity_blocks"] for w in p["workers"]))
                    self.assertTrue(
                        all(e["occupied"] is None or 0 <= e["occupied"] <= e["capacity"] for e in p["events"])
                    )

    def test_occupancy_metrics_not_event_limit_dependent(self):
        trace = workload(11, 90, "cache-thrash")
        a = simulate(trace, "cache-fair", events_limit=0)
        b = simulate(trace, "cache-fair", events_limit=4000)
        self.assertEqual(a["metrics"], b["metrics"])
        self.assertEqual(a["workers"], b["workers"])
        self.assertTrue(a["events_truncated"])

    def test_event_monotonic(self):
        e = simulate(workload(11, 100), "fcfs")["events"]
        self.assertEqual([r["t"] for r in e], sorted(r["t"] for r in e))

    def test_eviction_under_pressure(self):
        x = workload(13, 250, "cache-thrash")
        p = simulate(x, "cache-fair", events_limit=0)
        self.assertGreater(sum(w["evictions"] for w in p["workers"]), 0)

    def test_same_trace_and_work_conservation(self):
        trace = workload(371, 120, "long-tail")
        result = compare(trace, 0)
        for p in result["results"]:
            rows = p["rows"]
            m = p["metrics"]
            self.assertEqual(set(x["id"] for x in rows), set(x["id"] for x in trace))
            self.assertAlmostEqual(sum(x["miss"] for x in rows) / len(rows), m["deadline_miss_rate"])
            self.assertAlmostEqual(
                sum(x["cached_tokens"] > 0 for x in rows) / len(rows), m["prefix_hit_rate"]
            )
            self.assertTrue(all(0 <= w["utilization"] <= 1 for w in p["workers"]))

    def test_unschedulable_capacity(self):
        x = self.r(prompt_tokens=2048, output_tokens=512)
        with self.assertRaises(ValueError):
            parse_trace([x])

    def test_cpu_attention_parity(self):
        from cpu_probe import TinyAttention, np

        model = TinyAttention()
        seq = list(range(16))
        full, kv = model.forward(seq)
        _, past = model.forward(seq[:8])
        tail, kv2 = model.forward(seq[8:], past)
        self.assertTrue(np.allclose(full[8:], tail, rtol=1e-5, atol=1e-6))
        self.assertTrue(np.allclose(kv[0], kv2[0]))
        nxt = 13
        full2, _ = model.forward(seq + [nxt])
        incremental, _ = model.forward([nxt], kv)
        self.assertTrue(np.allclose(full2[-1], incremental[-1], rtol=1e-5, atol=1e-6))

    def test_cache_values_identical_across_token_partitions(self):
        from cpu_probe import TinyAttention, np

        for seed in (7, 77, 81):
            model = TinyAttention(seed=seed)
            seq = list(range(33))
            full, full_cache = model.forward(seq)
            x = model.E[seq] + model.P[: len(seq)]
            for cached, weights in zip(full_cache, (model.k, model.v)):
                # Mathematical projection is unchanged within float32 arithmetic error.
                np.testing.assert_allclose(cached, x @ weights, rtol=1e-5, atol=1e-6)
            for split in (1, 8, 16, 32):
                _, prefix = model.forward(seq[:split])
                suffix, cache = model.forward(seq[split:], prefix)
                for whole, recombined in zip(full_cache, cache):
                    np.testing.assert_array_equal(whole, recombined)
                np.testing.assert_allclose(full[split:], suffix, rtol=1e-5, atol=1e-6)


if __name__ == "__main__":
    unittest.main()
