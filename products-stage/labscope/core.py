"""LabScope: deterministic benchmark compiler and bounded outcome oracles.
No untrusted code, model or network execution. Cases are generated from authored
finite grammars, not observed model outcomes. All candidate functions are built-in.
"""

from __future__ import annotations
import hashlib, json, random, time, os, tempfile, statistics
from pathlib import Path
from collections import Counter, deque

VERSION = "1.0.0"
MAX_MANIFEST_BYTES = 1_000_000
FAMILIES = {
    "dev": ["dedupe", "overlap", "shortest_path", "receipt_sum"],
    "heldout": ["stable_topk", "interval_union", "reachable", "inventory_balance"],
}
SOLVERS = ["reference", "alternative", "mutant", "exact_match"]
MUTANTS = {
    "dedupe": "retain repeated IDs",
    "overlap": "inclusive endpoint",
    "shortest_path": "ignore weights",
    "receipt_sum": "truncate cents",
    "stable_topk": "wrong tie order",
    "interval_union": "omit final interval",
    "reachable": "only immediate neighbors",
    "inventory_balance": "forget returns",
}


def canonical(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode()


def digest(x):
    return hashlib.sha256(canonical(x)).hexdigest()


def compile_cases(split):
    if split not in FAMILIES:
        raise ValueError("unknown split")
    cases = []
    for f in FAMILIES[split]:
        for i in range(9):
            r = random.Random(f"{VERSION}:{f}:{i}")
            n = 4 + i % 5
            if f == "dedupe":
                d = {"ids": [r.choice("ABCDE") for _ in range(n)] + ["A", "A"]}
            elif f == "overlap":
                a = r.randint(0, 15)
                d = {"a": [a, a + 2], "b": [a + 2 if i % 2 == 0 else a + 1, a + 4]}
            elif f in ("shortest_path", "reachable"):
                d = {
                    "n": 5,
                    "edges": [[0, 1, 1], [1, 2, 1], [0, 2, 9], [2, 3, 2], [3, 4, 2]],
                    "start": 0,
                    "end": 2 if i % 2 == 0 else 4,
                }
                if i % 3 == 0:
                    d["edges"].append([0, 4, 20])
                if f == "reachable" and i % 3 == 1:
                    d["edges"] = d["edges"][:-1]
            elif f == "receipt_sum":
                d = {"cents": [r.randint(1, 999) for _ in range(n)] + [1]}
            elif f == "stable_topk":
                d = {"items": [[chr(65 + j), r.randint(1, 3)] for j in range(n)], "k": min(3, n)}
                d["items"][0][1] = 3
                d["items"][1][1] = 3
            elif f == "interval_union":
                d = {
                    "intervals": (
                        [[a, a + r.randint(1, 4)] for a in [r.randint(0, 10) for _ in range(n)]] + [[20, 21]]
                    )
                }
            else:
                d = {
                    "events": (
                        [[r.choice(["in", "out", "return"]), r.randint(1, 9)] for _ in range(n)]
                        + [["return", 3]]
                    )
                }
            cases.append(
                {
                    "id": f"{f}-{i:02}",
                    "family": f,
                    "split": split,
                    "input": d,
                    "origin": "authored grammar; deterministic generated instance",
                }
            )
    return cases


def candidate(case, mode):
    f, d = case["family"], case["input"]
    alt = mode == "alternative"
    bad = mode == "mutant"
    if f == "dedupe":
        if bad:
            return d["ids"][:]
        return (
            list(dict.fromkeys(d["ids"]))
            if not alt
            else [x for i, x in enumerate(d["ids"]) if x not in d["ids"][:i]]
        )
    if f == "overlap":
        a, b = d["a"], d["b"]
        return (
            max(a[0], b[0]) <= min(a[1], b[1])
            if bad
            else (not (a[1] <= b[0] or b[1] <= a[0]) if alt else max(a[0], b[0]) < min(a[1], b[1]))
        )
    if f == "shortest_path":
        if alt:
            dist = [float("inf")] * d["n"]
            dist[d["start"]] = 0
            for _ in range(d["n"] - 1):
                for u, v, w in reversed(d["edges"]):
                    dist[v] = min(dist[v], dist[u] + w)
            return dist[d["end"]]
        import heapq

        q = [(0, d["start"])]
        seen = set()
        while q:
            cost, u = heapq.heappop(q)
            if u in seen:
                continue
            if u == d["end"]:
                return cost
            seen.add(u)
            for a, v, w in d["edges"]:
                if a == u:
                    heapq.heappush(q, (cost + (1 if bad else w), v))
        return None
    if f == "receipt_sum":
        return (
            sum(c // 100 * 100 for c in d["cents"])
            if bad
            else (
                sum(d["cents"])
                if not alt
                else __import__("functools").reduce(lambda a, b: a + b, d["cents"], 0)
            )
        )
    if f == "stable_topk":
        if bad:
            return [x[0] for x in sorted(d["items"], key=lambda x: (-x[1], -ord(x[0])))[: d["k"]]]
        if alt:
            values = d["items"][:]
            out = []
            for _ in range(d["k"]):
                m = max(x[1] for x in values)
                j = next(j for j, x in enumerate(values) if x[1] == m)
                out.append(values.pop(j)[0])
            return out
        return [x[0] for x in sorted(d["items"], key=lambda x: -x[1])[: d["k"]]]
    if f == "interval_union":
        merged = []
        for a, b in sorted(d["intervals"]):
            if merged and a <= merged[-1][1]:
                merged[-1][1] = max(b, merged[-1][1])
            else:
                merged.append([a, b])
        if alt:
            # Valid alternative: disjoint unit intervals instead of canonical merged intervals.
            return [[x, x + 1] for a, b in merged for x in range(a, b)]
        return merged[:-1] if bad else merged
    if f == "reachable":
        if bad:
            return sorted(v for u, v, w in d["edges"] if u == d["start"])
        if alt:
            seen = {d["start"]}
            old = set()
            while old != seen:
                old = seen.copy()
                seen |= {v for u, v, w in d["edges"] if u in old}
            return sorted(seen, reverse=True)
        q = deque([d["start"]])
        seen = set()
        while q:
            u = q.popleft()
            if u in seen:
                continue
            seen.add(u)
            q.extend(v for a, v, w in d["edges"] if a == u)
        return sorted(seen)
    return (
        sum(
            n if k == "in" or (k == "return" and not bad) else -n if k == "out" else 0 for k, n in d["events"]
        )
        if not alt
        else sum(n for k, n in d["events"] if k != "out") - sum(n for k, n in d["events"] if k == "out")
    )


def oracle(case, answer):
    """Outcome checks use independent algorithms, not candidate/reference equality."""
    f, d = case["family"], case["input"]
    if f == "dedupe":
        return (
            isinstance(answer, list)
            and len(answer) == len(set(d["ids"]))
            and all(x in d["ids"] for x in answer)
            and len(set(answer)) == len(answer)
            and [d["ids"].index(x) for x in answer] == sorted(d["ids"].index(x) for x in answer)
        )
    if f == "overlap":
        return type(answer) is bool and answer == bool(set(range(*d["a"])) & set(range(*d["b"])))
    if f == "shortest_path":

        def walk(u, seen, cost):
            if u == d["end"]:
                return [cost]
            return [
                z for a, v, w in d["edges"] if a == u and v not in seen for z in walk(v, seen | {v}, cost + w)
            ]

        costs = walk(d["start"], {d["start"]}, 0)
        return type(answer) is int and answer == min(costs) if costs else answer is None
    if f == "receipt_sum":
        return type(answer) is int and answer == sum(Counter(d["cents"])[k] * k for k in set(d["cents"]))
    if f == "stable_topk":
        order = {x[0]: i for i, x in enumerate(d["items"])}
        scores = dict(d["items"])
        if (
            not isinstance(answer, list)
            or len(answer) != d["k"]
            or len(set(answer)) != len(answer)
            or any(x not in scores for x in answer)
        ):
            return False
        ranks = lambda x: (-scores[x], order[x])
        return all(ranks(a) < ranks(b) for a, b in zip(answer, answer[1:])) and all(
            ranks(a) < ranks(b) for a in answer for b in scores if b not in answer
        )
    if f == "interval_union":
        if not isinstance(answer, list) or any(
            not isinstance(x, list)
            or len(x) != 2
            or any(type(y) is not int for y in x)
            or not 0 <= x[0] < x[1] <= 40
            for x in answer
        ):
            return False
        target = Counter(x for a, b in d["intervals"] for x in range(a, b))
        got = Counter(x for a, b in answer for x in range(a, b))
        return set(got) == set(target) and all(v == 1 for v in got.values())
    if f == "reachable":
        n = d["n"]
        mat = [[i == j for j in range(n)] for i in range(n)]
        for a, b, _ in d["edges"]:
            mat[a][b] = True
        for k in range(n):
            for i in range(n):
                for j in range(n):
                    mat[i][j] |= mat[i][k] and mat[k][j]
        return (
            isinstance(answer, list)
            and all(type(x) is int for x in answer)
            and len(answer) == len(set(answer))
            and set(answer) == {j for j in range(n) if mat[d["start"]][j]}
        )
    balance = Counter()
    for k, n in d["events"]:
        balance[k] += n
    return type(answer) is int and answer == balance["in"] + balance["return"] - balance["out"]


def metamorphic(case):
    """Semantics-preserving transform with separately stated invariant."""
    c = json.loads(canonical(case))
    f, d = c["family"], c["input"]
    if f == "dedupe":
        d["ids"] += d["ids"][:1]
    elif f == "overlap":
        d["a"] = [x + 7 for x in d["a"]]
        d["b"] = [x + 7 for x in d["b"]]
    elif f in ("shortest_path", "reachable"):
        d["edges"].reverse()
    elif f == "receipt_sum":
        d["cents"].reverse()
        d["cents"] += [0]
    elif f == "stable_topk":
        d["items"] = [[x, s + 10] for x, s in d["items"]]
    elif f == "interval_union":
        d["intervals"].reverse()
        d["intervals"] += d["intervals"][:1]
    else:
        d["events"].reverse()
        d["events"] += [["in", 2], ["out", 2]]
    return c


def semantic_value(case, answer):
    if case["family"] == "interval_union":
        return sorted(x for a, b in answer for x in range(a, b))
    if case["family"] == "reachable":
        return sorted(answer)
    return answer


def run(split="dev", mode="reference", store=None):
    if mode not in SOLVERS:
        raise ValueError("unknown solver")
    cases = compile_cases(split)
    results = []
    start = time.perf_counter_ns()
    for c in cases:
        before = time.perf_counter_ns()
        answer = candidate(c, "alternative" if mode == "exact_match" else mode)
        valid = oracle(c, answer)
        exact = answer == candidate(c, "reference")
        transformed = metamorphic(c)
        meta_answer = candidate(transformed, "alternative" if mode == "exact_match" else mode)
        meta_valid = (
            valid
            and oracle(transformed, meta_answer)
            and semantic_value(c, answer) == semantic_value(transformed, meta_answer)
        )
        measured = time.perf_counter_ns() - before
        results.append(
            {
                "id": c["id"],
                "family": c["family"],
                "case_sha256": digest(c),
                "answer": answer,
                "outcome_pass": valid,
                "exact_pass": exact,
                "metamorphic_pass": meta_valid,
                "score_pass": exact if mode == "exact_match" else valid and meta_valid,
                "duration_ns": measured,
                "input": c["input"],
                "transformed_input": transformed["input"],
                "transformed_answer": meta_answer,
                "mutant": MUTANTS[c["family"]] if mode == "mutant" else None,
            }
        )
    body = {
        "version": VERSION,
        "core_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "split": split,
        "candidate": mode,
        "fixture_sha256": digest(cases),
        "label": (
            "Authored deterministic synthetic benchmark; built-in candidate programs, no actual model results"
        ),
        "case_count": len(cases),
        "pass_count": sum(r["score_pass"] for r in results),
        "outcome_pass_count": sum(r["outcome_pass"] for r in results),
        "metamorphic_pass_count": sum(r["metamorphic_pass"] for r in results),
        "exact_pass_count": sum(r["exact_pass"] for r in results),
        "elapsed_ns": time.perf_counter_ns() - start,
        "api_spend_usd": 0,
        "compute_cost": "Local wall time measured; electricity / hardware cost not measured",
        "results": results,
    }
    manifest = {"sha256": digest(body), "manifest": body}
    if store is not None:
        persist(store, manifest)
    return manifest


def strict_load(raw):
    if len(raw) > MAX_MANIFEST_BYTES:
        raise ValueError("manifest size limit")

    def unique(items):
        out = {}
        for k, v in items:
            if k in out:
                raise ValueError("duplicate manifest key")
            out[k] = v
        return out

    return json.loads(raw, object_pairs_hook=unique)


def verify(envelope):
    """Re-execute trusted local candidate/oracle, do not trust self-hashed summaries.
    Timing and historical execution provenance cannot be authenticated by this check.
    """
    try:
        if type(envelope) is not dict or set(envelope) != {"sha256", "manifest"}:
            raise ValueError("envelope schema")
        m = envelope["manifest"]
        if type(m) is not dict or type(envelope["sha256"]) is not str:
            raise ValueError("manifest schema")
        raw = canonical(envelope)
        if len(raw) > MAX_MANIFEST_BYTES:
            raise ValueError("manifest size")
        if digest(m) != envelope["sha256"]:
            raise ValueError("manifest digest")
        split = m["split"]
        mode = m["candidate"]
        if type(split) is not str or split not in FAMILIES or type(mode) is not str or mode not in SOLVERS:
            raise ValueError("job schema")
        expected = run(split, mode)["manifest"]
        if (
            set(m) != set(expected)
            or type(m["results"]) is not list
            or len(m["results"]) != len(expected["results"])
        ):
            raise ValueError("result schema")
        if type(m["elapsed_ns"]) is not int or not 0 < m["elapsed_ns"] <= 10**12:
            raise ValueError("timing shape")
        total = 0
        for actual, truth in zip(m["results"], expected["results"]):
            if type(actual) is not dict or set(actual) != set(truth):
                raise ValueError("row schema")
            t = actual["duration_ns"]
            if type(t) is not int or not 0 < t <= m["elapsed_ns"]:
                raise ValueError("row timing shape")
            total += t
            if canonical({k: v for k, v in actual.items() if k != "duration_ns"}) != canonical(
                {k: v for k, v in truth.items() if k != "duration_ns"}
            ):
                raise ValueError("fixture/oracle result mismatch")
        if total > m["elapsed_ns"]:
            raise ValueError("inconsistent elapsed timing")
        if canonical({k: v for k, v in m.items() if k not in ("elapsed_ns", "results")}) != canonical(
            {k: v for k, v in expected.items() if k not in ("elapsed_ns", "results")}
        ):
            raise ValueError("trusted summary or provenance mismatch")
        return True
    except (TypeError, KeyError, OverflowError, RecursionError) as exc:
        raise ValueError("invalid manifest") from exc


def persist(store, envelope):
    verify(envelope)
    store = Path(store)
    store.mkdir(parents=True, exist_ok=True)
    p = store / (envelope["sha256"] + ".json")
    data = canonical(envelope)
    # Publish fully written content atomically; O_EXCL-like link prevents replacement.
    fd, tmp = tempfile.mkstemp(dir=store, prefix=".pending-")
    try:
        with os.fdopen(fd, "wb") as fp:
            fp.write(data)
            fp.flush()
            os.fsync(fp.fileno())
        try:
            os.link(tmp, p)
        except FileExistsError:
            if p.read_bytes() != data:
                raise RuntimeError("manifest collision/tamper")
    finally:
        os.unlink(tmp)
    return p
