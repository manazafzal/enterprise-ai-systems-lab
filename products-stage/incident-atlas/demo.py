import json, pathlib
from atlas import analyze, digest
from workload import execute

ROOT = pathlib.Path(__file__).parent
# Calibration cases not fitted; scoring rule fixed and documented. Holdouts distinct route/order mixes.
CASES = [
    ("dev-db", "development", "db_schema", "ledger-db", ["invoice", "order", "invoice"], None),
    ("dev-auth", "development", "auth_scope", "identity", ["invoice", "order"], None),
    ("dev-catalog", "development", "catalog_parse", "catalog", ["order", "invoice", "order"], None),
    (
        "holdout-db",
        "holdout",
        "db_schema",
        "ledger-db",
        ["order", "invoice", "invoice", "order", "invoice"],
        None,
    ),
    (
        "holdout-auth",
        "holdout",
        "auth_scope",
        "identity",
        ["order", "order", "invoice", "order"],
        None,
    ),
    (
        "holdout-catalog",
        "holdout",
        "catalog_parse",
        "catalog",
        ["invoice", "order", "order", "order"],
        None,
    ),
    (
        "holdout-stock",
        "holdout",
        "stock_missing",
        "inventory",
        ["order", "invoice", "order", "invoice"],
        None,
    ),
    ("holdout-pricing", "holdout", "pricing_zero", "pricing", ["invoice", "order", "order"], None),
    ("holdout-ack", "holdout", "delivery_ack", "dispatch", ["order", "order", "invoice"], None),
    (
        "holdout-missing",
        "holdout",
        "catalog_parse",
        None,
        ["order", "invoice", "order"],
        {"catalog"},
    ),
    (
        "holdout-multiple",
        "holdout",
        ["catalog_parse", "db_schema"],
        None,
        ["order", "invoice"],
        None,
    ),
    ("holdout-healthy", "holdout", "healthy", None, ["order", "invoice", "order"], None),
]


def run():
    normal = execute(["invoice", "order", "invoice", "order"], "healthy", epoch=10000)
    outputs = []
    for i, (name, split, mode, truth, routes, mask) in enumerate(CASES):
        spans = execute(routes, mode, epoch=1000 * (i + 1), mask=mask)
        result = analyze(spans, normal)
        outputs.append(
            {
                "id": name,
                "split": split,
                "truth": truth,
                "injected_fault": mode,
                "mask": sorted(mask or []),
                "result": result,
                "spans": spans,
            }
        )
    rootless = json.loads((ROOT / "artifacts/rootless-reproducer.json").read_text())["spans"]
    visibility_case = {
        "id": "audit-rootless-ok",
        "split": "audit",
        "truth": None,
        "injected_fault": "missing ancestry",
        "mask": [],
        "result": analyze(rootless, normal),
        "spans": rootless,
    }
    outputs.append(visibility_case)
    h = [x for x in outputs if x["split"] == "holdout" and x["truth"]]
    negatives = [x for x in outputs if x["split"] == "holdout" and not x["truth"]]
    return {
        "scope": "Actual instrumented local Python and SQLite operations; logical ticks, not elapsed time; synthetic controlled faults; no external traffic or independent holdout author.",
        "baseline": "highest error-span count; ties earliest span start then service name",
        "metrics": {
            "holdout_faults": len(h),
            "atlas_top1": sum(x["result"]["selected"] == x["truth"] for x in h),
            "baseline_top1": sum(x["result"]["baseline_top"] == x["truth"] for x in h),
            "leaf_baseline_top1": sum(x["result"]["leaf_baseline_top"] == x["truth"] for x in h),
            "negative_cases": len(negatives),
            "correct_no_hypothesis": sum(x["result"]["selected"] is None for x in negatives),
        },
        "baseline_spans": normal,
        "cases": outputs,
    }


if __name__ == "__main__":
    obj = run()
    obj["digest"] = digest(obj)
    out = ROOT / "artifacts/evidence.json"
    out.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n")
    print(json.dumps(obj["metrics"], indent=2))
