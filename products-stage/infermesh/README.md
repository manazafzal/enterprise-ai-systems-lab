# InferMesh — independent inference scheduling laboratory
**LOCAL STAGING ONLY.** Built from the cross-industry InferMesh specification. For inference platform teams deciding between queue policies under heterogeneous model capacity. No live deployment, external requests, credentials, GPU, paid APIs, SLA, or real tenant data.

## Reproduce
Python 3.12; core simulator and loopback API use only stdlib. Optional CPU measurement uses NumPy (installed on this staging host). No install/network needed in this host.
```sh
OPENBLAS_NUM_THREADS=1 python -m unittest discover -s tests -v
OPENBLAS_NUM_THREADS=1 python cpu_probe.py > /tmp/infermesh-cpu-probe-rerun.json
python bench.py > artifacts/benchmark.json
python server.py --port 8793
# Open http://127.0.0.1:8793; run or upload a trace; scrub events; export JSON.
# Optional browser test if Playwright and a Chromium binary installed:
CHROMIUM_PATH=/path/to/chromium PYTHONPATH=. python tests/browser_smoke.py
```
API: POST /api/simulate with JSON {"seed":11,"count":250,"scenario":"mixed"} or {"trace":[request rows]}; sample trace in artifacts. GET /api/benchmark and /api/cpu-probe return separate evidence planes. HTTP bound to loopback; one computation at a time; 512KiB input / 1,000 request cap, no filesystem upload or retention. Only fixed routes served.

## Core model
Each request has unique ID, arrival and deadline in integer virtual milliseconds, synthetic tenant, model, adapter, prefix family, declared prefix/prompt/output token lengths. Typed schema rejects invalid sizes/IDs, unschedulable KV budget, duplicate IDs, and conflicting prefix lengths per exact (tenant,model,adapter,prefix). Prefix identifiers are fixture declarations, not authenticated content fingerprints. No cross-tenant cache hit even with same prefix family. Worker model compatibility is enforced. Two small-model workers with different configured rates and one large-model worker are simulated. The workers process exclusive prefill and chunked decode, with reservation of full request token blocks (16 tokens/block) to avoid overcommit, LRU eviction of idle cache only, and prefix cache retention at completion. A cache hit transfers the local cached prefix; active reservations are never evicted. This conservative memory model does not implement vLLM's paged attention, shared block refcounts, batching, migration, heterogeneous accelerator topology or speculative decode. No hardware byte estimate: token blocks are symbolic.
Deterministic event order: arrivals then completions at equal timestamps, worker order stable, ties by request arrival and ID. Four policies on the same trace: FCFS, shortest estimated remaining service, bounded deadline-pressure + tenant service debt, and same with cache-affinity benefit. The challenger is intentionally heuristic rather than claiming optimal scheduling. No job drops: missed deadlines are counted for every request. TTFT first decode token; E2E arrival→last token; p95 nearest-rank; Jain index over tenant on-time proportions (undefined/null if all zero), worst-tenant success reported separately; throughput uses makespan in virtual time. Events are capped at 4,000 per policy for browser playback, complete aggregate results unaffected. A trace digest and JSON export permit comparison audit.

## Evidence boundary
1 development trace (1,000 requests, seed 11), 21 holdout combinations = 7 profiles × 3 held-out seeds × 250 requests. No policy retuning after benchmark. Same 4 policies on each trace, 6,250 distinct synthetic requests and 25,000 policy-request observations. Holdout reports all adverse metric comparisons, not a selected winning example. CPU probe actually performs one-layer causal attention forward with random, untrained synthetic weights using NumPy; full and cached suffix logits compared for numerical parity, separately timed full prefill, cached suffix, single token decode (four sequence lengths ×24 measured repeats). No trained LLM quality or GPU inference, no CPU-to-GPU calibration. Measurements are host-specific, not service latency. Cost/energy omitted rather than fabricated.

**Cache parity rectification.** A fresh test of the earlier BLAS matrix projection
found shape-dependent float32 summation differences in cached K/V values near zero.
The current CPU probe uses an explicit per-token contraction independent of prefix/
suffix partition size. The original test tolerance is unchanged; a new test also
requires exact K/V equality across three random seeds and four split points, and
compares against the ordinary mathematical matrix projection. This is local
partition invariance, not cross-hardware bit-for-bit determinism. The recorded
`artifacts/cpu_probe.json` is retained as historical timing evidence for the earlier
implementation; rerun the corrected probe into a separate file, not over the
recorded artifact. Do not compare its measurements to the recorded timings as
though the CPU implementation or hardware were identical.

## Limits and next acceptance gates
- Need authorized real trace samples, actual vLLM/GPU serving baseline, prefill/decode token timing and memory measurements with comparable workloads/configs. Calibrate simulator against independently held-out measured service-time distributions; report residuals and drift, including burst concurrency/batching. Current parameters explicitly synthetic.
- Real keys require content/model/adapter/version/tokenizer identity, tenant-bound namespaces, management of isolation/permissions, authenticated ingestion and structured redaction. Real tenant auth, usage quotas, queue cancellation, fairness weights and starvation SLO are untested.
- Current design is a local lab, not production scheduling. Need admission control, distributed ownership, worker failure recovery, KV invalidation, dynamic batching and state consistency; no remote inference gateway or automated routing.
- SQL proposal isolates trace versions, results, event artifact references and measured CPU samples, not applied. Real database auth, membership, RLS denial, multi-tenant composite FKs, bounded JSON checks, transactional state and completed-result immutability, retention and backups require staging migration tests. No writes directly from browser. Never present this proposal as deployed or audited.

See [BUYER_GATE.md](BUYER_GATE.md): verified acquisition precedent and competitor capabilities, observed adverse results, proposed buyer validation. Gate status HOLD; no further development or deployment authorised.
