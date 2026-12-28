# Reproducible local benchmark
Commands: python -m unittest discover -s tests -v; python benchmark.py; python supplymesh.py. Captured Python 3.12.16, numpy 2.3.5, scipy 1.17.0.

Default risk=.65, service floor unset. LP 55 variables, 18 equality constraints/4 inequalities, HiGHS optimal; modeled objective $13,345.25. Plan commits $12,538.69 vs cheapest-first $10,125 (+$2,413.69), so improvement buys resilience, not savings. Out-of-sample **synthetic stress** with same greedy policy:

| Scenario | Baseline service | Robust service | Baseline shortage | Robust shortage |
|---|---:|---:|---:|---:|
| Compound shock | 56.76% | 77.06% | 294 | 155.97 |
| Demand peak | 88.22% | 97.81% | 82.75 | 15.40 |
| Inland loss | 100% | 100% | 0 | 0 |

Worst heldout service 78.70% at risk=0, 77.06% at risk=.65; higher worst-case *training* emphasis does not guarantee unseen improvement. This negative tradeoff visible in benchmark. No selecting risk post hoc and claiming unbiased validation. Only three hand-built stress scenarios, not generalizable. 

14 unittest methods pass incl 30 seeded demand variants, exact material and money budget invariants, held-out no influence, malformed cases, meaningful infeasibility, small brute-force integer grid oracle with LP optimum on integer point (not exhaustive proof for all fractional LPs). Loopback actual GET/POST tests 11 checks pass including cross-origin, duplicated key, NaN, bool, unknown fields and size. No live external traffic. 
Updated case-manifest capture local default end-to-end optimize function 30 runs p50 2.45ms, p95 nearest rank 5.56ms, max 8.49ms; max dimension 20 suppliers ×24 periods ×12 training scenarios 1057 variables, 288 equalities, 13 inequalities, one observed wall 73.77ms, solver 20.39ms and process peak RSS 72,064KiB. Not edge CPU, SLA, concurrent throughput or memory per request. Raw evidence/benchmark.json.

Six additional loopback API review checks: exact accept, changed digest refused, idempotent retry, conflicting review refused, infeasible has no offer. Actual local Chromium Playwright interaction and mobile widths verified, screenshots evidence/ui-*.png. Review is memory-only and unauthenticated local simulation.
