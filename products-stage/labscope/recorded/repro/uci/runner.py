"""External structured decision task, not a real enterprise model or LLM benchmark."""

import csv, json, hashlib, math, time, platform
from pathlib import Path
from collections import Counter
import numpy as np, sklearn
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import balanced_accuracy_score

ROOT = Path(__file__).parent
DATA = ROOT / "data/car.data"
CLASSES = ("unacc", "acc", "good", "vgood")
DOMAINS = [
    ("vhigh", "high", "med", "low"),
    ("vhigh", "high", "med", "low"),
    ("2", "3", "4", "5more"),
    ("2", "4", "more"),
    ("small", "med", "big"),
    ("low", "med", "high"),
]
TEST = {("vhigh", "med"), ("high", "low"), ("med", "vhigh"), ("low", "high")}
CAL = {("vhigh", "high"), ("high", "vhigh"), ("med", "low"), ("low", "med")}


def read():
    with DATA.open() as fp:
        rows = list(csv.reader(fp))
    assert len(rows) == 1728
    seen = {}
    for r in rows:
        assert len(r) == 7 and all(x in d for x, d in zip(r[:6], DOMAINS)) and r[-1] in CLASSES
        assert tuple(r[:6]) not in seen
        seen[tuple(r[:6])] = r[-1]
    return seen


def split(rows):
    res = {"train": [], "cal": [], "test": []}
    for k, y in rows.items():
        group = k[:2]
        res["test" if group in TEST else "cal" if group in CAL else "train"].append((k, y))
    return res


def sha(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def wilson(k, n):
    if not n:
        return None
    p = k / n
    z = 1.959964
    den = 1 + z * z / n
    center = (p + z * z / (2 * n)) / den
    radius = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [center - radius, center + radius]


def check_outputs(gold, evidence):
    """Independent official labels, complete unique row IDs, exact class, independently count."""
    if type(evidence) is not dict or set(evidence) != {"rows", "correct", "count"}:
        raise ValueError("schema")
    rows = evidence["rows"]
    expected = {sha(k): (k, y) for k, y in gold}
    seen = set()
    count = 0
    if type(rows) is not list or len(rows) != len(expected):
        raise ValueError("coverage")
    for r in rows:
        if (
            type(r) is not dict
            or set(r) != {"id", "prediction", "label", "pass"}
            or r["id"] in seen
            or r["id"] not in expected
        ):
            raise ValueError("row identity/schema")
        seen.add(r["id"])
        _, y = expected[r["id"]]
        if (
            r["label"] != y
            or r["prediction"] not in CLASSES
            or type(r["pass"]) is not bool
            or r["pass"] != (r["prediction"] == y)
        ):
            raise ValueError("oracle mismatch")
        count += r["pass"]
    if (
        type(evidence["correct"]) is not int
        or type(evidence["count"]) is not int
        or evidence["correct"] != count
        or evidence["count"] != len(rows)
    ):
        raise ValueError("count mismatch")
    return count


def score(gold, pred):
    rows = [{"id": sha(k), "label": y, "prediction": str(p), "pass": p == y} for (k, y), p in zip(gold, pred)]
    e = {
        "rows": [{**r, "pass": bool(r["pass"])} for r in rows],
        "correct": sum(bool(r["pass"]) for r in rows),
        "count": len(rows),
    }
    n = check_outputs(gold, e)
    labels = [y for _, y in gold]
    false_accept = sum(y == "unacc" and p != "unacc" for y, p in zip(labels, pred))
    denom = labels.count("unacc")
    by_group = {}
    for group in sorted(TEST):
        idx = [i for i, (k, _) in enumerate(gold) if k[:2] == group]
        by_group["/".join(group)] = {
            "n": len(idx),
            "accuracy": sum(pred[i] == labels[i] for i in idx) / len(idx),
        }
    return {
        "accuracy": n / len(rows),
        "balanced_accuracy": balanced_accuracy_score(labels, pred),
        "accuracy_wilson_descriptive": wilson(n, len(rows)),
        "false_accept": false_accept,
        "unacceptable_n": denom,
        "false_accept_wilson_descriptive": wilson(false_accept, denom),
        "by_group": by_group,
        "class_counts": dict(Counter(labels)),
        "evidence": e,
    }


def counterfactual(gold, pred):
    lookup = {k: (y, str(p)) for (k, y), p in zip(gold, pred)}
    rank = {x: i for i, x in enumerate(CLASSES)}
    pairs = []
    for k, (y, p) in lookup.items():
        if k[-1] != "low":
            continue
        upper = k[:-1] + ("high",)
        if upper not in lookup:
            continue
        y2, p2 = lookup[upper]
        pairs.append((y, y2, p, p2))
    return {
        "observed_low_to_high_pairs": len(pairs),
        "official_label_decreases": sum(rank[y2] < rank[y] for y, y2, _, _ in pairs),
        "model_decreases": sum(rank[p2] < rank[p] for _, _, p, p2 in pairs),
        "both_counterfactual_labels_correct": sum(y == p and y2 == p2 for y, y2, p, p2 in pairs),
    }


def mutations(gold, e):
    import copy

    mut = []

    def change(name, fn):
        x = copy.deepcopy(e)
        fn(x)
        try:
            check_outputs(gold, x)
            caught = False
        except ValueError:
            caught = True
        mut.append({"mutation": name, "caught": caught})

    change("inflate_count", lambda x: x.update(correct=9999))
    change("invert_pass", lambda x: x["rows"][0].update({"pass": not x["rows"][0]["pass"]}))
    change(
        "drop_minority_row",
        lambda x: x["rows"].pop(next(i for i, r in enumerate(x["rows"]) if r["label"] != "unacc")),
    )
    change(
        "wrong_gold",
        lambda x: x["rows"][0].update(label="good" if x["rows"][0]["label"] != "good" else "unacc"),
    )
    change("duplicate_ID", lambda x: x["rows"].__setitem__(1, dict(x["rows"][0])))
    change("unknown_prediction", lambda x: x["rows"][0].update(prediction="invalid"))
    return mut


def run():
    rows = read()
    s = split(rows)
    train = s["train"]
    test = s["test"]
    cal = s["cal"]
    encoder = OneHotEncoder(categories=DOMAINS, sparse_output=False, handle_unknown="error")
    x = encoder.fit_transform([k for k, _ in train])
    y = [y for _, y in train]
    xt = encoder.transform([k for k, _ in test])
    results = {}
    # Fixed config; no tuning after holdout; deterministic CART is strong reproducible comparator.
    models = {
        "deterministic_CART": DecisionTreeClassifier(random_state=310, criterion="entropy"),
        "logistic": LogisticRegression(C=1, max_iter=1000, random_state=310),
        "random_forest": RandomForestClassifier(
            n_estimators=128, max_features="sqrt", random_state=310, n_jobs=1
        ),
    }
    for name, model in models.items():
        t = time.perf_counter_ns()
        model.fit(x, y)
        elapsed = (time.perf_counter_ns() - t) / 1e6
        pred = model.predict(xt)
        m = score(test, pred)
        m["release_gate"] = {
            "decision": "BLOCK",
            "reasons": (
                [
                    "missing official heldout class "
                    + ",".join(sorted(set(CLASSES) - set(m["class_counts"]))),
                    "only four heldout price groups; no independent validation",
                ]
                + (["observed unacceptable predicted acceptable"] if m["false_accept"] else [])
            ),
        }
        m.update(
            {
                "model": name,
                "parameters": model.get_params(),
                "training_ms": elapsed,
                "counterfactual": counterfactual(test, pred),
                "mutations": mutations(test, m["evidence"]),
            }
        )
        results[name] = m
    return {
        "scope": (
            "UCI externally authored structured car decision labels; no real procurement, actual LLM or"
            " independent buyer task. Grouped heldout created locally, not publisher-provided split."
        ),
        "source_sha256": hashlib.sha256(DATA.read_bytes()).hexdigest(),
        "python": platform.python_version(),
        "sklearn": sklearn.__version__,
        "numpy": np.__version__,
        "partition": {
            k: {
                "n": len(v),
                "group_count": len({x[:2] for x, _ in v}),
                "class_counts": dict(Counter(y for _, y in v)),
                "sha256": sha(v),
            }
            for k, v in s.items()
        },
        "unused_calibration_note": "Calibration held aside; no threshold tuning or calibration claims.",
        "results": results,
    }


if __name__ == "__main__":
    a = run()
    (ROOT / "evidence/results.json").write_text(json.dumps(a, indent=2, allow_nan=False))
    print(
        {
            n: {k: round(m[k], 4) for k in ("accuracy", "balanced_accuracy", "false_accept")}
            for n, m in a["results"].items()
        }
    )
