# Enterprise AI Systems Lab

**Manaz Afzal · Melbourne, Australia**

[Portfolio](https://manazafzal.com.au/) · [Curated Lab](https://manazafzal.com.au/lab/) · [CV](https://manazafzal.com.au/cv/) · [Complete portfolio index](https://github.com/manazafzal/frontier-enterprise-ai/blob/main/PORTFOLIO.md)

A corrected expense changes the balance. A missing trace changes an incident diagnosis. Both projects ask how much a reviewer can still conclude from the evidence available at the time.

## Try two comparisons

1. In [DataChronos](https://manazafzal.com.au/apps/datachronos/v3/), compare the published baseline with the simulated correction. Both have 543 events. The revised total is £153,712,036.52 lower. The original view remains available.
2. In [Incident Atlas](https://manazafzal.com.au/apps/incident-atlas/v3/), compare the masked chain with missing telemetry. A replay can match the stored outcome even when the diagnosis needs review.

[How the public UI checks the selected response](architecture/public-staging-v3/ui/evidence-checks.mjs) · [Regression tests](architecture/public-staging-v3/tests/evidence-checks.test.mjs)

**2,464 recorded scenarios** across DataChronos and Incident Atlas, part of the 7,940-case cross-repository automated verification campaign. These are independently runnable, bounded research implementations and evidence, not authenticated customer deployments.

[Enterprise Control Contract and architecture overview](https://github.com/manazafzal/frontier-enterprise-ai/tree/main/controls)

## Featured systems

| System | Current source | Public workbench | Recorded scenario evidence |
|---|---|---|---|
| DataChronos | [v3](products-stage/datachronos/v3/) | [Run app](https://manazafzal.com.au/apps/datachronos/v3/) | [1,200 scenarios](evidence/scenario-assurance/datachronos/) |
| Incident Atlas | [v3](products-stage/incident-atlas/v3/) | [Run app](https://manazafzal.com.au/apps/incident-atlas/v3/) | [1,264 scenarios](evidence/scenario-assurance/atlas/) |

The recorded scenario assurance exercises the corrected local source. The public workbenches expose bounded demonstration capabilities rather than the entire local backend.

## Selected supporting studies

| Study | Source | Public demonstration |
|---|---|---|
| ContractOps | [Implementation and evidence](products-stage/contractops/) | [Run study](https://manazafzal.com.au/apps/contractops/) |
| RevenueReconcile | [Implementation and evidence](products-stage/revenue-reconcile/) | [Run study](https://manazafzal.com.au/apps/revenue-reconcile/) |
| Dispute Trace | [Implementation and evidence](products-stage/dispute-trace/) | [Run study](https://manazafzal.com.au/apps/dispute-trace/) |

## Verify the results

[Recorded scenario assurance](evidence/scenario-assurance/README.md) includes per-case outcomes, provenance and input hashes. The 2,464 featured-system scenarios are part of a cross-repository 7,940-case automated operator-style verification campaign. Public data are identified separately from simulated operator inputs, local database transactions, and synthetic incident workflows.

The original ten-study evidence and its historical results remain in the immutable earlier Git versions, and the older aggregate verification logs are retained under `verification/`. They are not current catalog entries or current test totals.

## Reproduce this retained source

Python 3.12, Node 22 or 24, PostgreSQL 16 or 17, npm, and loopback sockets; Linux for the local resource watchdog. Use a fresh writable checkout. Core verification uses no paid services.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r products-host-stage/requirements.txt
python -m pip install -r products-stage/incident-atlas/v3/requirements.txt
(cd architecture/three-plane-reference && npm ci --ignore-scripts)
sha256sum -c SHA256SUMS
(cd evidence/scenario-assurance && sha256sum -c SHA256SUMS)
python reproduce.py
```

The core runner verifies all five retained systems' unit and local guest HTTP semantics. See the actual [CI workflow](.github/workflows/local-verification.yml) for full native database, scenario campaign and browser verification. The [shared three-plane architecture](architecture/three-plane-reference/) and [public staging adapters](architecture/public-staging-v3/) are shared infrastructure for the featured work, not additional studies.

Three [browser studies](architecture/portable-studies/) can run independently if the guest service is asleep. The examples check renewals, invoice allocations and support timelines against the Python programs.

The guest gateway has a strictly bounded compute lease and synthetic-only inputs. [Local guest setup and tests](products-host-stage/README.md). Docker and hosted deployment are distinct from local verification.

Do not submit real personal or customer data. No production SLA, real customer deployment, automatic repair, payment or release authorization is claimed. Public source is review-only; no additional software license grant has been adopted. See per-study provenance and dependency licenses. Existing historical records should not be interpreted as independent human validation or external customer outcomes.
