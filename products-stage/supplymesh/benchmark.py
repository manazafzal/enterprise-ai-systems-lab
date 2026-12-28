import json, time, copy, hashlib, statistics, platform, resource
from pathlib import Path
from supplymesh import *
import scipy

c = load_case()


def summary(r):
    return {
        "status": r["status"],
        "purchase": r.get("plan", {}).get("purchase_cost"),
        "objective": r.get("objective"),
        "solver_ms": r["meta"]["solver_ms"],
        "worst_heldout": min((s["service"] for s in r.get("plan", {}).get("heldout", [])), default=None),
    }


cases = []
for risk in np.linspace(0, 1, 6):
    cases.append({"risk": float(risk), **summary(optimize(c, float(risk)))})
big = copy.deepcopy(c)
big["periods"] = [f"P{i}" for i in range(24)]
big["demand"] = [100] * 24
big["budget"] = 100000
big["suppliers"] = [{"id": f"s{i}", "cost": 20 + i, "capacity": 100, "lead": i % 3} for i in range(20)]
big["scenarios"] = [
    {
        "id": f"sc{k}",
        "weight": 1 / 12,
        "multipliers": {f"s{i}": [0.3 if (i + k + t) % 13 == 0 else 1 for t in range(24)] for i in range(20)},
        "demand_factor": [1 + (k % 3) / 10] * 24,
    }
    for k in range(12)
]
big["heldout"] = []
timings = []
for _ in range(30):
    start = time.perf_counter()
    r = optimize(c)
    timings.append((time.perf_counter() - start) * 1e3)
start = time.perf_counter()
r = optimize(big)
big_ms = (time.perf_counter() - start) * 1e3
d = {
    "scope": "local Python CPU; no TCP, edge, database or deployment; synthetic all cases",
    "python": platform.python_version(),
    "scipy": scipy.__version__,
    "numpy": np.__version__,
    "case_sha256": hashlib.sha256(DEFAULT.read_bytes()).hexdigest(),
    "risk_sensitivity": cases,
    "default_30_runs_ms": {
        "p50": statistics.median(timings),
        "p95_nearest_rank": sorted(timings)[28],
        "max": max(timings),
    },
    "max_dimension_once": {
        "wall_ms": big_ms,
        "status": r["status"],
        "meta": r["meta"],
        "rss_peak_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    },
    "limits": {
        "suppliers": MAX_SUPPLIERS,
        "periods": MAX_PERIODS,
        "training_scenarios": MAX_SCENARIOS,
        "heldout_scenarios": MAX_SCENARIOS,
        "solver_time_limit_seconds": 3,
        "public_local_http_fixed_case_only": True,
    },
}
print(json.dumps(d, indent=2, allow_nan=False))
