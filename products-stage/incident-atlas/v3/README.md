# Incident Atlas · Evidence-first intervention verification (v3)

Additive engineering study for the existing Incident Atlas portfolio app. Existing local six-service implementation remains intact at canonical repo base `b8f7cf173748e0c0bc8c8e748229bb39d184f23f`. This package replaces neither its source nor its previous results.

## Evidence from actual engineering work

| Gate | Observed outcome |
|---|---|
| Red test, old service registry | old cap is 6, not 20 |
| Red test, old execution budget | old search logs 63 trials, executes **72** including baseline and verification, exceeds advertised cap 64 |
| New local deployment | 20 separate Python HTTP processes, 4 request routes, W3C trace context propagated into OpenTelemetry SDK 1.39.1 spans, same-host TCP only |
| Masked faults | baseline observed failing leaves s02/s14; hidden configured fixture also included s04 behind s02; 84 total repeated executions found one-minimal substitute set s02/s04/s14 |
| Repeat and visibility | missing span / unstable repeated outcome / 3-execution budget each REVIEW; healthy fixture NO_FAILURE_OBSERVED |
| Oracle | independent exhaustive 8-subset oracle on three service candidates; 3 repeat runs per subset, exact one-minimal match |
| Stateful order | actual local fixture transitions, fresh state reset before every probe. s02→s04→s14 succeeds; reversed order and strict superset with s07 last fail; bounded sequence search 69 executions, independent 65-sequence/195-execution oracle minimum=3 (regret 0) |
| Formal seeded comparison | 3 fixed seeds, all known fixture oracle action counts matched (count regret 0); observed-leaf substitute baseline feasible on 1/3, infeasible on 2/3. No claim of superiority beyond these synthetic fixtures; see evidence/formal-eval.json |
| Degraded observability | 14/18 visible (~22% dropped), 9/18 visible (50% dropped), deliberate clock skew and decoy trace from another local trial all REVIEW; no guessed diagnosis |
| Public notice replay | 16 chronological cutoffs across two historical incidents; 11 REVIEW before explicit provider attribution, 5 qualified provider attributions; naive broad-scope baseline guessed at all 11 early cutoffs |
| Tests | 10 actual process/replay tests, 3 Edge handler boundary tests; 8/8 SQL replay checks pass using PostgreSQL 17.12; actual tenant, role, rollback, composite-FK and immutability assertions |
| Existing suite | 30/30 unchanged predecessor tests separately rerun; see evidence/old-suite-preserved.log |

The 20-service search returns **one-minimal among supplied owned substitutes**, not a global minimum, true causal explanation or superiority over the predecessor's strong leaf baseline. On the new masked case, the observed baseline does not include the obscured downstream defect; controlled mock substitutions expose it after repairing earlier failures. This is intervention synthesis over synthetic faults, not proof of improved diagnosis on production incidents.

### Why this is distinct from the original

- Actual separate process boundaries, HTTP requests and error responses. No Docker available; no claim of containers or Kubernetes. The fixed local fixture uses service processes and loopback only. A bounded harness controls synthetic fault state and known-good substitutions; it does not call an arbitrary target, restart production, probe network services or perform remediation.
- Actual SDK trace spans with unique trace/span IDs, propagated parentage, timestamp checks and independent response-path coverage. SDK sampler is explicitly always-on in the fixture; no claim this can recover missing entire real traces or clock skew in distributed production.
- Bounded complement-deletion search, not enumeration of 2^20 subsets. Before each probe fresh fixture state is atomically reset and its canonical SHA-256 verified; persisted evidence includes the digest. For stateful ordering experiments actual local HTTP fixture transitions carry before/after state digests, with fixture-defined nonmonotonic effects. Every trial group repeats, including baseline, final and each final member removal; budget counts *every* execution. Mixed outcomes or incomplete evidence cause abstention. A group records successes/repeats, descriptive Wilson 95% interval, individual trace digest, span count and route failures. Three repeats have low statistical certainty; the interval is descriptive, not an independent field reliability estimate. No probabilistic SLA claim.
- Stateful ordering uses a finite four-transition registry distinct ordered search and independently exhaustive 65 distinct sequence check (195 repeated executions). Ordered case only; no general shortest sequence claim or production state model. Blast-radius proxies count touched fixture services and route groups, not real-world risk. Regret is only defined for feasible plans and is count difference from known fixture oracle. Versioned public attribution ledger. Historical disclosures use as-of publication timestamps, not future postmortem contents. Repeated correlated reports from a single provider are not independent evidence. Distinguishes observed symptoms, asserted shared dependency, recovery, and qualified provider attribution. A contradictory synthetic observation test triggers REVIEW. No autonomous root-cause decision from scope or co-occurrence.
- Actual PostgreSQL migration creates isolated `portfolio_v3_atlas` schema, versioned incident, observation, evaluated hypothesis and audit tables. Composite tenant foreign keys and append-only triggers protect evidence. Private schema denies direct client/server role reads and writes; database RPC uses a fixed public-study tenant and eight allowlisted keys. No table mutation or caller SQL through Edge app. Public curated evidence only.
- Separate server SQL replay recalculates public as-of visibility/explicit attribution and local repeat/group success counts, budget against stored facts. Returns independent replay health; does **not** pretend that a web click re-executes the 20-process workload or that a public provider claim proves true RCA.

## Reproduce on Linux locally

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run_evidence.py
python generate_seed.py
python formal_eval.py
python -m unittest discover -s tests -p test_diagnosis.py -v
python -m unittest discover -s tests -p test_operator_inputs.py -v
python -m unittest discover -s tests -p test_notice_order.py -v
node --test tests/test-edge.mjs
PG_BIN_DIR=/path/to/postgresql/bin PG_SHARE_DIR=/path/to/postgresql/share bash tests/run-postgres.sh
```

The 20-service suite and evidence generation launch/terminate their own loopback service processes; PostgreSQL test creates and cleans a temporary local cluster. IDs and timings vary; scenario outcomes, coverage and oracle checks are deterministic under this fixture. Exact observed artifact is `evidence/observed.json` (with real representative OTel spans, per-trial measures and historical observations). SQL seed generated from that actual artifact. The fixture registry is local; no shell inputs/URLs exposed via public app.

## Public sources and rights

Two historical status timelines, normalized **factual event metadata only** (timestamps and original terse analytical annotations), not the provider's proprietary logs or verbatim report prose:
- Google Cloud Service Health, [12 June 2025 global incident](https://status.cloud.google.com/incidents/ow5i3PPK96RduMcb1SsW), including final report 13 June 2025 16:45 PDT.
- Google Cloud Service Health, [20 August 2026 regional incident](https://status.cloud.google.com/incidents/utF3FMFdQfwBzJcGG6vf), including final report 27 August 2026 14:45 PDT.

Provider timestamps PDT (UTC−07:00) converted to UTC. Provider copyright retained; **no reuse licence assumed for notice prose**. No direct quotations, provider diagrams, raw text, private data or service internals republished. The fixture contains original summaries/labels of publicly reported operational facts, with direct links. Neither provider endorsed this study. OpenTelemetry SDK package is pinned in requirements; [OTel trace model](https://opentelemetry.io/docs/specs/otel/trace/data-model/), [W3C Trace Context](https://www.w3.org/TR/trace-context/) explain the instrumentation. Package licenses retained upstream.

## Operational limits

No hosted customer data, actual external service dependencies, paid APIs, production auth integration, SLA or autonomous agent action. Public endpoint intentionally read-only. A production product would require authorized tenant authentication, redacted remote collector, sampling manifests, clock synchronization, independent incident labels, secure private-run control, workload coverage and latency/error rate tests under realistic traffic, incident retention, backup and permission review; free hosting has no production availability promise.

## Remediation: distinguish 1-minimal from minimum

The local deletion search presents a **tested repair set where each repair mattered**.
An independent bounded reference now enumerates all 8 subsets in an owned three-action
alternative fixture: A=s02 alone restores service, and B=s04 plus C=s14 also restores
service. Both are 1-minimal; only A has minimum count. The actual heuristic is tested
with two input orders (it canonicalizes them), so it is not claimed to return B+C.
The 65-sequence oracle covers every distinct action ordering in the declared
four-action stateful registry, with three fresh resets per sequence (195 executions).
A truncated oracle returns REVIEW and no minimum claim. The source change also
retains complete attempted repeat groups when an ordered probe has missing telemetry,
so the reported execution count reconciles to individual attempts.
Historical evidence and the signed/curated replay seed are unchanged; new local trial
evidence lives in `evidence/remediation/`.

```sh
python -m unittest discover -s tests -p test_minimality.py -v
python minimality_reference.py
```

## Operator scenario campaign

A separate [recorded 1,264-case campaign](evidence/scenario-campaign/README.md)
covers collector integrity, bounded recovery and public-notice chronology.
All scenarios matched independent expected outcomes after fixing six categories
of defects (144 red cases before correction). It includes 100 actual local
20-process probes and 64 reconstructions derived from 16 historical notice rows
from two public provider incidents. The remaining cases are synthetic/model-based,
not human trials or production telemetry. Raw and corrected records, reproducible
runner and regression logs are included; earlier evidence is unchanged.

## Operational evidence requirements (local replay)

**Engineering decision.** The previous local investigator correctly returned REVIEW
on incomplete telemetry, but could label the underlying trial group FAILURE and
still show partial leaf candidates and an observed route count as if established.
This concealed an important distinction between a service failure and failed
collection. In a frozen red replay with one missing span, the previous inspector
returned candidate leaves s02/s14 and two failures despite incomplete evidence.
The new inspector emits an explicit missing/conflicting evidence requirements list,
withholds route counts and candidate leaves, and labels the group REVIEW. The parent
result includes a union of requirements across all attempted trials. Budget
exhaustion and mixed repeated outcomes also identify what remains unverified.
As-of public notices distinguish absent explicit provider attribution from
contradictory attribution and never invent an independent cause.

* Decision boundary: evaluate completeness of a fixed owned local trace registry,
  or qualified public provider statements by publication cutoff. Never infer
  customer/root-cause conclusions, remediate external infrastructure, or execute
  arbitrary URLs/actions.
* Evidence and limits: four complete route manifests, matching span counts and W3C
  trace identity/parentage/time, consistent status and reset, repeat consistency;
  20 owned services, 3–9 repeated executions and absolute cap 300. Missing evidence
  yields REVIEW, with no candidate intervention or reliable aggregate failure count.
  A healthy fixture only yields NO_FAILURE_OBSERVED, not incident-free assurance.
* Durable evidence: frozen recorded loopback collector packets, public normalized
  notice rows and clearly labelled synthetic changes. New operational receipts
  contain a version, input and outcome SHA-256, prior receipt digest, local replay
  actor, and explicitly null signature (hash-chain evidence only). Old published
  evidence and hosted data remain byte-identical. A full receipt replay reproduces
  the eight cases and their chain exactly.
* Residual risk: observations may be semantically wrong even when complete; the
  fixed registry does not detect uninstrumented dependencies or real independent
  causal alternatives. This local test does not attest production availability,
  coverage, clocks or provider claims. The public replay remains a fixed read-only
  study, not a new hosted diagnostic service.

```sh
python -m unittest discover -s tests -p test_operational_review_cases.py -v
PYTHONPATH=. python tests/test_operational_review_cases.py >/tmp/atlas-operational.json
cmp /tmp/atlas-operational.json evidence/operational-review-cases.json
```

[Eight recorded cases](evidence/operational-review-cases.json): complete healthy
trace, missing collector export, broken trace-parent context, conflicting HTTP
status, unavailable collector packet, pre-attribution public notice, qualified
final provider statement, and conflicting attribution. A re-run of the full
1,264-scenario campaign also passed locally (100 real loopback probes, 64 public
notice reconstruction cases, remaining synthetic/model-based scenarios). These
are AI-executed automated tests, not human or production field tests.
