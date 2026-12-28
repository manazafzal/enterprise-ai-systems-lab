"""Invented event records, not real customer/verbatim conversations."""

from datetime import datetime, timezone, timedelta
from copy import deepcopy
from engine import KINDS

T = datetime(2026, 12, 1, tzinfo=timezone.utc)


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


POLICY = {
    "version": "fixture-v2",
    "effective_from": "2026-11-01T00:00:00Z",
    "effective_until": "2027-01-01T00:00:00Z",
    "resolution_window_hours": 48,
    "window_basis": "latest_material_ai_answer",
    "handoff_procedure": "billing-review",
    "handoff_queue": "finance-team",
}


def case(name, seq, expected, split="holdout", hours=72, policy=None):
    events = []
    for i, entry in enumerate(seq):
        k, minutes, *rest = entry
        attrs = deepcopy(rest[0]) if rest else {}
        events.append(
            {
                "id": f"e{i}",
                "at": iso(T + timedelta(minutes=minutes)),
                "kind": k,
                "actor": KINDS[k],
                "source": attrs.pop("source", f"{KINDS[k]}-fixture"),
                "procedure": None,
                "queue": None,
                "ref": None,
                **attrs,
            }
        )
    c = {
        "id": name,
        "conversation_id": "case-" + name,
        "as_of": iso(T + timedelta(hours=hours)),
        "coverage_through": iso(T + timedelta(hours=hours)),
        "policy": deepcopy(policy or POLICY),
        "events": events,
    }
    return {"id": name, "split": split, "expected": expected, "case": c}


def rows():
    o = ("opened", 0)
    a = ("ai_answer", 1)
    cl = ("crm_closed", 5)
    p = ("procedure_completed", 2, {"procedure": "billing-review"})
    r = ("handoff_routed", 3, {"queue": "finance-team", "ref": "e2"})
    h = ("human_accepted", 4, {"queue": "finance-team", "ref": "e3"})
    return [
        case("dev-confirm", [o, a, ("customer_confirmed", 2), cl], "CUSTOMER_CONFIRMED", "development"),
        case("dev-assumed", [o, a, cl], "ASSUMED_NO_FURTHER_HELP", "development"),
        case("dev-handoff", [o, a, p, r, h, cl], "CONFIGURED_HANDOFF", "development"),
        case(
            "confirm-late",
            [o, a, ("followup", 2), ("ai_answer", 3), ("customer_confirmed", 4), cl],
            "CUSTOMER_CONFIRMED",
        ),
        case("silence", [o, a, cl], "ASSUMED_NO_FURTHER_HELP"),
        case("window-open", [o, a, cl], "PENDING_WINDOW", hours=12),
        case("followup-after-close", [o, a, cl, ("followup", 60)], "UNRESOLVED"),
        case(
            "reopen-after-confirm", [o, a, ("customer_confirmed", 2), cl, ("crm_reopened", 60)], "UNRESOLVED"
        ),
        case("clarification-only", [o, ("clarification", 1), cl], "UNRESOLVED"),
        case("configured", [o, a, p, r, h, cl], "CONFIGURED_HANDOFF"),
        case("handoff-missing", [o, a, p, r, cl], "INSUFFICIENT_EVIDENCE"),
        case(
            "wrong-queue",
            [
                o,
                a,
                p,
                ("handoff_routed", 3, {"queue": "other-team", "ref": "e2"}),
                ("human_accepted", 4, {"queue": "other-team", "ref": "e3"}),
                cl,
            ],
            "INSUFFICIENT_EVIDENCE",
        ),
        case("human-escalation", [o, a, ("human_requested", 2), r, h, cl], "ESCALATED_TO_HUMAN"),
        case(
            "human-resolved",
            [o, a, ("human_requested", 2), r, h, ("human_resolved", 6), ("crm_closed", 7)],
            "HUMAN_REPORTED_RESOLVED",
        ),
        case("human-claim-unlinked", [o, a, ("human_resolved", 2), cl], "INSUFFICIENT_EVIDENCE"),
        case(
            "policy-expired",
            [o, a, cl],
            "INSUFFICIENT_EVIDENCE",
            policy={**POLICY, "effective_until": "2026-12-01T00:00:00Z"},
        ),
        case(
            "procedure-failure",
            [o, a, ("procedure_failed", 2, {"procedure": "billing-review"}), cl],
            "UNRESOLVED",
        ),
        case("ambiguous-order", [o, a, ("followup", 1), cl], "INSUFFICIENT_EVIDENCE"),
        case(
            "missing-trigger",
            [
                o,
                a,
                ("handoff_routed", 3, {"queue": "finance-team", "ref": "missing"}),
                ("human_accepted", 4, {"queue": "finance-team", "ref": "e2"}),
                cl,
            ],
            "INSUFFICIENT_EVIDENCE",
        ),
        case(
            "duplicate-accept",
            [o, a, p, r, h, ("human_accepted", 6, {"queue": "finance-team", "ref": "e3"}), cl],
            "INSUFFICIENT_EVIDENCE",
        ),
        case(
            "audit-late-reply",
            [o, a, ("followup", 2870), ("ai_answer", 2880)],
            "PENDING_WINDOW",
            "audit-regression",
            hours=49,
        ),
        case(
            "audit-latest-boundary",
            [o, a, ("followup", 2870), ("ai_answer", 2880)],
            "ASSUMED_NO_FURTHER_HELP",
            "audit-regression",
            hours=96,
        ),
        case("audit-route-missing", [o, a, p, cl], "INSUFFICIENT_EVIDENCE", "audit-regression"),
        case("audit-after-handoff", [o, a, p, r, h, cl, ("followup", 60)], "UNRESOLVED", "audit-regression"),
    ]
