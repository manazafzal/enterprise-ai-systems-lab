"""Deterministic scenario seeds; wall time/memory measured, not model estimates."""

from engine import *


def run(n=100000):
    w = Warehouse(n=n, seed=812)
    records = []
    start = w.snapshot(0)
    for name in SCENARIOS:
        c, sv = scenario(name, w)
        t = time.perf_counter()
        r = w.apply(c, sv)
        r["scenario"] = name
        r["end_to_end_ms_including_hash_and_oracle"] = round((time.perf_counter() - t) * 1e3, 3)
        records.append(r)
    # Hold out all tested event IDs/seed from estimator training; recommend only never execute.
    # Estimate number of affected features as fixed feature-cost proxy. Fit affine OLS on separate calibration.
    calibration = Warehouse(n=n, seed=19)
    calibration_rows = []
    rng = random.Random(101)
    for batch in [1, 2, 4, 8, 16, 32, 64, 120]:
        ids = rng.sample(range(n), batch)
        z = calibration.apply(
            [
                dict(
                    op='update',
                    id=e,
                    account=rng.randrange(ACCOUNTS),
                    day=rng.randrange(DAYS),
                    amount_cents=100,
                )
                for e in ids
            ]
        )
        x = z['incremental']['impacted_features']
        y = z['incremental']['wall_ms']
        calibration_rows.append((x, y))
    mx = statistics.mean(x for x, y in calibration_rows)
    my = statistics.mean(y for x, y in calibration_rows)
    den = sum((x - mx) ** 2 for x, y in calibration_rows)
    slope = sum((x - mx) * (y - my) for x, y in calibration_rows) / den if den else 0
    intercept = my - slope * mx
    # Held-out mixed updates; no overlap of generated dataset seed. Runtime timing noise is acknowledged.
    held = []
    rng = random.Random(7421)
    for batch in [3, 10, 24, 48, 96]:
        ids = rng.sample(range(n), batch)
        z = w.apply(
            [
                dict(
                    op='update',
                    id=e,
                    account=rng.randrange(ACCOUNTS),
                    day=rng.randrange(DAYS),
                    value_minor=525,
                )
                for e in ids
                if w.get_event(e)
            ]
        )
        x = z['incremental']['impacted_features']
        y = z['incremental']['wall_ms']
        pred = max(0, intercept + slope * x)
        base = my
        held.append(
            {
                "batch": batch,
                "affected": x,
                "actual_ms": y,
                "estimate_ms": round(pred, 3),
                "constant_baseline_ms": round(base, 3),
                "equal": z['equal'],
            }
        )
    mae = lambda k: round(statistics.mean(abs(z[k] - z["actual_ms"]) for z in held), 3)
    report = {
        "label": "SYNTHETIC LOCAL RESEARCH, NOT PRODUCTION WAREHOUSE",
        "events_initial": n,
        "seed": 812,
        "scenarios": records,
        "before_snapshot_unchanged": start == w.snapshot(0),
        "estimator": {
            "method": "one-dimensional least-squares regression solely for planning display; never controls correctness",
            "training_dataset_seed": 19,
            "heldout_dataset_seed": 812,
            "calibration": calibration_rows,
            "slope": slope,
            "intercept": intercept,
            "heldout": held,
            "learned_mae_ms": mae('estimate_ms'),
            "constant_mae_ms": mae('constant_baseline_ms'),
        },
        "limits": {
            "days": DAYS,
            "accounts": ACCOUNTS,
            "max_events": MAX_EVENTS,
            "max_changes": MAX_CHANGES,
        },
    }
    w.close()
    calibration.close()
    return report


if __name__ == '__main__':
    Path('artifacts/benchmark.json').write_text(json.dumps(run(), indent=2))
