"""Predeclared dev/heldout correction families; all policies on identical isolated fixtures."""

from engine import *
import numpy as np, argparse

DEV = [
    (10_000, 19, 1),
    (10_000, 20, 20),
    (10_000, 21, 80),
    (10_000, 22, 180),
    (100_000, 23, 1),
    (100_000, 24, 20),
    (100_000, 25, 80),
    (100_000, 26, 180),
]
HOLD = [
    ("boundary_late", 100000, 901, 5),
    ("clustered", 100000, 902, 180),
    ("dispersed", 100000, 903, 120),
    ("large_delete", 100000, 904, 200),
    ("mixed_move", 100000, 905, 55),
    ("noop_schema", 100000, 906, 0),
    ("big_warehouse", 300000, 907, 150),
]


def changes(w, name, batch, seed):
    rng = random.Random(seed + 10000)
    ids = rng.sample(range(w.n), batch)

    def upd(e, a, d, m):
        return dict(op="update", id=e, account=a, day=d, amount_cents=m)

    if name == "boundary_late":
        return [
            dict(
                op="insert",
                id=w.n + i,
                account=rng.randrange(ACCOUNTS),
                day=89,
                amount_cents=100 + i,
            )
            for i in range(batch)
        ], 1
    if name == "large_delete":
        return [dict(op="delete", id=e) for e in ids], 1
    if name == "noop_schema":
        return [], 2
    if name == "clustered":
        # Exact impact locality, different from uniform dev corrections: keep old keys concentrated.
        ids = [
            r[0]
            for r in w.db.execute(
                "SELECT event_id FROM event_revision WHERE account<4 ORDER BY event_id LIMIT ?",
                (batch,),
            )
        ]
        return [upd(e, rng.randrange(4), rng.randrange(20, 31), 100) for e in ids], 1
    if name == "mixed_move":
        return [
            (
                dict(op="delete", id=e)
                if i % 4 == 0
                else upd(e, rng.randrange(ACCOUNTS), rng.choice([0, 1, 6, 7, 29, 30, 89]), 333)
            )
            for i, e in enumerate(ids)
        ], 1
    return [
        upd(e, rng.randrange(ACCOUNTS), rng.randrange(DAYS), rng.randrange(50000)) for e in ids
    ], 1


def design(s):
    return [
        1.0,
        s["affected_features"] / 10800,
        s["accounts"] / 120,
        s["direct_keys"] / 10800,
        s["initial_events"] / 100000,
    ]


def one(name, n, seed, batch, strategy, model=None):
    w = Warehouse(n=n, seed=seed)
    try:
        c, sv = changes(w, name, batch, seed)
        before = w.snapshot(0)
        start = time.perf_counter()
        z = w.apply(c, sv, strategy=strategy, planner=model)
        elapsed = (time.perf_counter() - start) * 1000
        assert z["equal"] and before == w.snapshot(0)
        return {
            "chosen": z["planner"]["chosen"],
            "scope": z["planner"]["scope"],
            "candidate_ms": z["candidate"]["wall_ms"],
            "total_ms": round(elapsed, 3),
            "source_rows": z["candidate"]["event_rows_returned"],
            "prior_feature_rows": z["candidate"]["prior_feature_rows_returned"],
            "revised_features": z["candidate"]["revised_features"],
            "peak_python": z["candidate"]["python_peak_bytes"],
            "feature_sha256": z["feature_sha256"],
            "source_sha256": z["source_sha256"],
            "equal": z["equal"],
        }
    finally:
        w.close()


def run():
    dev = []
    coefs = {}
    for n, seed, batch in DEV:
        a = one("development_uniform", n, seed, batch, "incremental")
        b = one("development_uniform", n, seed, batch, "full")
        assert a["feature_sha256"] == b["feature_sha256"]
        dev.append(
            {
                "events": n,
                "seed": seed,
                "batch": batch,
                "scope": a["scope"],
                "incremental_ms": a["candidate_ms"],
                "full_ms": b["candidate_ms"],
            }
        )
    X = np.array([design(z["scope"]) for z in dev])
    # Fixed ridge penalty for non-intercept coefficients, predeclared, no heldout tuning.
    penalty = np.diag([0, 0.03, 0.03, 0.03, 0.03])
    for strategy in ("incremental", "full"):
        y = np.array([z[strategy + "_ms"] for z in dev])
        coefs[strategy] = np.linalg.solve(X.T @ X + penalty, X.T @ y).tolist()
    model = {
        "method": "ridge least squares, candidate build+write wall time, fixed lambda=.03",
        "coefficients": coefs,
        "features": [
            "intercept",
            "affected_features/10800",
            "accounts/120",
            "direct_keys/10800",
            "initial_events/100000",
        ],
        "training": dev,
        "static_threshold": 3000,
        "holdout_used": False,
    }
    Path("artifacts/planner-model.json").write_text(json.dumps(model, indent=2))
    cases = []
    for name, n, seed, batch in HOLD:
        # Rotate order deterministically to reduce systematic warmup bias.
        pol = ["incremental", "full", "static", "adaptive"]
        random.Random(seed).shuffle(pol)
        rec = {s: one(name, n, seed, batch, s, model if s == "adaptive" else None) for s in pol}
        assert (
            len({r["source_sha256"] for r in rec.values()}) == 1
            and len({r["feature_sha256"] for r in rec.values()}) == 1
        )
        cases.append(
            {
                "class": name,
                "events": n,
                "seed": seed,
                "batch": batch,
                "execution_order": pol,
                "strategies": rec,
            }
        )
    summary = {
        s: {
            "total_candidate_ms": round(sum(c["strategies"][s]["candidate_ms"] for c in cases), 3),
            "total_end_to_end_ms": round(sum(c["strategies"][s]["total_ms"] for c in cases), 3),
            "exact_matches": sum(c["strategies"][s]["equal"] for c in cases),
        }
        for s in ("incremental", "full", "static", "adaptive")
    }
    # No claimed significance: timing only one run per policy per held-out family; all raw data.
    report = {
        "label": "LOCAL SYNTHETIC, NOT WAREHOUSE PERFORMANCE",
        "calibration": dev,
        "model": model,
        "heldout": cases,
        "summary": summary,
        "limitations": "One run per strategy/family, timing noise, full oracle + hash common overhead. Full candidate uses prefix sums and batched writes independent of SQL window oracle.",
    }
    Path("artifacts/adaptive-benchmark.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    run()
