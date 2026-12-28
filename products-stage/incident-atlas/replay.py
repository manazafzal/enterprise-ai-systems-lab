"""Bounded fixture-only route minimization preserving the observed exception signature."""

from atlas import analyze, digest
from workload import execute
from demo import CASES
from pathlib import Path
import hashlib


def signature(spans):
    return sorted(
        {
            (s["service"], s["operation"], s["error_kind"])
            for s in spans
            if s["status"] == "ERROR" and s["error_kind"] != "dependency"
        }
    )


def minimize(case_id):
    row = next((v for v in CASES if v[0] == case_id), None)
    if not row:
        raise ValueError("unknown fixture")
    _, _, mode, truth, routes, mask = row
    if not truth or mask or not isinstance(mode, str):
        return {
            "status": "REVIEW",
            "reason": "Only complete known single-injection fixture replay is supported",
        }
    original = execute(routes, mode)
    target = signature(original)
    if not target or analyze(original)["status"] != "HYPOTHESIS":
        return {"status": "REVIEW", "reason": "No complete reproducible single fault"}
    current = list(routes)
    trials = []
    # Greedy deletion with restart verifies 1-minimality under fixed order and signature predicate.
    while len(current) > 1:
        changed = False
        for i in range(len(current)):
            candidate = current[:i] + current[i + 1 :]
            spans = execute(candidate, mode)
            match = signature(spans) == target and analyze(spans)["status"] == "HYPOTHESIS"
            trials.append({"routes": candidate, "preserved": match})
            if match:
                current = candidate
                changed = True
                break
        if not changed:
            break
    final = execute(current, mode)
    repaired = execute(current, "healthy")
    verified = signature(final) == target and analyze(repaired)["status"] == "NO_ERROR_OBSERVED"
    if not verified:
        return {"status": "REVIEW", "reason": "Replay verification failed"}
    return {
        "status": "REPRODUCED_LOCAL_FIXTURE",
        "scope": (
            "Known authored fixture configuration, not inferred production cause; no external calls."
            " One-minimal under route deletion, not globally minimal program."
        ),
        "case_id": case_id,
        "fixture_mode": mode,
        "original_routes": routes,
        "minimal_routes": current,
        "original_spans": len(original),
        "minimal_spans": len(final),
        "signature": target,
        "trials": trials,
        "repaired_status": analyze(repaired)["status"],
        "minimal_trace_digest": analyze(final)["trace_digest"],
        "source_sha256": {
            f: hashlib.sha256((Path(__file__).parent / f).read_bytes()).hexdigest()
            for f in ["workload.py", "atlas.py", "replay.py"]
        },
        "minimal_spans_evidence": final,
        "baseline_note": (
            "Strong failing-leaf benchmark still tied 6/6; this packet is reproducibility, not improved"
            " localization."
        ),
    }
