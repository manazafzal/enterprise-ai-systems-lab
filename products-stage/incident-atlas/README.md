# Incident Atlas / SentinelOps — grounded operational trace investigation

Independent, AI-assisted reliability engineering product stage. A support platform fails across several components. Raw error counts frequently rank an upstream gateway as the culprit because dependency failures propagate. This implementation runs a bounded local ERP/order-routing workload, captures structured trace spans, reconstructs observed temporal dependency edges, and produces evidence-backed **hypotheses and alternatives**, not automated root-cause certainty or remediation.

## Run
Python 3.10+ standard library only (tested Python 3.12.16).
```sh
python demo.py
python -m unittest discover -s tests -v
python server.py --port 8789
```
Open http://127.0.0.1:8789. The server binds loopback only. Select an incident and click Re-run analysis API. The API actually revalidates and reanalyzes trace spans; graph, request timeline, ranking and witness list come from returned JSON.
```sh
curl http://127.0.0.1:8789/api/evidence
# POST /api/analyze accepts {"spans":[normalized records],"normal":[optional reference records]}
```
Raw reproducible outputs: artifacts/evidence.json, demo-output.txt, test-results.txt. No credentials, internet, paid APIs, real production traffic or private telemetry.

## Why this is not a dashboard alone
- Workload executes actual local operations: valid/missing SQLite columns, value conversion, permissions, division by zero, missing stock row, acknowledgement validation. No external calls; exception types originate from executed Python/SQLite code, not direct insertion of expected service labels into the analyzer. Logical ticks advance on span start/end, **not** measured latency or actual wall clock.
- OpenTelemetry trace/parent/resource concepts inform the strict normalized schema; not the OTLP wire spec, not an installed OTel SDK/exporter/collector. Primary technical reference: [OTel trace model](https://opentelemetry.io/docs/specs/otel/trace/data-model/) and [OTLP](https://opentelemetry.io/docs/specs/otlp/).
- Ingestion validates typed fixed fields, hex IDs, nested logical intervals, exact duplicate idempotence vs divergent duplicate rejection, root uniqueness, missing parent tracking. This nested span model is specific to synchronous local workload, not full OTel asynchronous or remote spans.
- Graph builds parent/service edges from actual accepted traces, records observed calls/errors and temporal first/last tick, and reconstructs per-request timeline. Local exception witnesses differ from propagated dependency errors. Reference local error count contributes a small novelty penalty; no service-name weights or access to truth labels in scorer.
- Score = 4×local errors + 2×distinct affected traces − propagated errors − min(local errors, reference local errors). Rank alternatives, retain witness IDs, and abstain on ambiguity, missing ancestry, unresolved propagated child errors, or lack of local evidence. This is an interpretable heuristic, not learned causal inference. Equal scores and incomplete evidence do not yield a guessed winner.

## Measured fixture results
- Three development fault scenarios; six held-out single-fault workloads with distinct request sequences, including three fault types omitted in development. **Atlas top1 6/6; raw error count baseline 0/6; stronger failing-leaf-count baseline 6/6.** No advantage over stronger baseline is claimed on localization; value shown is abstention, provenance, replay and explanation.
- Three negative/ambiguous cases: missing failed leaf, two equally evidenced local faults, healthy control. No single hypothesis 3/3. Distinct causes/ambiguous cases cannot be averaged into accuracy.
- 23 actual automated tests passing. Real loopback HTTP tests run the API and compare against deterministic evidence, plus strict input/duplicate/missing/temporal tests. Same fixture rerun is deterministic. These labels and faults were authored within this project, not independently collected or blinded. Not an enterprise incident MTTR benchmark.

## Data and security boundaries
Flat JSON list max 10,000 spans and 2MB API body, exact schema, IDs/operation labels bounded. No external requests, remediation, command execution, scanning, arbitrary file access, external raw logs or persistent trace ingest. Local API has no authentication: never bind it beyond loopback. No raw customer data. Digest verifies normalized artifact identity, not authenticated source or tamper-proof provenance. Missing whole traces can be invisible; only detectable ancestry/propagation gaps are flagged. Error-kind distinction relies on trusted instrumentation, and incorrect status propagation can mislead. Fixed synchronous parent nesting excludes realistic asynchronous spans/clock skew. Real incidents include correlated failures, recovery loops, sampling bias, service changes, latency-only faults, missing status tags and multiple time-dependent causes; this work evaluates only the documented sandbox failure modes. Reference counts not exposure-normalized; no comparative incident probability claim.

## Production integration design — not applied
docs/schema-design.sql is a proposed isolated PostgreSQL namespace with composite tenant foreign keys, bounded fields, immutable source/result digests, reference linkage, indexes and RLS default deny. Apply only after independently approved staging identity, actual real-JWT role and tenant tests, migration review, retention, redaction and privileged role controls. Production path: vetted OTLP ingestion/collector over authenticated private transport → schema normalization with parent links and clock correction → tenant-scoped batch/edge store → bounded analysis and reason trace → human incident review. Add exposure-normalized error/latency windows, deployment/change events, incomplete/sampled trace handling, independent baseline and heldout real incidents, trace privacy filters, audit and SLO measurement. Never autonomously roll back, revoke, restart or alter production. No migration, credentials or live changes made.

**Interview teach-back:** execute the DB-schema case; inspect gateway dependency errors vs leaf OperationalError; reproduce missing-leaf abstention; explain why the stronger baseline ties Atlas and why evidence quality rather than perfect top-1 is more important.

## Independent audit P1 repair + minimal replay (local only)
The exact healthy-rootless missing-parent input from fresh-ten-audit-evidence/adversaries.sh is preserved in artifacts/rootless-reproducer.json. Completeness now precedes no-error status: missing parent, rootless trace, duplicate span (including identical retry, dedup count retained but review), inconsistent logical clock/nesting, conflicting duplicates, multiple roots or incomplete reference force INSUFFICIENT_OR_AMBIGUOUS and no diagnosis. Malformed schema still rejects. `NO_ERROR_OBSERVED` indicates structurally complete observed spans only, not proof of complete collection; absent unobserved successful children require trusted collection manifest/expected route coverage not yet present. UI displays explicit visibility issues and the audit case.

New POST /api/reproduce requires exactly {"case_id":"holdout-db"} from fixed authored cases. It reruns actual isolated workload and greedily removes route requests, preserving observed service/operation/local exception-kind signature plus structural hypothesis. Restarts deletion until no further route can be removed; this is 1-minimal under fixed-order route deletion, not shortest arbitrary execution or inferred production cause. Re-run minimal route with healthy fixture configuration and verify no observed error. Packet contains source SHA256, trials, original/minimal span counts, trace digest and minimal spans. All six known heldout faults reproduce with one route: DB 26→4 spans, auth 8→2, catalog 19→5, stock 20→6, pricing 14→5, ACK 18→7. Missing/ambiguous/healthy fixture paths REVIEW, no arbitrary inputs or external call. Strong failing-leaf baseline remains tied at 6/6; packet adds reproduction evidence, not diagnosis superiority.

30 actual unit/API tests pass; independent exact HTTP replay yields review, minimizer route 26→4; real local Playwright Chromium UI verified audit-rootless visibility and recomputed status plus minimized packet, no page errors. Logs/artifacts: audit-fix-tests.log, audit-fix-ui.txt, minimized-replay.json, audit-rootless-ui.png, audit-replay-ui.png. No actual OTLP source, production config or independently witnessed completeness. Real incident replay needs consented sanitized inputs and pure mock adapter/version lock; no production remediation.
