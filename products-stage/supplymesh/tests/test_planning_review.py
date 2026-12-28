import unittest
from planning_review import operator_case, plan, review, RECORDS
from supplymesh import load_case


def req():
    return {
        "risk": 0.65,
        "service_floor": 0,
        "budget": 18000,
        "suppliers": {
            s["id"]: {"qualified": True, "cost": s["cost"], "capacity": s["capacity"], "lead": s["lead"]}
            for s in load_case()["suppliers"]
        },
    }


class TestPlanning(unittest.TestCase):
    def setUp(self):
        RECORDS.clear()

    def test_excluded_supplier_no_orders(self):
        r = req()
        r["suppliers"]["primary"]["qualified"] = False
        d = plan(r)
        self.assertEqual(d["status"], "OPTIMAL")
        self.assertEqual(sum(d["plan"]["orders"]["primary"]), 0)

    def test_constraints_bind(self):
        r = req()
        a = plan(r)
        r["budget"] = 13000
        b = plan(r)
        self.assertNotEqual(a["case_digest"], b["case_digest"])
        self.assertNotEqual(a["review_offer"]["digest"], b["review_offer"]["digest"])
        req0 = {
            "token": a["review_offer"]["token"],
            "digest": b["review_offer"]["digest"],
            "decision": "accept_for_planning",
        }
        with self.assertRaises(PermissionError):
            review(req0)

    def test_no_offer_infeasible(self):
        r = req()
        r["budget"] = 0
        r["service_floor"] = 0.99
        d = plan(r)
        self.assertEqual(d["status"], "INFEASIBLE")
        self.assertNotIn("review_offer", d)

    def test_exact_review_and_replay(self):
        d = plan(req())
        o = d["review_offer"]
        r = {"token": o["token"], "digest": o["digest"], "decision": "accept_for_planning"}
        a = review(r)
        self.assertFalse(a["external_effect"])
        self.assertEqual(a, review(r))
        r["decision"] = "reject"
        with self.assertRaises(FileExistsError):
            review(r)

    def test_reject_unknown_fields(self):
        r = req()
        r["suppliers"]["primary"]["qualified"] = "true"
        with self.assertRaises(ValueError):
            operator_case(r)

    def test_expiration(self):
        d = plan(req())
        o = d["review_offer"]
        RECORDS[o["token"]]["created"] -= 700
        with self.assertRaises(PermissionError):
            review({"token": o["token"], "digest": o["digest"], "decision": "reject"})
