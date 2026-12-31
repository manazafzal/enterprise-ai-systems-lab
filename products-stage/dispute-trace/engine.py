"""Read-only customer-support event reconciliation. Own synthetic policy, no billing decisions."""

import hashlib, json, re
from datetime import datetime, timezone, timedelta

KINDS = {
    "opened": "customer",
    "ai_answer": "assistant",
    "clarification": "assistant",
    "customer_confirmed": "customer",
    "followup": "customer",
    "human_requested": "customer",
    "procedure_completed": "assistant",
    "procedure_failed": "assistant",
    "handoff_routed": "router",
    "human_accepted": "human",
    "human_resolved": "human",
    "crm_closed": "crm",
    "crm_reopened": "crm",
}
EVENT_KEYS = {"id", "at", "kind", "actor", "source", "procedure", "queue", "ref"}
CASE_KEYS = {"id", "conversation_id", "as_of", "coverage_through", "policy", "events"}
POLICY_KEYS = {
    "version",
    "effective_from",
    "effective_until",
    "resolution_window_hours",
    "window_basis",
    "handoff_procedure",
    "handoff_queue",
}


def hash_(x):
    return hashlib.sha256(
        json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()
    ).hexdigest()


def token(x):
    return type(x) is str and re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", x) is not None


def time_(x):
    if not isinstance(x, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", x):
        raise ValueError("UTC timestamp required")
    return datetime.strptime(x, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def exact(x, k):
    return type(x) is dict and set(x) == k


def parse(case):
    if not exact(case, CASE_KEYS) or not token(case["id"]) or not token(case["conversation_id"]):
        raise ValueError("case schema")
    p = case["policy"]
    if (
        not exact(p, POLICY_KEYS)
        or not token(p["version"])
        or not token(p["handoff_procedure"])
        or not token(p["handoff_queue"])
        or type(p["resolution_window_hours"]) is not int
        or not 1 <= p["resolution_window_hours"] <= 168
        or p["window_basis"] != "latest_material_ai_answer"
    ):
        raise ValueError("policy schema")
    asof, through = time_(case["as_of"]), time_(case["coverage_through"])
    start, end = time_(p["effective_from"]), time_(p["effective_until"])
    if not start < end or through > asof:
        raise ValueError("policy or coverage interval")
    rows = case["events"]
    if type(rows) is not list or not 0 < len(rows) <= 500:
        raise ValueError("event cap")
    ids = {}
    for e in rows:
        if (
            not exact(e, EVENT_KEYS)
            or not token(e["id"])
            or not token(e["source"])
            or type(e["kind"]) is not str
            or e["kind"] not in KINDS
            or e["actor"] != KINDS[e["kind"]]
        ):
            raise ValueError("event schema")
        when = time_(e["at"])
        if when > through:
            raise ValueError("event exceeds coverage cutoff")
        if e["kind"] in ("procedure_completed", "procedure_failed"):
            if not token(e["procedure"]) or e["queue"] is not None or e["ref"] is not None:
                raise ValueError("procedure evidence schema")
        elif e["kind"] == "handoff_routed":
            if not token(e["queue"]) or not token(e["ref"]) or e["procedure"] is not None:
                raise ValueError("route evidence schema")
        elif e["kind"] == "human_accepted":
            if not token(e["queue"]) or not token(e["ref"]) or e["procedure"] is not None:
                raise ValueError("acceptance evidence schema")
        elif any(e[k] is not None for k in ("procedure", "queue", "ref")):
            raise ValueError("unexpected link attributes")
        old = ids.get(e["id"])
        if old is not None and old != e:
            raise ValueError("conflicting event duplicate")
        ids[e["id"]] = e
    ordered = sorted(ids.values(), key=lambda e: (e["at"], e["id"]))
    opens = [e for e in ordered if e["kind"] == "opened"]
    if len(opens) != 1 or opens[0] != ordered[0]:
        raise ValueError("one opening event required")
    return p, asof, through, start, end, ordered


def analyze(case):
    p, asof, through, start, end, rows = parse(case)
    byid = {e["id"]: e for e in rows}
    reasons = []
    refs = set()
    state = "UNRESOLVED"
    gaps = []
    findings = []
    window = None

    def note(code, *events):
        reasons.append(code)
        refs.update(e["id"] for e in events if e)
        findings.append({"code": code, "event_ids": [e["id"] for e in events if e]})

    first = rows[0]
    if not start <= time_(first["at"]) < end:
        gaps.append("POLICY_NOT_EFFECTIVE_AT_OPEN")
        note("POLICY_NOT_EFFECTIVE_AT_OPEN", first)
    if any(time_(e["at"]) >= end for e in rows):
        gaps.append("POLICY_CHANGE_REQUIRES_VERSION_HISTORY")
        note("POLICY_CHANGE_REQUIRES_VERSION_HISTORY", *[e for e in rows if time_(e["at"]) >= end])
    times = [e["at"] for e in rows]
    if len(set(times)) != len(times):
        gaps.append("SAME_TIMESTAMP_ORDER_UNPROVEN")
        note("SAME_TIMESTAMP_ORDER_UNPROVEN", *[e for e in rows if times.count(e["at"]) > 1])
    closures = [e for e in rows if e["kind"] in ("crm_closed", "crm_reopened")]
    # Distinct source events asserting the same state or a reopen without
    # a preceding close are incomplete lifecycle evidence, not confirmation.
    open_state = True
    previous = first
    for closure in closures:
        valid = (closure["kind"] == "crm_closed") == open_state
        if not valid:
            gaps.append("CRM_LIFECYCLE_UNVERIFIED")
            note("CRM_LIFECYCLE_UNVERIFIED", previous, closure)
        else:
            open_state = not open_state
        previous = closure
    crm = closures[-1]["kind"] if closures else None
    baseline = "RESOLVED" if crm == "crm_closed" else "NOT_RESOLVED"
    # Validate cross-system linkage before interpreting handoffs. Missing evidence != proof of failure.
    routes = [e for e in rows if e["kind"] == "handoff_routed"]
    accepts = [e for e in rows if e["kind"] == "human_accepted"]
    validated = []
    for r in routes:
        source = byid.get(r["ref"])
        if (
            source is None
            or source["at"] >= r["at"]
            or source["kind"]
            not in ("procedure_completed", "human_requested", "followup", "procedure_failed")
        ):
            gaps.append("HANDOFF_TRIGGER_UNVERIFIED")
            note("HANDOFF_TRIGGER_UNVERIFIED", source, r)
            continue
        matching = [
            a
            for a in accepts
            if a["ref"] == r["id"] and a["queue"] == r["queue"] and a["at"] > r["at"]
        ]
        wrong = [a for a in accepts if a["ref"] == r["id"] and a not in matching]
        if wrong:
            gaps.append("HANDOFF_ACCEPTANCE_CONFLICT")
            note("HANDOFF_ACCEPTANCE_CONFLICT", r, *wrong)
        if len(matching) > 1:
            gaps.append("MULTIPLE_HANDOFF_ACCEPTANCES")
            note("MULTIPLE_HANDOFF_ACCEPTANCES", r, *matching)
        if not matching:
            gaps.append("HANDOFF_ACCEPTANCE_MISSING")
            note("HANDOFF_ACCEPTANCE_MISSING", source, r)
            continue
        a = matching[0]
        if source["kind"] == "procedure_completed":
            if source["procedure"] != p["handoff_procedure"] or r["queue"] != p["handoff_queue"]:
                gaps.append("PROCEDURE_QUEUE_POLICY_MISMATCH")
                note("PROCEDURE_QUEUE_POLICY_MISMATCH", source, r, a)
                continue
            validated.append(("CONFIGURED_HANDOFF", source, r, a))
        else:
            validated.append(("ESCALATED_TO_HUMAN", source, r, a))
    for a in accepts:
        if not any(r["id"] == a["ref"] for r in routes):
            gaps.append("ACCEPTANCE_ROUTE_MISSING")
            note("ACCEPTANCE_ROUTE_MISSING", a)
    if len(validated) > 1:
        gaps.append("MULTIPLE_HANDOFF_PATHS")
        note("MULTIPLE_HANDOFF_PATHS", *[r for v in validated for r in v[1:]])
    # A completed procedure without a linked downstream route cannot be treated as silence.
    linked_triggers = {r["ref"] for r in routes}
    for trigger in rows:
        if trigger["kind"] == "procedure_completed" and trigger["id"] not in linked_triggers:
            gaps.append("PROCEDURE_ROUTE_MISSING")
            note("PROCEDURE_ROUTE_MISSING", trigger)
    # Do not treat later closure or policy drift as proof of customer satisfaction.
    ai = [e for e in rows if e["kind"] == "ai_answer"]
    help_ = [
        e
        for e in rows
        if e["kind"] in ("followup", "human_requested", "crm_reopened", "procedure_failed")
    ]
    conf = [e for e in rows if e["kind"] == "customer_confirmed"]
    human = [e for e in rows if e["kind"] == "human_resolved"]
    if gaps:
        state = "INSUFFICIENT_EVIDENCE"
        if "SAME_TIMESTAMP_ORDER_UNPROVEN" in gaps:
            refs.update(e["id"] for e in rows if times.count(e["at"]) > 1)
        if "POLICY_CHANGE_REQUIRES_VERSION_HISTORY" in gaps:
            refs.update(e["id"] for e in rows if time_(e["at"]) >= end)
    elif human:
        h = human[-1]
        after = [e for e in help_ if e["at"] > h["at"]]
        if after:
            state = "UNRESOLVED"
            note("FURTHER_HELP_AFTER_HUMAN_OUTCOME", h, *after)
        elif validated and h["at"] > validated[-1][3]["at"]:
            state = "HUMAN_REPORTED_RESOLVED"
            note("HUMAN_DISPOSITION_AFTER_ACCEPTANCE", *validated[-1][1:], h)
        else:
            state = "INSUFFICIENT_EVIDENCE"
            gaps.append("HUMAN_OUTCOME_WITHOUT_CONFIRMED_HANDOFF")
            note("HUMAN_OUTCOME_WITHOUT_CONFIRMED_HANDOFF", h)
    elif validated:
        tag, source, r, a = validated[-1]
        later = [e for e in help_ if e["at"] > a["at"]]
        if later:
            state = "UNRESOLVED"
            note("FURTHER_HELP_AFTER_HANDOFF", source, r, a, *later)
        else:
            state = tag
            note("LINKED_HANDOFF_ACCEPTANCE", source, r, a)
    elif ai:
        last = ai[-1]
        deadline = time_(last["at"]) + timedelta(hours=p["resolution_window_hours"])
        window = {
            "basis": p["window_basis"],
            "controlling_answer_id": last["id"],
            "answer_at": last["at"],
            "required_through": deadline.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "coverage_through": case["coverage_through"],
            "elapsed": through >= deadline,
        }
        after = [e for e in help_ if e["at"] > last["at"]]
        cs = [e for e in conf if e["at"] > last["at"]]
        if any(e["kind"] == "human_requested" for e in help_):
            state = "UNRESOLVED"
            note(
                "HUMAN_REQUEST_REMAINS_UNVERIFIED",
                *[e for e in help_ if e["kind"] == "human_requested"]
            )
        elif after:
            # A fresh later confirmation can support resolution unless an explicit human request remains.
            latest_help = after[-1]
            if (
                cs
                and cs[-1]["at"] > latest_help["at"]
                and not any(x["kind"] == "human_requested" for x in help_)
            ):
                state = "CUSTOMER_CONFIRMED"
                note("CUSTOMER_CONFIRMED_LATER", last, *after, cs[-1])
            else:
                state = "UNRESOLVED"
                note("FURTHER_HELP_REQUESTED", last, *after)
        elif cs and not any(e["kind"] == "human_requested" for e in help_):
            state = "CUSTOMER_CONFIRMED"
            note("CUSTOMER_CONFIRMATION_OBSERVED", last, cs[-1])
        elif deadline >= end:
            state = "INSUFFICIENT_EVIDENCE"
            gaps.append("WINDOW_CROSSES_POLICY_VERSION")
            note("WINDOW_CROSSES_POLICY_VERSION", last)
        elif through >= deadline:
            state = "ASSUMED_NO_FURTHER_HELP"
            note("WINDOW_ELAPSED_WITHOUT_OBSERVED_HELP", last)
        else:
            state = "PENDING_WINDOW"
            note("OBSERVATION_WINDOW_INCOMPLETE", last)
    elif conf:
        state = "INSUFFICIENT_EVIDENCE"
        gaps.append("CONFIRMATION_WITHOUT_ANSWER")
        note("CONFIRMATION_WITHOUT_ANSWER", *conf)
    else:
        note("NO_AI_ANSWER_OR_VERIFIED_HANDOFF", first)
    for c in closures:
        refs.add(c["id"])
    if crm == "crm_closed" and state not in ("CUSTOMER_CONFIRMED", "HUMAN_REPORTED_RESOLVED"):
        note("CRM_CLOSED_NOT_PROOF_OF_CUSTOMER_RESOLUTION", closures[-1])
    verdict = (
        "REVIEW"
        if state not in ("CUSTOMER_CONFIRMED", "HUMAN_REPORTED_RESOLVED")
        else "EVIDENCE_SUPPORTS_RECORDED_RESOLUTION"
    )
    # Each blocker names the first evidence requirement and a responsible role, not an automated verdict.
    requirements = {
        "POLICY_NOT_EFFECTIVE_AT_OPEN": (
            "QA policy owner",
            "Approved policy version effective before case opening.",
        ),
        "POLICY_CHANGE_REQUIRES_VERSION_HISTORY": (
            "QA policy owner",
            "Approved policy version timeline for the affected event dates.",
        ),
        "WINDOW_CROSSES_POLICY_VERSION": (
            "QA policy owner",
            "Approved continuity rule or next policy version for the observation window.",
        ),
        "SAME_TIMESTAMP_ORDER_UNPROVEN": (
            "Helpdesk data owner",
            "Authoritative event sequence or subsecond timestamps for tied records.",
        ),
        "HANDOFF_TRIGGER_UNVERIFIED": (
            "Helpdesk data owner",
            "Original request or completed procedure event with matching trigger ID and earlier timestamp.",
        ),
        "PROCEDURE_ROUTE_MISSING": (
            "Routing-system owner",
            "Route event referencing the completed procedure, including destination queue.",
        ),
        "HANDOFF_ACCEPTANCE_CONFLICT": (
            "Queue owner",
            "Authoritative acceptance event with matching route, queue and later timestamp.",
        ),
        "MULTIPLE_HANDOFF_ACCEPTANCES": (
            "Queue owner",
            "Determine which acceptance record is authoritative; supply deduplication evidence.",
        ),
        "HANDOFF_ACCEPTANCE_MISSING": (
            "Queue owner",
            "Downstream acceptance event referencing the route ID and queue.",
        ),
        "PROCEDURE_QUEUE_POLICY_MISMATCH": (
            "QA policy owner and queue owner",
            "Approved procedure-to-queue mapping and actual route record.",
        ),
        "ACCEPTANCE_ROUTE_MISSING": (
            "Routing-system owner",
            "Original route event referenced by the acceptance record.",
        ),
        "MULTIPLE_HANDOFF_PATHS": (
            "QA reviewer",
            "Reconcile multiple handoff paths against authoritative case lifecycle.",
        ),
        "HUMAN_OUTCOME_WITHOUT_CONFIRMED_HANDOFF": (
            "Queue owner",
            "Linked acceptance and human disposition record after it.",
        ),
        "CONFIRMATION_WITHOUT_ANSWER": (
            "Helpdesk data owner",
            "Material answer event preceding customer confirmation.",
        ),
        "FURTHER_HELP_AFTER_HUMAN_OUTCOME": (
            "QA reviewer",
            "Later disposition or explicit customer confirmation covering the new request.",
        ),
        "FURTHER_HELP_AFTER_HANDOFF": (
            "Queue owner",
            "Disposition of the request recorded after handoff acceptance.",
        ),
        "FURTHER_HELP_REQUESTED": (
            "QA reviewer",
            "Subsequent material answer or documented disposition of the latest request.",
        ),
        "HUMAN_REQUEST_REMAINS_UNVERIFIED": (
            "Routing-system owner",
            "Route and downstream acceptance for the explicit human request.",
        ),
        "OBSERVATION_WINDOW_INCOMPLETE": (
            "Helpdesk data owner",
            "Extend authoritative event coverage to the controlling answer deadline.",
        ),
        "WINDOW_ELAPSED_WITHOUT_OBSERVED_HELP": (
            "QA reviewer",
            "Explicit confirmation or independently verified human disposition, if claiming confirmation.",
        ),
        "LINKED_HANDOFF_ACCEPTANCE": (
            "Queue owner",
            "Final disposition if reviewer is evaluating resolution rather than successful handoff.",
        ),
        "NO_AI_ANSWER_OR_VERIFIED_HANDOFF": (
            "Helpdesk data owner",
            "Material answer or an independently linked human handoff.",
        ),
        "CRM_LIFECYCLE_UNVERIFIED": (
            "Helpdesk data owner",
            "Authoritative close/reopen lifecycle history with distinct transitions.",
        ),
        "CRM_CLOSED_NOT_PROOF_OF_CUSTOMER_RESOLUTION": (
            "QA reviewer",
            "Do not treat CRM closure as proof; inspect the primary missing requirement.",
        ),
    }
    tasks = []
    seen = set()
    if verdict == "REVIEW":
        for f in findings:
            code = f["code"]
            if code not in requirements:
                continue
            key = (code, tuple(f["event_ids"]))
            if key in seen:
                continue
            seen.add(key)
            owner, required = requirements[code]
            tasks.append(
                {
                    "code": code,
                    "owner_role": owner,
                    "required_evidence": required,
                    "event_ids": f["event_ids"],
                }
            )
        # Prefer upstream blockers over symptoms and use chronology within a stage.
        priority = {
            "POLICY_NOT_EFFECTIVE_AT_OPEN": 0,
            "POLICY_CHANGE_REQUIRES_VERSION_HISTORY": 0,
            "WINDOW_CROSSES_POLICY_VERSION": 0,
            "SAME_TIMESTAMP_ORDER_UNPROVEN": 0,
            "CRM_LIFECYCLE_UNVERIFIED": 0,
            "HANDOFF_TRIGGER_UNVERIFIED": 1,
            "PROCEDURE_ROUTE_MISSING": 2,
            "ACCEPTANCE_ROUTE_MISSING": 2,
            "HANDOFF_ACCEPTANCE_MISSING": 3,
            "HANDOFF_ACCEPTANCE_CONFLICT": 3,
            "MULTIPLE_HANDOFF_ACCEPTANCES": 3,
            "PROCEDURE_QUEUE_POLICY_MISMATCH": 3,
            "CRM_CLOSED_NOT_PROOF_OF_CUSTOMER_RESOLUTION": 9,
        }
        tasks.sort(
            key=lambda t: (
                priority.get(t["code"], 5),
                min((byid[i]["at"] for i in t["event_ids"]), default=""),
                t["code"],
            )
        )
    pack = {
        "engine_version": "2",
        "observation_window": window,
        "first_missing_evidence": tasks[0] if tasks else None,
        "review_tasks": tasks,
        "case_id": case["id"],
        "conversation_id": case["conversation_id"],
        "state": state,
        "review": verdict,
        "policy_version": p["version"],
        "policy_digest": hash_(p),
        "case_digest": hash_({**case, "events": rows}),
        "baseline_status": baseline,
        "crm_status": crm or "UNRECORDED",
        "reasons": reasons,
        "gaps": sorted(set(gaps)),
        "evidence": [{"event": e, "event_digest": hash_(e)} for e in rows if e["id"] in refs],
        "normalized_event_count": len(rows),
        "timeline": rows,
    }
    pack["packet_digest"] = hash_(pack)
    return pack
