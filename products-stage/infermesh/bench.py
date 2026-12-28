import json, time, hashlib
from engine import *


def run():
    # Policies frozen prior to holdout evaluation; no tuning on these seeds.
    definitions = [(11, 1000, "mixed", "development")] + [
        (seed, 250, s, "holdout") for seed in (91, 371, 2027) for s in SCENARIOS
    ]
    runs = []
    for seed, n, s, split in definitions:
        start = time.perf_counter()
        t = workload(seed, n, s)
        res = compare(t, 0)
        runs.append(
            {
                "seed": seed,
                "count": n,
                "scenario": s,
                "split": split,
                "trace_sha256": res["trace_sha256"],
                "results": [
                    {
                        "policy": r["policy"],
                        "metrics": r["metrics"],
                        "tenants": r["tenants"],
                        "workers": r["workers"],
                    }
                    for r in res["results"]
                ],
                "host_compute_seconds": time.perf_counter() - start,
            }
        )
    losses = []
    for run in runs:
        if run["split"] != "holdout":
            continue
        b = run["results"][0]["metrics"]
        c = run["results"][3]["metrics"]
        for metric in ["p95_ttft_ms", "p95_e2e_ms", "deadline_miss_rate"]:
            if c[metric] > b[metric]:
                losses.append(
                    {
                        "seed": run["seed"],
                        "scenario": run["scenario"],
                        "metric": metric,
                        "fcfs": b[metric],
                        "cache_fair": c[metric],
                    }
                )
    return {
        "label": "SIMULATION; no GPU/energy/cost extrapolation",
        "runs": runs,
        "cache_fair_loses": losses,
        "holdout_count": len(runs) - 1,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
