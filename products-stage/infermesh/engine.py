"""InferMesh: deterministic bounded symbolic inference simulator, not GPU benchmarking."""

from dataclasses import dataclass, asdict
from collections import OrderedDict, Counter, defaultdict
from heapq import heappush, heappop
import math, random, hashlib, json
from typing import Literal

MAX_REQUESTS = 1000
BLOCK = 16
POLICIES = ("fcfs", "shortest", "deadline-fair", "cache-fair")
SCENARIOS = (
    "mixed",
    "prefix-heavy",
    "tenant-skew",
    "deadline-burst",
    "cache-thrash",
    "asymmetric",
    "long-tail",
)


@dataclass(frozen=True)
class Request:
    id: str
    arrival: int
    tenant: str
    model: str
    adapter: str
    prefix: str
    prefix_tokens: int
    prompt_tokens: int
    output_tokens: int
    deadline: int


@dataclass(frozen=True)
class WorkerSpec:
    id: str
    model: str
    capacity: int  # KV block budget, not hardware bytes
    prefill_rate: int
    decode_rate: int
    chunk: int = 8


DEFAULT_WORKERS = (
    WorkerSpec("worker-a", "small", 144, 12, 3),
    WorkerSpec("worker-b", "small", 112, 9, 2),
    WorkerSpec("worker-c", "large", 224, 7, 1),
)


def blocks(n):
    return (n + BLOCK - 1) // BLOCK


def check_int(x, minv, maxv):
    if type(x) is not int or not minv <= x <= maxv:
        raise ValueError("integer out of bounds")


def ident(x):
    if (
        not isinstance(x, str)
        or not 0 < len(x) <= 64
        or not all(c.isascii() and (c.isalnum() or c in "_-.") for c in x)
    ):
        raise ValueError("invalid identifier")


def parse_trace(raw):
    if not isinstance(raw, list) or not 1 <= len(raw) <= MAX_REQUESTS:
        raise ValueError("trace size")
    ids = set()
    prefix_shapes = {}
    out = []
    for row in raw:
        if not isinstance(row, dict) or set(row) != set(Request.__dataclass_fields__):
            raise ValueError("request schema")
        r = Request(**row)
        for k in ("id", "tenant", "model", "adapter", "prefix"):
            ident(getattr(r, k))
        if r.id in ids:
            raise ValueError("duplicate request")
        ids.add(r.id)
        for v, l, h in [
            (r.arrival, 0, 10**6),
            (r.deadline, 1, 2 * 10**6),
            (r.prefix_tokens, 0, 1024),
            (r.prompt_tokens, 1, 2048),
            (r.output_tokens, 1, 512),
        ]:
            check_int(v, l, h)
        if (
            r.model not in {w.model for w in DEFAULT_WORKERS}
            or r.prefix_tokens > r.prompt_tokens
            or r.deadline <= r.arrival
        ):
            raise ValueError("request invalid")
        key = (r.tenant, r.model, r.adapter, r.prefix)
        old = prefix_shapes.setdefault(key, r.prefix_tokens)
        if old != r.prefix_tokens:
            raise ValueError("prefix identity length conflict")
        if not any(
            w.model == r.model and blocks(r.prompt_tokens + r.output_tokens) <= w.capacity
            for w in DEFAULT_WORKERS
        ):
            raise ValueError("unschedulable KV reservation")
        out.append(r)
    return sorted(out, key=lambda r: (r.arrival, r.id))


def key(r):
    return (r.tenant, r.model, r.adapter, r.prefix)


def pct(a, p):
    s = sorted(a)
    return s[max(0, math.ceil(len(s) * p) - 1)] if s else None


def workload(seed=11, count=1000, scenario="mixed"):
    check_int(seed, 0, 2**31 - 1)
    check_int(count, 1, MAX_REQUESTS)
    if scenario not in SCENARIOS:
        raise ValueError("unknown scenario")
    rng = random.Random(seed)
    out = []
    t = 0
    for i in range(count):
        t += rng.randint(0, 18 if scenario == "deadline-burst" else 85 if scenario == "asymmetric" else 50)
        tenant = rng.choices(
            ["atlas", "boreal", "cirrus", "delta"], [75, 10, 10, 5] if scenario == "tenant-skew" else [25] * 4
        )[0]
        model = rng.choices(["small", "large"], [30, 70] if scenario == "asymmetric" else [78, 22])[0]
        adapter = rng.choice(["base", "domain"])
        pref_id = rng.randrange(2 if scenario == "prefix-heavy" else 300 if scenario == "cache-thrash" else 8)
        p = 64 * (1 + pref_id % 6)
        prompt = p + rng.randint(24, 220)
        outtokens = rng.randint(180, 480) if scenario == "long-tail" and i % 8 == 0 else rng.randint(12, 110)
        slack = rng.randint(120, 320) if scenario == "deadline-burst" else rng.randint(250, 1250)
        out.append(
            asdict(
                Request(
                    f"req-{i:04}",
                    t,
                    tenant,
                    model,
                    adapter,
                    f"prefix-{pref_id}",
                    p,
                    prompt,
                    outtokens,
                    t + slack,
                )
            )
        )
    return out


class Worker:
    def __init__(self, spec):
        self.spec = spec
        self.cache = OrderedDict()
        self.active = {}
        self.busy = None
        self.evictions = 0
        self.max_occupancy = 0
        self.busy_time = 0

    def occupied(self):
        return sum(self.cache.values()) + sum(
            blocks(s["r"].prompt_tokens + s["r"].output_tokens) for s in self.active.values()
        )

    def hit(self, r):
        return key(r) in self.cache and r.prefix_tokens > 0

    def can_start(self, r):
        return (
            blocks(r.prompt_tokens + r.output_tokens)
            + sum(blocks(s["r"].prompt_tokens + s["r"].output_tokens) for s in self.active.values())
            <= self.spec.capacity
        )

    def evict(self, need):
        while self.occupied() + need > self.spec.capacity and self.cache:
            self.cache.popitem(last=False)
            self.evictions += 1
        if self.occupied() + need > self.spec.capacity:
            raise RuntimeError("capacity exceeded")

    def record(self):
        n = self.occupied()
        if not 0 <= n <= self.spec.capacity:
            raise RuntimeError("KV invariant")
        self.max_occupancy = max(n, self.max_occupancy)
        return n


def simulate(trace, policy, workers=DEFAULT_WORKERS, events_limit=4000):
    if policy not in POLICIES:
        raise ValueError("unknown policy")
    if type(events_limit) is not int or not 0 <= events_limit <= 4000:
        raise ValueError("event limit")
    requests = parse_trace(trace)
    ws = [Worker(w) for w in workers]
    waiting = []
    states = {}
    events = []
    heap = []
    seq = 0
    t = 0
    service = Counter()
    max_q = 0
    event_count = 0
    for r in requests:
        heappush(heap, (r.arrival, 0, seq, "arrival", r))
        seq += 1

    def event(kind, w=None, r=None, **extra):
        nonlocal event_count
        event_count += 1
        occupied = w.record() if w else None
        if len(events) < events_limit:
            events.append(
                dict(
                    t=t,
                    kind=kind,
                    worker=w.spec.id if w else None,
                    request=r.id if r else None,
                    tenant=r.tenant if r else None,
                    queue=len(waiting),
                    occupied=occupied,
                    capacity=w.spec.capacity if w else None,
                    **extra,
                )
            )

    def est(r, w, remaining=None):
        return math.ceil(
            (0 if remaining is not None else r.prompt_tokens - (r.prefix_tokens if w.hit(r) else 0))
            / w.spec.prefill_rate
        ) + math.ceil((r.output_tokens if remaining is None else remaining) / w.spec.decode_rate)

    def priority(r, w, active=None):
        work = est(r, w, active["remaining"] if active else None)
        if policy == "fcfs":
            return (r.arrival, r.id)
        if policy == "shortest":
            return (work, r.arrival, r.id)
        # Deadline pressure capped so hopelessly late tasks cannot monopolise fairness.
        slack = r.deadline - t - work
        urgency = max(-250, min(250, slack))
        fairness = service[r.tenant] / max(
            1, len(requests)
        )  # service-time imbalance, all tenants equal weight
        age = min(500, t - r.arrival) * 0.2
        cache_bonus = (
            math.ceil(r.prefix_tokens / w.spec.prefill_rate) * 1.5
            if policy == "cache-fair" and not active and w.hit(r)
            else 0
        )
        return (urgency + fairness - age - cache_bonus, r.arrival, r.id)

    def dispatch(w):
        nonlocal seq
        if w.busy is not None:
            return
        candidates = [(priority(s["r"], w, s), s["r"], s) for s in w.active.values()]
        candidates.extend(
            (priority(r, w), r, None) for r in waiting if r.model == w.spec.model and w.can_start(r)
        )
        if not candidates:
            return
        _, r, state = min(candidates, key=lambda x: x[0])
        if state is None:
            waiting.remove(r)
            hit = w.hit(r)
            cached = r.prefix_tokens if hit else 0
            if hit:
                del w.cache[key(r)]
            w.evict(blocks(r.prompt_tokens + r.output_tokens))
            state = {
                "r": r,
                "remaining": r.output_tokens,
                "cached": cached,
                "prefill": None,
                "first": None,
                "finish": None,
                "worker": w.spec.id,
            }
            states[r.id] = state
            w.active[r.id] = state
            duration = max(1, math.ceil((r.prompt_tokens - cached) / w.spec.prefill_rate))
            phase = "prefill"
        else:
            tokens = min(w.spec.chunk, state["remaining"])
            duration = max(1, math.ceil(tokens / w.spec.decode_rate))
            phase = "decode"
        w.busy = (r.id, phase)
        w.busy_time += duration
        service[r.tenant] += duration
        event(phase + "_start", w, r, cached=state["cached"], remaining=state["remaining"])
        heappush(heap, (t + duration, 1, seq, "complete", (w, state, phase, duration)))
        seq += 1

    while heap:
        t = heap[0][0]
        batch = []
        while heap and heap[0][0] == t:
            batch.append(heappop(heap))
        for _, _, _, kind, payload in batch:
            if kind == "arrival":
                waiting.append(payload)
                max_q = max(max_q, len(waiting))
                event("arrival", r=payload)
            else:
                w, s, phase, duration = payload
                r = s["r"]
                w.busy = None
                if phase == "prefill":
                    s["prefill"] = t
                    event("prefill_end", w, r)
                else:
                    # A token becomes available after one simulated decode token step, not at end of chunk.
                    if s["first"] is None:
                        s["first"] = t - duration + math.ceil(1 / w.spec.decode_rate)
                    s["remaining"] -= min(w.spec.chunk, s["remaining"])
                    if s["remaining"] == 0:
                        s["finish"] = t
                        del w.active[r.id]
                        if r.prefix_tokens:
                            k = key(r)
                            w.cache.pop(k, None)
                            w.evict(blocks(r.prefix_tokens))
                            w.cache[k] = blocks(r.prefix_tokens)
                        event("finish", w, r, deadline_missed=t > r.deadline)
                    else:
                        event("decode_end", w, r, remaining=s["remaining"])
        for w in ws:
            dispatch(w)
    if waiting or len(states) != len(requests) or any(s["finish"] is None for s in states.values()):
        raise RuntimeError("unscheduled work")
    rows = []
    for r in requests:
        s = states[r.id]
        rows.append(
            dict(
                id=r.id,
                tenant=r.tenant,
                model=r.model,
                arrival=r.arrival,
                deadline=r.deadline,
                first=s["first"],
                finish=s["finish"],
                ttft=s["first"] - r.arrival,
                latency=s["finish"] - r.arrival,
                miss=s["finish"] > r.deadline,
                cached_tokens=s["cached"],
                prompt_tokens=r.prompt_tokens,
                output_tokens=r.output_tokens,
                worker=s["worker"],
            )
        )
    tenant = {}
    for tid in sorted({r.tenant for r in requests}):
        subset = [r for r in rows if r["tenant"] == tid]
        tenant[tid] = {
            "requests": len(subset),
            "on_time": sum(not r["miss"] for r in subset) / len(subset),
            "p95_ttft": pct([r["ttft"] for r in subset], 0.95),
            "p95_latency": pct([r["latency"] for r in subset], 0.95),
        }
    rates = [v["on_time"] for v in tenant.values()]
    jain = (sum(rates) ** 2 / (len(rates) * sum(v * v for v in rates))) if any(rates) else None
    span = max(1, max(r["finish"] for r in rows) - min(r.arrival for r in requests))
    metrics = {
        "requests": len(rows),
        "p50_ttft_ms": pct([r["ttft"] for r in rows], 0.5),
        "p95_ttft_ms": pct([r["ttft"] for r in rows], 0.95),
        "p95_e2e_ms": pct([r["latency"] for r in rows], 0.95),
        "deadline_miss_rate": sum(r["miss"] for r in rows) / len(rows),
        "p95_deadline_lateness_ms": pct([max(0, r["finish"] - r["deadline"]) for r in rows], 0.95),
        "jain_on_time_rate": jain,
        "worst_tenant_on_time": min(rates),
        "prefix_hit_rate": sum(r["cached_tokens"] > 0 for r in rows) / len(rows),
        "cached_token_fraction": (
            sum(r["cached_tokens"] for r in rows) / sum(r["prompt_tokens"] for r in rows)
        ),
        "throughput_requests_per_sim_second": len(rows) * 1000 / span,
        "throughput_tokens_per_sim_second": sum(r["output_tokens"] for r in rows) * 1000 / span,
        "peak_queue": max_q,
        "makespan_ms": span,
    }
    return {
        "policy": policy,
        "label": "SIMULATION — integer virtual milliseconds, no GPU measurement",
        "metrics": metrics,
        "tenants": tenant,
        "workers": [
            dict(
                id=w.spec.id,
                model=w.spec.model,
                capacity_blocks=w.spec.capacity,
                peak_blocks=w.max_occupancy,
                evictions=w.evictions,
                busy_ms=w.busy_time,
                utilization=w.busy_time / span,
            )
            for w in ws
        ],
        "rows": rows,
        "events": events,
        "events_total": event_count,
        "events_truncated": event_count > len(events),
    }


def compare(trace, events_limit=4000):
    canonical = json.dumps([asdict(r) for r in parse_trace(trace)], sort_keys=True, separators=(",", ":"))
    return {
        "trace_sha256": hashlib.sha256(canonical.encode()).hexdigest(),
        "results": [simulate(trace, p, events_limit=events_limit) for p in POLICIES],
        "worker_specs": [asdict(w) for w in DEFAULT_WORKERS],
        "block_tokens": BLOCK,
    }
