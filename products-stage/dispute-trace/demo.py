import json, pathlib
from fixtures import rows
from engine import analyze, hash_

ROOT = pathlib.Path(__file__).parent


def run():
    results = [{**x, "result": analyze(x["case"])} for x in rows()]
    h = [x for x in results if x["split"] == "holdout"]
    regression = [x for x in results if x["split"] == "audit-regression"]
    positive = {"CUSTOMER_CONFIRMED", "HUMAN_REPORTED_RESOLVED"}
    truth = [x["expected"] in positive for x in h]
    baseline = [x["result"]["baseline_status"] == "RESOLVED" for x in h]
    simple = [
        any(e["kind"] in ("customer_confirmed", "human_resolved") for e in x["case"]["events"]) for x in h
    ]
    actual = [x["result"]["review"] == "EVIDENCE_SUPPORTS_RECORDED_RESOLUTION" for x in h]

    def scores(pred):
        return {
            "binary_correct": sum(t == p for t, p in zip(truth, pred)),
            "unsupported_resolution_flags": sum(not t and p for t, p in zip(truth, pred)),
            "missed_supported_resolution": sum(t and not p for t, p in zip(truth, pred)),
        }

    return {
        "scope": (
            "Authored, fictional closed-case QA event fixtures; not customer data or vendor billing"
            " adjudication"
        ),
        "metrics": {
            "audit_regression_cases": len(regression),
            "audit_regression_matches": sum(x["result"]["state"] == x["expected"] for x in regression),
            "holdout_cases": len(h),
            "exact_state_matches": sum(x["result"]["state"] == x["expected"] for x in h),
            "disputetrace": scores(actual),
            "closed_status_baseline": scores(baseline),
            "explicit_event_baseline": scores(simple),
        },
        "cases": results,
    }


if __name__ == "__main__":
    o = run()
    o["digest"] = hash_(o)
    (ROOT / "artifacts/evidence.json").write_text(json.dumps(o, indent=2, sort_keys=True) + "\n")
    print(json.dumps(o["metrics"], indent=2))
