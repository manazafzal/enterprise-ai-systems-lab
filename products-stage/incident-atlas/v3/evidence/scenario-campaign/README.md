# Incident Atlas · 1,264-case operator scenario campaign

**Result:** 1,264/1,264 generated or transformed scenarios matched independently
specified expectations on the corrected implementation. 144 of the exact 1,164
offline cases failed on the preceding implementation; all matched after correction.
No human participants, live customer workload, or production outage is claimed.

| Scenario population | Count | Evidence |
| --- | ---: | --- |
| Actual owned 20-process HTTP / OpenTelemetry fixture | 100 | Real captured packets, trace/span IDs and outcomes; service names and outages are fictional |
| Collector integrity and valid-control permutations | 360 | Generated packet and independently expected completeness, failure counts and local leaves |
| Repeated investigator and ordered recovery workflow | 340 | Independent finite path/state machine oracle, varying allowed repairs, interruption, visibility and trial budget |
| Fictional operations notice handoffs | 400 | Input notices, timestamps, expected visible IDs, correlated groups and attribution state |
| Historical public notice replays | 64 | 16 normalized metadata rows from two actual incidents, transformed at ±1 ms publication cutoff, exact cutoff or selected notice missing |
| **Total** | **1,264** | 1,264 unique family/input digests |

Real incident metadata: pinned `data/public-incidents.json` (SHA-256
`d1796900835ead3f64ef74657f128e2f0f78166d6286d5b174a0e8f72dde427f`).
Its source references and rights are documented in the v3 README. These are
normalized factual public-provider statements rather than original telemetry.
The 64 historical scenarios are derived from two incidents, not 64 independent
incidents. Public-provider cause assertions are not independently validated.

## Findings before correction

| Issue | Cases failing before fix |
| --- | ---: |
| Distinct independent route requests reused one root trace ID | 20 |
| Empty leaf span identifier accepted | 4 |
| Negative timestamp clock origin accepted | 20 |
| Exported HTTP status contradicted independent observed outcome | 20 |
| Malformed/empty/non-string correlated signal group | 40 |
| Explicit attribution recorded at inconsistent non-attribution phase | 40 |
| **Total** | **144** |

Corrected collector context and optional HTTP semantic-status consistency checks,
bounded clock/identifier shape validation, and strict incident/notice metadata
validation. Existing normalized fixtures may omit HTTP status attribute; when
provided it is checked. This does not constitute validation of arbitrary
distributed tracing or independent root-cause inference.

## Reproduce

In the v3 directory with pinned dependencies installed:
```sh
python tests/scenario_campaign.py --output /tmp/atlas-scenarios.jsonl
gzip -dc evidence/scenario-campaign/results.jsonl.gz > /tmp/atlas-recorded.jsonl
gzip -dc evidence/scenario-campaign/red-results.jsonl.gz > /tmp/atlas-red.jsonl
sha256sum /tmp/atlas-recorded.jsonl /tmp/atlas-red.jsonl
```
Compare the decompressed SHA-256 digests with the JSON summaries. The recorded
local-process timestamps, trace IDs and elapsed times are naturally different
on fresh runs, but expected outcomes and family/input hashes are fixed.
The red record intentionally reproduces failures before the fix and excludes
the additional 100 native fixture cases. All 1,164 red input/family hashes occur
in the corrected full record. Every case is a distinct scenario, not an
assertion or an attempted repair step counted in isolation.

Regression logs: 19 selected v3 tests, 30 legacy tests, three Edge handler tests,
and eight disposable native PostgreSQL 17 groups passed separately. No hosted
database, target outside the owned loopback fixture, or paid service was used.
