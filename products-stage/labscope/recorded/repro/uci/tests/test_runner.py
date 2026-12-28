import unittest, copy, json
from runner import *


class Tests(unittest.TestCase):
    def test_external_complete_grid(self):
        r = read()
        self.assertEqual(len(r), 1728)
        self.assertEqual(len(r), math.prod(map(len, DOMAINS)))
        self.assertEqual(
            hashlib.sha256(DATA.read_bytes()).hexdigest(),
            "b703a9ac69f11e64ce8c223c0a40de4d2e9d769f7fb20be5f8f2e8a619893d83",
        )

    def test_group_no_overlap(self):
        s = split(read())
        g = [{x[:2] for x, _ in v} for v in s.values()]
        self.assertFalse(g[0] & g[1] or g[1] & g[2] or g[0] & g[2])
        self.assertEqual([len(v) for v in s.values()], [864, 432, 432])

    def test_gold_true_and_mutated_counts(self):
        gold = split(read())["test"]
        e = score(gold, [y for _, y in gold])["evidence"]
        self.assertEqual(check_outputs(gold, e), 432)
        self.assertTrue(all(m["caught"] for m in mutations(gold, e)))

    def test_output_coverage(self):
        gold = split(read())["test"]
        with self.assertRaises(ValueError):
            score(gold, ["unacc"])

    def test_release_fail_and_repeat(self):
        r = run()
        s = run()
        for n, m in r["results"].items():
            self.assertEqual(m["evidence"], s["results"][n]["evidence"])
            self.assertEqual(m["release_gate"]["decision"], "BLOCK")
            self.assertTrue(all(v["caught"] for v in m["mutations"]))
