"""Strict local normalized trace ingest and explainable graph scoring."""

import json, re, hashlib
from collections import Counter, defaultdict

KEYS = {
    "trace_id",
    "span_id",
    "parent_id",
    "service",
    "operation",
    "start_tick",
    "end_tick",
    "status",
    "error_kind",
}
MAX_SPANS = 10000


class IntegrityError(ValueError):
    pass


def digest(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def ident(v, pattern):
    return isinstance(v, str) and re.fullmatch(pattern, v) is not None


def load(spans):
    if not isinstance(spans, list) or not 0 < len(spans) <= MAX_SPANS:
        raise ValueError("span count outside 1..10000")
    store = {}
    for row in spans:
        if not isinstance(row, dict) or set(row) != KEYS:
            raise ValueError("fixed span schema required")
        r = dict(row)
        tid, sid, pid = r["trace_id"], r["span_id"], r["parent_id"]
        if (
            not ident(tid, r"[0-9a-f]{32}")
            or not ident(sid, r"[0-9a-f]{16}")
            or (pid is not None and not ident(pid, r"[0-9a-f]{16}"))
        ):
            raise ValueError("invalid trace identifier")
        if not all(ident(r[k], r"[a-zA-Z0-9_-]{1,64}") for k in ("service", "operation")):
            raise ValueError("invalid service or operation")
        if (
            any(
                type(r[k]) is not int or r[k] < 0 or r[k] > 10**12
                for k in ("start_tick", "end_tick")
            )
            or r["end_tick"] <= r["start_tick"]
        ):
            raise IntegrityError("invalid logical time")
        if (
            r["status"] not in ("OK", "ERROR")
            or (r["status"] == "OK" and r["error_kind"] is not None)
            or (r["status"] == "ERROR" and not ident(r["error_kind"], r"[a-zA-Z_]{1,64}"))
        ):
            raise ValueError("invalid status")
        key = (tid, sid)
        if key in store and store[key] != r:
            raise IntegrityError("conflicting duplicate span")
        store[key] = r
    traces = defaultdict(list)
    missing = []
    for r in store.values():
        traces[r["trace_id"]].append(r)
        pid = r["parent_id"]
        if pid is not None:
            p = store.get((r["trace_id"], pid))
            if p is None:
                missing.append([r["trace_id"], r["span_id"]])
            elif not p["start_tick"] < r["start_tick"] < r["end_tick"] < p["end_tick"]:
                raise IntegrityError("invalid parent temporal nesting or cycle")
    if any(sum(r["parent_id"] is None for r in group) > 1 for group in traces.values()):
        raise IntegrityError("multiple roots")
    rootless = [t for t, group in traces.items() if not any(r["parent_id"] is None for r in group)]
    return store, traces, missing, rootless


def analyze(spans, normal=None):
    try:
        store, traces, missing, rootless = load(spans)
        normal = normal or []
        nstore, ntraces, nmissing, nrootless = load(normal) if normal else ({}, {}, [], [])
    except IntegrityError as e:
        return {
            "timeline": [],
            "status": "INSUFFICIENT_OR_AMBIGUOUS",
            "selected": None,
            "baseline_top": None,
            "leaf_baseline_top": None,
            "unresolved_dependency_errors": [],
            "span_count": 0,
            "trace_count": 0,
            "missing_parents": [],
            "rootless_traces": [],
            "nodes": [],
            "edges": [],
            "hypotheses": [],
            "visibility_issues": [str(e)],
            "trace_digest": digest(spans),
        }
    issues = []
    if missing:
        issues.append("missing_parent")
    if rootless:
        issues.append("rootless_trace")
    if len(spans) != len(store):
        issues.append("duplicate_span")
    if nmissing or nrootless or len(normal) != len(nstore):
        issues.append("incomplete_reference")

    edges = defaultdict(lambda: {"calls": 0, "errors": 0, "first_tick": 10**12, "last_tick": 0})
    first_error = {}
    totals = Counter()
    errors = Counter()
    local = Counter()
    affected = defaultdict(set)
    propagated = Counter()
    times = defaultdict(list)
    evidence = defaultdict(list)
    # local error witness, not fault label; dependency propagated errors separate.
    for r in store.values():
        s = r["service"]
        totals[s] += 1
        if r["parent_id"]:
            p = store.get((r["trace_id"], r["parent_id"]))
            if p and p["service"] != s:
                e = edges[(p["service"], s)]
                e["calls"] += 1
                e["errors"] += r["status"] == "ERROR"
                e["first_tick"] = min(e["first_tick"], r["start_tick"])
                e["last_tick"] = max(e["last_tick"], r["end_tick"])
        if r["status"] == "ERROR":
            errors[s] += 1
            first_error[s] = min(first_error.get(s, 10**12), r["start_tick"])
            if r["error_kind"] == "dependency":
                propagated[s] += 1
            else:
                local[s] += 1
                affected[s].add(r["trace_id"])
                times[s].append(r["start_tick"])
                evidence[s].append(
                    {
                        "trace_id": r["trace_id"],
                        "span_id": r["span_id"],
                        "error_kind": r["error_kind"],
                        "tick": r["start_tick"],
                    }
                )
    ref = Counter()
    if normal:
        for r in nstore.values():
            if r["status"] == "ERROR" and r["error_kind"] != "dependency":
                ref[r["service"]] += 1
    hypotheses = []
    for s in errors:
        # Evidence-driven heuristic: favor independent local errors and affected distinct traces.
        # No ground truth or service-name weights. Reference presence weakens novelty evidence.
        score = 4 * local[s] + 2 * len(affected[s]) - propagated[s] - min(local[s], ref[s])
        hypotheses.append(
            {
                "service": s,
                "score": score,
                "local_errors": local[s],
                "propagated_errors": propagated[s],
                "affected_traces": len(affected[s]),
                "reference_local_errors": ref[s],
                "first_local_tick": min(times[s]) if times[s] else None,
                "witnesses": evidence[s][:25],
            }
        )
    hypotheses.sort(
        key=lambda x: (
            -x["score"],
            x["first_local_tick"] if x["first_local_tick"] is not None else 10**12,
            x["service"],
        )
    )
    baseline = sorted(errors, key=lambda s: (-errors[s], first_error[s], s))
    child_errors = {
        (r["trace_id"], r["parent_id"])
        for r in store.values()
        if r["status"] == "ERROR" and r["parent_id"]
    }
    unresolved = [
        {"trace_id": r["trace_id"], "span_id": r["span_id"], "service": r["service"]}
        for r in store.values()
        if r["error_kind"] == "dependency" and (r["trace_id"], r["span_id"]) not in child_errors
    ]
    leaf = [
        r
        for r in store.values()
        if r["status"] == "ERROR" and (r["trace_id"], r["span_id"]) not in child_errors
    ]
    leaf_counts = Counter(r["service"] for r in leaf)
    leaf_rank = sorted(leaf_counts, key=lambda s: (-leaf_counts[s], s))
    leading = hypotheses[0] if hypotheses else None
    tied = leading and len(hypotheses) > 1 and leading["score"] == hypotheses[1]["score"]
    if issues or unresolved:
        status = "INSUFFICIENT_OR_AMBIGUOUS"
        selected = None
    elif not errors:
        status = "NO_ERROR_OBSERVED"
        selected = None
    elif not leading["local_errors"] or tied:
        status = "INSUFFICIENT_OR_AMBIGUOUS"
        selected = None
    else:
        status = "HYPOTHESIS"
        selected = leading["service"]
    timeline = []
    for tid, group in sorted(traces.items(), key=lambda x: min(r["start_tick"] for r in x[1])):
        root = next((r for r in group if r["parent_id"] is None), None)
        timeline.append(
            {
                "trace_id": tid,
                "start_tick": min(r["start_tick"] for r in group),
                "end_tick": max(r["end_tick"] for r in group),
                "route": root["operation"] if root else None,
                "status": root["status"] if root else "UNKNOWN",
                "local_error_services": sorted(
                    {
                        r["service"]
                        for r in group
                        if r["status"] == "ERROR" and r["error_kind"] != "dependency"
                    }
                ),
            }
        )
    return {
        "visibility_issues": issues,
        "coverage_note": "Structural completeness only; absent unobserved spans cannot be proven complete without a trusted collection manifest.",
        "timeline": timeline,
        "status": status,
        "selected": selected,
        "baseline_top": baseline[0] if baseline else None,
        "leaf_baseline_top": leaf_rank[0] if leaf_rank else None,
        "unresolved_dependency_errors": unresolved,
        "span_count": len(store),
        "trace_count": len(traces),
        "missing_parents": missing,
        "rootless_traces": rootless,
        "nodes": [{"service": s, "calls": totals[s], "errors": errors[s]} for s in sorted(totals)],
        "edges": [{"caller": a, "callee": b, **v} for (a, b), v in sorted(edges.items())],
        "hypotheses": hypotheses,
        "trace_digest": digest(sorted(store.values(), key=lambda x: (x["trace_id"], x["span_id"]))),
    }
