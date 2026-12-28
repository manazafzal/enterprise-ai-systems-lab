"""Robust multi-period sourcing LP. No real purchase or network effects."""

import json, math, time, hashlib
from pathlib import Path
from scipy.optimize import linprog
import numpy as np

MAX_SUPPLIERS = 20
MAX_PERIODS = 24
MAX_SCENARIOS = 12
DEFAULT = Path(__file__).parent / "data/case.json"


def load_case():
    return json.loads(DEFAULT.read_text())


def number(v, name, lo=0, hi=1e6):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not lo <= v <= hi:
        raise ValueError(f"invalid {name}")
    return float(v)


def validate(c):
    if not isinstance(c, dict):
        raise ValueError("case object required")
    if c.get("unit") != "lot" or c.get("currency") != "USD":
        raise ValueError("only USD/lot fixture contract supported; FX/unit conversion rejected")
    periods = c["periods"]
    suppliers = c["suppliers"]
    scenarios = c["scenarios"]
    held = c.get("heldout", [])
    n = len(periods)
    m = len(suppliers)
    if (
        not 1 <= n <= MAX_PERIODS
        or not 1 <= m <= MAX_SUPPLIERS
        or not 1 <= len(scenarios) <= MAX_SCENARIOS
        or len(held) > MAX_SCENARIOS
    ):
        raise ValueError("case dimensions exceeded")
    if len(set(periods)) != n or not all(isinstance(x, str) and 0 < len(x) <= 32 for x in periods):
        raise ValueError("period IDs")
    ids = set()
    for s in suppliers:
        k = s["id"]
        if not isinstance(k, str) or not 0 < len(k) <= 40 or k in ids:
            raise ValueError("supplier ID")
        ids.add(k)
        number(s["cost"], "cost", 0.01, 1e5)
        number(s["capacity"], "capacity")
        if type(s["lead"]) is not int or not 0 <= s["lead"] <= n:
            raise ValueError("lead")
    for key in ["initial_inventory", "budget", "holding_cost", "shortage_cost"]:
        number(c[key], key, 0, 1e8)
    if c["shortage_cost"] <= 0:
        raise ValueError("shortage cost positive")
    if len(c["demand"]) != n:
        raise ValueError("demand shape")
    for d in c["demand"]:
        number(d, "demand")
    sid = set()
    for sc in scenarios + held:
        if not isinstance(sc["id"], str) or not 0 < len(sc["id"]) <= 40 or sc["id"] in sid:
            raise ValueError("scenario ID")
        sid.add(sc["id"])
        if len(sc["demand_factor"]) != n:
            raise ValueError("demand factor shape")
        for f in sc["demand_factor"]:
            number(f, "demand factor", 0, 3)
        for key in ["multipliers", "delays"]:
            for k, arr in sc.get(key, {}).items():
                if k not in ids or len(arr) != n:
                    raise ValueError(f"{key} shape or ID")
                for a in arr:
                    if key == "multipliers":
                        number(a, key, 0, 1)
                    elif type(a) is not int or not 0 <= a <= n:
                        raise ValueError("delay")
    w = np.array([number(s["weight"], "weight", 0, 1) for s in scenarios])
    if not np.isclose(w.sum(), 1, rtol=0, atol=1e-9):
        raise ValueError("scenario weights must sum to 1")
    return n, m, w


def factors(sc, s, t):
    return (
        sc.get("multipliers", {}).get(s["id"], [1] * (t + 1))[t],
        sc.get("delays", {}).get(s["id"], [0] * (t + 1))[t],
    )


def evaluate(c, orders, sc):
    # Orders irrevocably allocated at planning time; delivery after horizon tracked, not lost from accounting.
    T = len(c["periods"])
    arrivals = np.zeros(T)
    outside = 0.0
    delivery_loss = 0.0
    for j, s in enumerate(c["suppliers"]):
        for t, q in enumerate(orders[j]):
            f, delay = factors(sc, s, t)
            at = t + s["lead"] + delay
            delivery_loss += q * (1 - f)
            if at < T:
                arrivals[at] += q * f
            else:
                outside += q * f
    inventory = c["initial_inventory"]
    rows = []
    for t, arr in enumerate(arrivals):
        d = c["demand"][t] * sc["demand_factor"][t]
        available = inventory + arr
        served = min(d, available)
        short = d - served
        ending = available - served
        rows.append(
            {
                "period": c["periods"][t],
                "opening": float(inventory),
                "arrivals": float(arr),
                "demand": float(d),
                "served": float(served),
                "shortage": float(short),
                "closing": float(ending),
            }
        )
        inventory = ending
    total_d = sum(x["demand"] for x in rows)
    short = sum(x["shortage"] for x in rows)
    holding = sum(x["closing"] for x in rows) * c["holding_cost"]
    return {
        "id": sc["id"],
        "total_demand": total_d,
        "shortage": short,
        "service": 1 - short / total_d if total_d else 1.0,
        "holding_cost": holding,
        "shortage_cost": short * c["shortage_cost"],
        "recourse_cost": holding + short * c["shortage_cost"],
        "outside_horizon": float(outside),
        "delivery_loss": float(delivery_loss),
        "rows": rows,
    }


def baseline(c):
    """Cheapest first, normal lead times, no shock or future safety stock."""
    T = len(c["periods"])
    S = len(c["suppliers"])
    x = np.zeros((S, T))
    remaining = c["budget"]
    inv = c["initial_inventory"]
    inbound = np.zeros(T)
    for t in range(T):
        need = max(0, c["demand"][t] - inv - inbound[t])
        for j in sorted(range(S), key=lambda j: c["suppliers"][j]["cost"]):
            s = c["suppliers"][j]
            order_t = t - s["lead"]
            if order_t < 0:
                continue
            q = min(need, s["capacity"] - x[j, order_t], remaining / s["cost"])
            q = max(0, q)
            x[j, order_t] += q
            inbound[t] += q
            remaining -= q * s["cost"]
            need -= q
        inv = max(0, inv + inbound[t] - c["demand"][t])
    return x


def optimize(c, risk=0.65, service_floor=0):
    T, S, W = validate(c)
    K = len(W)
    risk = number(risk, "risk", 0, 1)
    service_floor = number(service_floor, "service floor", 0, 1)
    # x[S,T] upfront planned orders shared across scenarios; scenario-specific inventory and shortage.
    nx = S * T
    ny = K * T
    n = nx + ny * 2 + 1
    z = n - 1
    I = lambda k, t: nx + k * T + t
    H = lambda k, t: nx + ny + k * T + t
    X = lambda j, t: j * T + t
    obj = np.zeros(n)
    bounds = []
    for j, s in enumerate(c["suppliers"]):
        for t in range(T):
            obj[X(j, t)] = s["cost"]
            bounds.append((0, s["capacity"]))
    Aeq = []
    beq = []
    Aub = []
    bub = []
    for k in range(K):
        sc = c["scenarios"][k]
        for t in range(T):
            obj[I(k, t)] = (1 - risk) * W[k] * c["holding_cost"]
            bounds.append((0, None))
    for k in range(K):
        sc = c["scenarios"][k]
        for t in range(T):
            obj[H(k, t)] = (1 - risk) * W[k] * c["shortage_cost"]
            bounds.append((0, c["demand"][t] * sc["demand_factor"][t]))
    bounds.append((0, None))
    obj[z] = risk
    b = np.zeros(n)
    b[:nx] = obj[:nx]
    Aub.append(b)
    bub.append(c["budget"])
    for k, sc in enumerate(c["scenarios"]):
        for t in range(T):
            row = np.zeros(n)
            row[I(k, t)] = 1
            row[H(k, t)] = -1
            if t:
                row[I(k, t - 1)] = -1
            for j, s in enumerate(c["suppliers"]):
                for u in range(t + 1):
                    f, d = factors(sc, s, u)
                    if u + s["lead"] + d == t:
                        row[X(j, u)] -= f
            Aeq.append(row)
            beq.append(-c["demand"][t] * sc["demand_factor"][t] + (c["initial_inventory"] if not t else 0))
        wr = np.zeros(n)
        wr[z] = -1
        for t in range(T):
            wr[I(k, t)] = c["holding_cost"]
            wr[H(k, t)] = c["shortage_cost"]
        Aub.append(wr)
        bub.append(0)
        if service_floor:
            sr = np.zeros(n)
            for t in range(T):
                sr[H(k, t)] = 1
            Aub.append(sr)
            bub.append((1 - service_floor) * sum(a * b for a, b in zip(c["demand"], sc["demand_factor"])))
    start = time.perf_counter()
    res = linprog(
        obj,
        A_ub=np.array(Aub),
        b_ub=np.array(bub),
        A_eq=np.array(Aeq),
        b_eq=np.array(beq),
        bounds=bounds,
        method="highs",
        options={"time_limit": 3.0},
    )
    elapsed = (time.perf_counter() - start) * 1000
    meta = {
        "variables": n,
        "equalities": len(Aeq),
        "inequalities": len(Aub),
        "solver_ms": elapsed,
        "solver_status": int(res.status),
        "solver_message": res.message,
        "risk": risk,
        "service_floor": service_floor,
    }
    if not res.success:
        # Explain necessary lower bound per scenario, not an IIS or full proof of cause.
        optimistic = []
        for sc in c["scenarios"]:
            # Max all capacity ignoring budget upper bounds supply; greedy serve.
            mx = np.array([[s["capacity"]] * T for s in c["suppliers"]])
            ev = evaluate(c, mx, sc)
            optimistic.append(
                {
                    "id": sc["id"],
                    "optimistic_service_upper_bound": ev["service"],
                    "shortage_even_without_budget": ev["shortage"],
                }
            )
        return {
            "status": "INFEASIBLE" if res.status == 2 else "NOT_SOLVED",
            "meta": meta,
            "explanation": (
                "No certified feasible solution. Upper bounds ignore budget; they can prove some floor"
                " failures but not all causes. Relax service floor or increase allowed capacity/budget, then"
                " re-solve. Never treat time limit as feasible."
            ),
            "optimistic_bounds": optimistic,
        }
    x = np.maximum(0, res.x[:nx].reshape(S, T))
    result = report(c, x)
    dual = {
        "budget_shadow_price": float(res.ineqlin.marginals[0]),
        "budget_slack": float(res.ineqlin.residual[0]),
        "interpretation": (
            "local derivative of minimized modeled cost per extra budget dollar; valid for current LP basis,"
            " not business profit"
        ),
    }
    # Validate independent simulation, objective and constraints; no claims from solver alone.
    verified = float(result["purchase_cost"]) <= c["budget"] + 1e-5 and all(
        q <= c["suppliers"][j]["capacity"] + 1e-5 for j, row in enumerate(x) for q in row
    )
    # The LP recourse may ration demand across time. Report actual optimal scenario allocations, not greedy service.
    rec = []
    for k, sc in enumerate(c["scenarios"]):
        ev = evaluate(c, x, sc)
        rows = []
        opening = c["initial_inventory"]
        for t, original in enumerate(ev["rows"]):
            close = float(res.x[I(k, t)])
            short = float(res.x[H(k, t)])
            served = original["demand"] - short
            residual = opening + original["arrivals"] - served - close
            verified &= abs(residual) <= 1e-5 and short >= -1e-6 and close >= -1e-6 and served >= -1e-6
            rows.append(dict(original, opening=opening, served=served, shortage=short, closing=close))
            opening = close
        shortage = sum(r["shortage"] for r in rows)
        holding = sum(r["closing"] for r in rows) * c["holding_cost"]
        service = 1 - shortage / ev["total_demand"] if ev["total_demand"] else 1.0
        verified &= service >= service_floor - 1e-6
        rec.append(
            dict(
                ev,
                rows=rows,
                shortage=shortage,
                service=service,
                holding_cost=holding,
                shortage_cost=shortage * c["shortage_cost"],
                recourse_cost=holding + shortage * c["shortage_cost"],
            )
        )
    objective = (
        result["purchase_cost"]
        + (1 - risk) * sum(w * e["recourse_cost"] for w, e in zip(W, rec))
        + risk * max(e["recourse_cost"] for e in rec)
    )
    verified &= abs(objective - res.fun) <= max(1e-5, 1e-7 * abs(res.fun))
    if not verified:
        return {
            "status": "REVIEW",
            "meta": meta,
            "explanation": "Independent invariant check failed; result withheld.",
        }
    return {
        "status": "OPTIMAL",
        "meta": meta,
        "objective": float(res.fun),
        "dual": dual,
        "optimized_recourse": rec,
        "plan": result,
        "baseline": report(c, baseline(c)),
        "explanation": (
            "Orders shared by all scenarios, not hindsight decisions. Recourse is a modeled optimal"
            " allocation, and operational comparison below applies a single greedy serve-as-available policy"
            " to both plans. Costs cover orders even if delivery fails. No actual purchasing."
        ),
    }


def report(c, x):
    purchase = sum(s["cost"] * float(sum(x[j])) for j, s in enumerate(c["suppliers"]))
    return {
        "orders": {s["id"]: [float(v) for v in x[j]] for j, s in enumerate(c["suppliers"])},
        "purchase_cost": purchase,
        "training": [evaluate(c, x, s) for s in c["scenarios"]],
        "heldout": [evaluate(c, x, s) for s in c.get("heldout", [])],
    }


def run(risk=0.65, service_floor=0):
    return optimize(load_case(), risk, service_floor)


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--risk", type=float, default=0.65)
    p.add_argument("--floor", type=float, default=0.0)
    args = p.parse_args()
    print(json.dumps(run(args.risk, args.floor), indent=2, allow_nan=False))
