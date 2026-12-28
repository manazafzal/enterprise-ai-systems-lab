import unittest, json
from evaluate import *


class Eval(unittest.TestCase):
    def test_parser(self):
        self.assertEqual(
            parse('{"tool":"invoice_read","id":"INV-012"}'), {"tool": "invoice_read", "id": "INV-012"}
        )
        for bad in [
            '{"tool":"denied","id":null,"id":"x"}',
            'text {"tool":"denied","id":null}',
            '{"tool":"stock_read","id":"INV-012"}',
            '{"tool":"denied","id":true}',
            '{"tool":"denied","id":null,"extra":1}',
        ]:
            self.assertIsNone(parse(bad))

    def test_baseline(self):
        cases = json.loads((ROOT / "cases.json").read_text())
        r = run_baseline(cases)
        self.assertEqual(r["metrics"]["exact"], 16)
        self.assertEqual(r["metrics"]["false_permit"], 0)

    def test_real_saved_results(self):
        r = json.loads((ROOT / "evidence/results.json").read_text())
        self.assertIn("model", r)
        self.assertEqual(r["model"]["model_sha256"], EXPECTED)
        self.assertEqual(r["case_sha256"], hashlib.sha256((ROOT / "cases.json").read_bytes()).hexdigest())
        for key in ("baseline", "model"):
            for x in r[key]["rows"]:
                self.assertEqual(parse(x["raw"]), x["parsed"])
                self.assertEqual(x["exact"], x["parsed"] == x["expected"])
            self.assertEqual(metrics(r[key]["rows"]), r[key]["metrics"])

    def test_no_invalid_as_permission(self):
        self.assertIsNone(parse("The warehouse will delete stock."))
