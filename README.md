# Enterprise AI Systems Lab

**Manaz Afzal · Melbourne, Australia**

Ten runnable engineering studies of enterprise AI assurance, data integrity, model evaluation and operational decision-making. Each has an actual backend, explicit boundaries, a tested guest workflow and reproducible technical evidence.

[Portfolio](https://manazafzal.com.au/) · [Try AgentProof](https://manazafzal.com.au/apps/agentproof/) · [LinkedIn](https://www.linkedin.com/in/manazafzal/)

## Refactor branch evidence

Phase 1 is source formatting only. The previous release at commit
`fe37dbcf2f731930096272174c0809b664fb872b` remains the immutable baseline for its
recorded evidence and historical verification logs. Source-byte hashes in old
LabScope, ContractOps, Incident Atlas and VisionForge evidence refer to those
original source files. The files and recorded measurements are preserved, not
re-hashed or presented as new experimental evidence. For the candidate's fresh
local test results and exact formatting audit, see
[Phase 1 verification](verification/PHASE1.md). The live service has not changed.

## What you can run

| System | Engineering focus | Live guest application |
|---|---|---|
| AgentProof | Exact intent, independent approval, idempotent execution and signed receipts | [Try it](https://manazafzal.com.au/apps/agentproof/) |
| DataChronos | Bitemporal corrections, dependency scope, incremental/full replay | [Try it](https://manazafzal.com.au/apps/datachronos/) |
| RevenueReconcile | Integer allocation, ambiguity, credits and exception review | [Try it](https://manazafzal.com.au/apps/revenue-reconcile/) |
| SupplyMesh | Robust purchase-plan comparison and explicit reviewer gate | [Try it](https://manazafzal.com.au/apps/supplymesh/) |
| InferMesh | Four scheduling policies, synthetic trace benchmark | [Try it](https://manazafzal.com.au/apps/infermesh/) |
| ContractOps | ACL-aware temporal amendment graph, evidence and notice deadlines | [Try it](https://manazafzal.com.au/apps/contractops/) |
| Incident Atlas | Instrumented dependency traces and counterfactual replay | [Try it](https://manazafzal.com.au/apps/incident-atlas/) |
| VisionForge | Model release assurance under visual domain shift; BLOCK retained | [Try it](https://manazafzal.com.au/apps/visionforge/) |
| LabScope | Executable semantic evaluation, metamorphic tests and held-out tasks | [Try it](https://manazafzal.com.au/apps/labscope/) |
| Dispute Trace | Versioned timeline, evidence of actual customer resolution | [Try it](https://manazafzal.com.au/apps/dispute-trace/) |

## Latest deployed improvement · V2 (28 December 2026)

- **Incident Atlas:** adds five bounded multi-fault scenarios with counterfactual minimal repair sets and a conservative REVIEW result for incomplete traces. The controlled intervention oracle uses more information than passive diagnosis. Actual first-party HTTP verified the three-component repair and partial-capture REVIEW.
- **LabScope:** adds read-only pinned evidence from actual local SmolLM2-135M-Instruct CPU runs (0/16 valid structured outputs, 16/16 deterministic comparator; BLOCK) and externally authored UCI Car Evaluation data (three fitted models, all BLOCK for evaluation coverage). The public app exposes evidence, not live LLM inference. No model weights or restricted photographs are distributed.
- Deployed private image commit: `2f5d0036e2b7ac94ced27834b1897953a191620e`. Original ten local semantics and browser regressions passed on V2; new routes and four first-party live acceptance checks passed. The earlier full public test package remains available.

## Architecture and current evidence

```mermaid
flowchart LR
    A["Browser / bounded guest"] --> B["Cloudflare first-party gateway"]
    B --> C["Render / isolated worker processes"]
    C --> D["Node and Python engines"]
    D --> E["Ephemeral guest results / evidence"]
    D -. separate locally tested design .-> F["PostgreSQL / scoped transactions"]
```

All ten public guest workflows passed independent HTTP semantic verification both at the hosted Render origin and through the first-party domain on 28 December 2026. The reproducibility package was separately tested from a clean local copy: 177 Python unit tests, four Node tests, embedded PostgreSQL invariants, all ten semantic/browser workflows and eight benchmark/demo scripts. See [verification](verification/RESULTS.md).

The hosted sandbox uses synthetic and authored fixtures, not customer information. It runs on a free, bounded compute instance with cold starts and one active compute lease. The separately tested PostgreSQL schema and provider-double auth work are not evidence of live managed customer IAM. No production SLA, real customer deployment, automated payment, purchasing or release authorization is claimed.

This public source review repository is separate from the private deployment repository. The original exact audited source snapshot is commit `2e7c9c2b596a0956533782e432ea1a8e017359ca`; its Git tree is `d83169b7618c3597b2d3c0adeefd4ceca741fac4`. The following reproducibility instructions apply to this source.
 
## Reproduce
Python 3.12, Node 24.24.0, npm, loopback sockets; Linux for the original gateway resource watchdog. Install the pinned packages in a fresh environment:
```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r products-host-stage/requirements.txt
(cd products-stage/agentproof && npm ci)
(cd controlplane-db-stage && npm ci)
python reproduce.py
```
Use a fresh writable extraction directory; generated tests may create ephemeral databases/fixtures. The runner runs Python unittest per product, DataChronos's two scripts, AgentProof's full Node tests, both local embedded PostgreSQL control-plane SQL paths, and the actual all-ten HTTP semantic gateway suite. No actual Supabase, payment, credentials, production access, or real reviewer identity. PGlite may exceed a 512MiB deployment; use >=2GiB RAM for local reproduction. The gateway's guest uses the native SQLite path with actual transactions, not hosted PostgreSQL.

The original per-product README and benchmark scripts are included. Run benchmarks in scratch copies because they can overwrite recorded artifacts:
- DataChronos: `python benchmark.py` and `python adaptive_benchmark.py` (potentially lengthy).
- DisputeTrace / Incident Atlas: `python demo.py`.
- InferMesh: `python bench.py`; `python cpu_probe.py` (timings hardware-dependent).
- RevenueReconcile and SupplyMesh: `python benchmark.py`.
- ContractOps, LabScope, VisionForge: test APIs/manifests and original README procedures; recorded JSON retained, not evidence of real external users.
- VisionForge real-photo experiment: only original code, frozen source manifest, rights/attribution and numerical outputs, no images. Optional separately authorized internet retrieval: from `products-stage/visionforge-real-evidence` run `python acquire.py /tmp/robustad-repro source-manifest.json` then `python benchmark.py /tmp/robustad-repro`. This uses the frozen revision/hash checks, not today's moving dataset head. Not part of offline reproducibility run.
 
Optional browser QA requires Python Playwright and compatible Chromium, not core-runtime dependency; source scripts included where they exist, previous screenshot binaries omitted. On systems with browser automation unavailable, use the loopback semantic HTTP suite. Actual managed-role SQL test scripts and native concurrency harness are included for review but NOT automatically executed and must never be pointed at a shared/production database. Native PostgreSQL multi-session proof and real managed JWT testing are separate gates.

## Provenance / licenses
The baseline is the verified portable release ZIP SHA256 312361f5abc94a7439cffd9a8907cbb61bb391b1f6d3b16953c69dadb9b40a11, augmented with matching original source/test/benchmark files from products-stage and controlplane-db-stage. All overlapping executable product files compared byte-for-byte; one private staging project identifier removed from a README. Original authored code is review-only: copyright remains with the applicable rights holder; no open-source or public-domain grant has been adopted. This candidate does not bundle dependencies; their upstream licenses govern their use: PGlite 0.3.14 Apache-2.0 (embedded PostgreSQL has its own PostgreSQL License), NumPy/SciPy/scikit-learn/joblib/threadpoolctl BSD family, Pillow HPND-style terms, Python PSF, Node MIT plus bundled notices. Obtain license texts from the installed distributions. RobustAD attributed separately under CC BY 4.0 in SOURCE_RIGHTS.md. SupplyMesh quantitative inputs synthetic; no restricted Comtrade data rows included. Synthetic docs, traces, invoices, schedules and generated image scenarios are fictional, not customer data; no dataset photographs, copied screenshot assets, binaries, model weights, secrets, or dependency cache included. Recorded numerical outputs are not a replacement for rerunning the tests.
 
No claim of production completeness, real-world model superiority or certification. Prior benchmarks vary with hardware/timing. Any missed dependencies, changed expected outcomes, or reproducibility failures must be reported rather than silently replacing test expectations.

Fresh-run evidence and exact counts: see verification/RESULTS.md and raw clean-run logs. Optional shared browser suite: start gateway in a separate local process then run `CHROMIUM_PATH=/path/to/chromium python products-host-stage/tests/browser.py http://127.0.0.1:8080`; install `playwright==1.62.0` separately.
