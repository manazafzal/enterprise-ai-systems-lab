import copy, unittest, math
import numpy as np
from supplymesh import load_case, optimize, report, baseline, evaluate, validate


class TestRobust(unittest.TestCase):
    def setUp(self):
        self.c = load_case()

    def test_default_correctness(self):
        d = optimize(self.c)
        self.assertEqual(d["status"], "OPTIMAL")
        self.assertLessEqual(d["plan"]["purchase_cost"], self.c["budget"] + 1e-5)
        self.assertGreater(d["plan"]["heldout"][0]["service"], d["baseline"]["heldout"][0]["service"])
        for p in ["plan", "baseline"]:
            for sc in d[p]["training"] + d[p]["heldout"]:
                for r in sc["rows"]:
                    self.assertAlmostEqual(r["opening"] + r["arrivals"], r["closing"] + r["served"], places=6)
                    self.assertAlmostEqual(r["demand"], r["served"] + r["shortage"], places=6)
                    self.assertGreaterEqual(r["closing"], 0)
                self.assertAlmostEqual(
                    sum(sum(v) for v in d[p]["orders"].values()),
                    sum(r["arrivals"] for r in sc["rows"]) + sc["delivery_loss"] + sc["outside_horizon"],
                    places=6,
                )

    def test_training_floor(self):
        d = optimize(self.c, 0.65, 0.98)
        self.assertEqual(d["status"], "OPTIMAL")
        self.assertTrue(all(s["service"] >= 0.98 - 1e-7 for s in d["optimized_recourse"]))

    def test_infeasible(self):
        self.c["budget"] = 0
        d = optimize(self.c, 0.65, 0.99)
        self.assertEqual(d["status"], "INFEASIBLE")
        self.assertNotIn("plan", d)

    def test_heldout_no_fit(self):
        a = optimize(self.c)
        self.c["heldout"][0]["demand_factor"] = [2] * 6
        b = optimize(self.c)
        self.assertEqual(a["plan"]["orders"], b["plan"]["orders"])

    def test_reject_shape(self):
        for mutate in [
            lambda c: c.update(currency="EUR"),
            lambda c: c["demand"].pop(),
            lambda c: c["suppliers"].append(c["suppliers"][0]),
            lambda c: c["scenarios"][0].update(weight=0.4),
            lambda c: c["demand"].__setitem__(0, float("nan")),
        ]:
            c = copy.deepcopy(self.c)
            mutate(c)
            with self.assertRaises(ValueError):
                validate(c)

    def test_extreme_risk(self):
        for risk in [0.0, 1.0]:
            self.assertEqual(optimize(self.c, risk)["status"], "OPTIMAL")

    def test_one_period_oracle(self):
        c = {
            "currency": "USD",
            "unit": "lot",
            "periods": ["T"],
            "demand": [4],
            "initial_inventory": 0,
            "budget": 10,
            "holding_cost": 1,
            "shortage_cost": 8,
            "suppliers": [
                {"id": "a", "cost": 1, "capacity": 4, "lead": 0},
                {"id": "b", "cost": 2, "capacity": 4, "lead": 0},
            ],
            "scenarios": [
                {"id": "x", "weight": 0.5, "demand_factor": [1]},
                {"id": "y", "weight": 0.5, "demand_factor": [1], "multipliers": {"a": [0]}},
            ],
        }
        d = optimize(c, 1)
        brute = min(q + 2 * r + 8 * max(0, 4 - r) for q in range(5) for r in range(5) if q + 2 * r <= 10)
        self.assertEqual(d["status"], "OPTIMAL")
        self.assertAlmostEqual(brute, d["objective"])

    def test_synthetic_seeded_conservation(self):
        rng = np.random.default_rng(63)
        for k in range(30):
            c = copy.deepcopy(self.c)
            c["demand"] = [int(x) for x in rng.integers(30, 170, 6)]
            d = optimize(c, float(rng.uniform()))
            self.assertEqual(d["status"], "OPTIMAL")
            for sc in d["optimized_recourse"]:
                for r in sc["rows"]:
                    self.assertAlmostEqual(r["opening"] + r["arrivals"], r["closing"] + r["served"], places=5)


if __name__ == "__main__":
    unittest.main()
