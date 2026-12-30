# Enterprise AI Systems Lab

**[Operator scenario assurance — corrected candidate results and recorded cases](evidence/scenario-assurance/README.md)**

**Manaz Afzal** · Melbourne, Australia

[Portfolio](https://manazafzal.com.au/) · [CV](https://manazafzal.com.au/cv/) · [Frontier Enterprise AI](https://github.com/manazafzal/frontier-enterprise-ai) · [LinkedIn](https://www.linkedin.com/in/manazafzal/)

This repository contains the **current source research releases of DataChronos and Incident Atlas**, plus bounded supporting systems and historical guest experiments.

## Featured systems

| System | Current source | Public workbench | Recorded tests |
|---|---|---|---|
| DataChronos | [v3](products-stage/datachronos/v3/) | [Run app](https://manazafzal.com.au/apps/datachronos/v3/) | [1,200 scenarios](evidence/scenario-assurance/datachronos/) |
| Incident Atlas | [v3](products-stage/incident-atlas/v3/) | [Run app](https://manazafzal.com.au/apps/incident-atlas/v3/) | [1,264 scenarios](evidence/scenario-assurance/atlas/) |

The recorded source assurance is local; the public workbenches expose bounded demonstration capabilities.

## Selected supporting studies

| Study | Source | Demonstration |
|---|---|---|
| ContractOps | [Implementation](products-stage/contractops/) | [Run guest](https://manazafzal.com.au/apps/contractops/) |
| RevenueReconcile | [Implementation](products-stage/revenue-reconcile/) | [Run guest](https://manazafzal.com.au/apps/revenue-reconcile/) |
| Dispute Trace | [Implementation](products-stage/dispute-trace/) | [Run guest](https://manazafzal.com.au/apps/dispute-trace/) |

[Complete portfolio index: six featured systems and eight supporting studies](https://github.com/manazafzal/frontier-enterprise-ai/blob/main/PORTFOLIO.md) · [Curated Lab](https://manazafzal.com.au/lab/)

<details>
<summary><strong>Historical guest catalog, reproduction instructions and earlier evidence</strong></summary>

The following documentation describes the original ten-study guest release. It is preserved for reproducibility; AgentProof is related approval-control research, older DataChronos and Incident Atlas guest routes are earlier versions, and the remaining guests are archival.

Ten runnable studies explore how to test AI systems and operational decisions. Each pairs a guest application with source code, fixtures and a local verification workflow.

## Start with two experiments

**[LabScope](https://manazafzal.com.au/apps/labscope/)** asks whether an instruction model can return a usable tool selection. SmolLM2-135M-Instruct produced invalid structured output on all 16 authored cases. A deterministic comparator returned the expected result on all 16. This small test measures one prompt and output contract. [Recorded responses](products-stage/labscope/recorded/llm-v1.json) · [Method](products-stage/labscope/recorded/repro/llm/README.md)

**[Incident Atlas](https://manazafzal.com.au/apps/incident-atlas/)** asks what a partial trace can establish. In the masked failure example, the trace points to one service. Controlled substitutions reveal three components needed for repair. Incomplete captures trigger review. The experiment has access to interventions that a passive observer lacks. [Five synthetic scenarios](products-stage/incident-atlas/multi_cases.py) · [V2 study notes](V2-CANDIDATE.md)

## Verify the results

[Reproduce the lab](#reproduce) with `python reproduce.py` after installing the dependencies below. It checks the files shown to visitors against the saved research results, tests the recorded LLM responses, refits three UCI classifiers and runs the ten local workflows plus V2 checks. The LLM test replays recorded outputs without downloading model weights.

[Original verification report](verification/RESULTS.md) · [Test inventory](TEST_INVENTORY.txt) · [UCI experiment](products-stage/labscope/recorded/repro/uci/README.md)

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

## V2 deployment record

The December 2026 release added five multi-fault scenarios to Incident Atlas and read-only recorded results to LabScope. All three fitted models on the UCI Car Evaluation dataset received a BLOCK for insufficient evaluation coverage. The [V2 notes](V2-CANDIDATE.md) describe the preceding local candidate. The recorded private image commit was `2f5d0036e2b7ac94ced27834b1897953a191620e`. The previous verification counts below refer to the original suites.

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

</details>
