"""Local-only planning input and exact result review. No procurement execution."""

import copy, json, hashlib, time, secrets, threading
from collections import OrderedDict
from supplymesh import load_case, validate, number, optimize

MAX_REVIEWS = 64
TTL_SECONDS = 600
LOCK = threading.Lock()
RECORDS = OrderedDict()


def canonical(v):
    # Internal canonical bytes, explicitly not JCS protocol.
    return json.dumps(v, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(v):
    return hashlib.sha256(canonical(v)).hexdigest()


def operator_case(req):
    if type(req) is not dict or set(req) - {"risk", "service_floor", "budget", "suppliers"}:
        raise ValueError("unsupported keys")
    c = load_case()
    risk = number(req.get("risk", 0.65), "risk", 0, 1)
    floor = number(req.get("service_floor", 0), "service floor", 0, 1)
    if "budget" in req:
        c["budget"] = number(req["budget"], "budget", 0, 100000)
    if "suppliers" in req:
        ss = req["suppliers"]
        ids = {s["id"] for s in c["suppliers"]}
        if type(ss) is not dict or set(ss) != ids:
            raise ValueError("must provide exact qualified supplier matrix")
        for s in c["suppliers"]:
            p = ss[s["id"]]
            if (
                type(p) is not dict
                or set(p) != {"qualified", "cost", "capacity", "lead"}
                or type(p["qualified"]) is not bool
            ):
                raise ValueError("invalid supplier fields")
            s["cost"] = number(p["cost"], "cost", 0.01, 1000)
            cap = number(p["capacity"], "capacity", 0, 1000)
            if type(p["lead"]) is not int or not 0 <= p["lead"] <= len(c["periods"]):
                raise ValueError("invalid lead")
            s["lead"] = p["lead"]
            s["qualified"] = p["qualified"]
            s["declared_capacity"] = cap
            s["capacity"] = cap if p["qualified"] else 0
    else:
        for s in c["suppliers"]:
            s["qualified"] = True
            s["declared_capacity"] = s["capacity"]
    validate(c)
    return c, risk, floor


def expire(now):
    for k, v in list(RECORDS.items()):
        if now - v["created"] > TTL_SECONDS:
            del RECORDS[k]
    while len(RECORDS) >= MAX_REVIEWS:
        RECORDS.popitem(last=False)


def plan(req):
    c, risk, floor = operator_case(req)
    out = optimize(c, risk, floor)
    out["constraints"] = {
        "budget": c["budget"],
        "demand": c["demand"],
        "initial_inventory": c["initial_inventory"],
        "currency": c["currency"],
        "unit": c["unit"],
        "suppliers": [dict(s) for s in c["suppliers"]],
    }
    out["case_digest"] = digest(c)
    if out["status"] == "OPTIMAL":
        binding = {
            "case_digest": out["case_digest"],
            "risk": risk,
            "service_floor": floor,
            "orders": out["plan"]["orders"],
            "purchase_cost": out["plan"]["purchase_cost"],
        }
        d = digest(binding)
        token = secrets.token_hex(16)
        with LOCK:
            now = time.monotonic()
            expire(now)
            RECORDS[token] = {"digest": d, "created": now, "binding": binding, "review": None}
        out["review_offer"] = {
            "token": token,
            "digest": d,
            "expires_in_seconds": TTL_SECONDS,
            "scope": "local simulated accept-for-planning only",
        }
    return out


def review(req):
    if (
        type(req) is not dict
        or set(req) != {"token", "digest", "decision"}
        or not all(isinstance(req[k], str) for k in req)
    ):
        raise ValueError("invalid review input")
    if (
        req["decision"] not in ("accept_for_planning", "reject")
        or len(req["token"]) != 32
        or len(req["digest"]) != 64
    ):
        raise ValueError("invalid review fields")
    with LOCK:
        rec = RECORDS.get(req["token"])
        if (
            not rec
            or time.monotonic() - rec["created"] > TTL_SECONDS
            or not secrets.compare_digest(rec["digest"], req["digest"])
        ):
            raise PermissionError("unknown, expired or changed plan")
        if rec["review"] is not None:
            if rec["review"]["decision"] != req["decision"]:
                raise FileExistsError("review already recorded")
            return copy.deepcopy(rec["review"])
        result = {
            "decision": req["decision"],
            "digest": rec["digest"],
            "scope": "LOCAL_SIMULATED_HUMAN_REVIEW",
            "external_effect": False,
            "persistence": "memory_only",
        }
        rec["review"] = result
        return copy.deepcopy(result)
