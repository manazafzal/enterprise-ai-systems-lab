# Ten runnable isolated product sandboxes · hosting integration
This is a local, portable deployment candidate. No provider account, public domain, server, live DB, secret or paid service was changed. Product source snapshots for the gateway are copied without modifying original directories; targeted AgentProof and RevenueReconcile fixes are additive and separately tested.
 
**Hosting gate:** native SQLite guest mode now fits the local 400 MiB process-RSS watchdog with all ten actual computations. The actual older Node/PGlite path is preserved but requires at least a 1 GiB hosting tier: independent PGlite peaked 702,512 KiB RSS alone. New fixed guest mode uses native Node 24 SQLite, temporary on-disk WAL/FULL transaction and immutable/idempotent receipt. It is not PostgreSQL RLS/real Supabase Auth. Explicitly select `AGENTPROOF_MODE=postgres` only on a larger authorized host. No static fallback. Actual Render 512 MiB cgroup/provider test not yet completed.

## Prepare and run
From this directory with sibling products-stage and controlplane-db-stage:
```sh
python prepare.py /tmp/products-public-release
cd /tmp/products-public-release
python -m venv .venv
. .venv/bin/activate
pip install -r products-host-stage/requirements.txt
(cd products-stage/agentproof && npm ci --omit=dev)
RSS_CAP_MIB=400 AGENTPROOF_MODE=sqlite PORT=8080 python products-host-stage/gateway.py
```
Open http://127.0.0.1:8080 and click the ten routes. Run `python products-host-stage/tests/e2e.py http://127.0.0.1:8080` from another terminal. For browser QA install Playwright and use an actual Chromium binary; CHROMIUM_PATH must point to the binary and test browser is not required in deployed runtime. Exact command: `CHROMIUM_PATH=/path/to/chromium python products-host-stage/tests/browser.py http://127.0.0.1:8080`. The source prepare step copies only allowlisted runtime code and selected synthetic artifacts/fixture data, no private outreach/campaign files, credentials, real incident logs, production data or PDFs. npm install is ordinary public package dependency installation (no paid model calls).

Dockerfile built for the created output root, not original monorepo:
```sh
docker build -t products-guest -f products-host-stage/Dockerfile .
docker run --rm --memory=512m --cpus=1 -p 8080:8080 -e PUBLIC_ORIGIN=http://localhost:8080 -e RSS_CAP_MIB=400 -e AGENTPROOF_MODE=sqlite products-guest
```
Use exact external HTTPS origin (scheme + host, no trailing slash) in provider environment; container BIND 0.0.0.0, internal child always loopback, expose only gateway PORT. Provider-origin test is outstanding. Docker runtime/build command could not be verified here (Docker unavailable); validate image build and real cgroup constraints before deployment. Base image version tags, OS dependency changes, actual container overhead and host quotas require separate review. No provider-specific account created.

## Route and workload policy
Hard allowlisted slugs: agentproof, contractops, datachronos, dispute-trace, incident-atlas, infermesh, labscope, revenue-reconcile, supplymesh, visionforge. Each mounts under /apps/<slug>/ with path-prefixed assets and live GET/POST endpoints. Root-path rewrite touches only selected original HTML/JS/CSS literals; rejects encoded traversal, dot segments, unknown slugs/endpoints, query/fragment, malformed Host and cross-origin. GET recorded benchmark artifacts remain clearly informational, not replaced for actual computations. Browser UI follows original engine with constrained guest inputs, except AgentProof wrapper fixed pre-authorized fixture. AgentProof executes real issue/denial/two approvals/effect/replay on fresh native SQLite database by default (separate embedded PostgreSQL mode retained), verifies Ed25519 receipt with out-of-band fixture pin; no real accounts or browser JWT minting. No service credential forwarded or included. DataChronos public max 10k events; larger workloads local-only. InferMesh generated scenario inputs only, not trace uploads. RevenueReconcile, Incident Atlas and DisputeTrace accept only exact authored fixture payloads. SupplyMesh/LabScope/VisionForge retain their original bounded synthetic controls.

## Resource and session boundaries
One active compute child, lazy lifecycle, global API mutex, 12 request threads, 8 queued sockets, 60 API requests/minute, separate 240/min generated fixture image allowance. 2 MB body, 4 MB response, 8-second client socket timeout, 35-second upstream timeout, 45 CPU-second child lifetime budget, per-file 4 MiB and 128 FDs. Child environment allowlisted (no service key, JWT, DB or app secrets), fixed argv w/o shell, fresh temp store for run manifests, killed on timeout/sampled RSS cap, idle lease expiration 120s/hard 180s. Stateful compute lease belongs to HttpOnly SameSite=Strict anonymous session cookie (Secure on HTTPS); other guest cannot read or replace active run state, receives 429, bounded availability trade-off. Same guest switching apps discards previous state. Stateless child retired after API request. No persistent database writes, external production actions, uploaded files, network model calls or logging submitted content. Embedded test DB/ephemeral run manifests are local filesystem/memory only. Fixture IDs and API responses are synthetic and not confidential. Avoid sending real data.

Limits are best effort inside process, not a security containment guarantee. RSS watchdog samples /proc every 50ms (not an enforced cgroup); child CPU times are sampled cumulative CPU, not exact request CPU. Container hard memory and filesystem limits, edge DDoS protection, request deadline beyond per-read timeout, nonroot isolation and network egress denial must be independently proven on provider. Single process can reject concurrent guests; no SLA or production readiness claim.

## Evidence and outstanding
See evidence/http-e2e-sqlite.txt and browser-sqlite.txt for all ten live HTTP/browser workflows under 400 MiB watchdog. Combined sampled peak 176,176 KiB; AgentProof 58,908 KiB. Preserve original evidence/http-e2e.txt and browser.txt for PG guest path and http-small-tier.txt documenting former blocker. The native mode passes full original gateway adversaries plus fault rollback, reviewer epoch, immutable receipt, same-file reopen/recovery and eight concurrent same-key calls (single SQLite connection serialization). No cross-process concurrency, PostgreSQL RLS, hosted identity or signer custody claim. Browser process is separate test client and not counted toward deployable server. Measured limits from this host only; no actual 512 MiB cgroup, CPU throttling, Docker, multi-region or public hosted verification. Re-test after each change and before external exposure.


Managed database note: product-specific staging schema work is separate from this portable gateway. Its existence does not connect these guest applications to Supabase. This gateway deliberately makes no remote database writes or authenticated product claims.

## Final semantic package regression
The allowlist explicitly bundles ContractOps' independently frozen synthetic `source_registry.json` (integrity pinned by core code); omission previously produced fail-closed REVIEW rather than the intended positive answer. Final gateway HTTP tests now verify expected substantive outputs for each of ten products rather than merely status: exact contract deadline and source-span/hash citations, full immutable receipt gates, DataChronos oracle equality, expected dispute/incident states and bounded replay, InferMesh workload counts/metric, LabScope case passes and persisted manifest, exact AP allocations/credit boundaries, SupplyMesh exact objective and no-effect review, VisionForge blocked release with frozen evidence and live synthetic metrics. Final browser test also intentionally triggers cross-guest 429 for Revenue, verifies recoverable HOLD without script exception, and retries successfully when the shared compute lease is released. See `evidence/http-semantic-final.txt` and `evidence/browser-semantic-final.txt`. Combined peak 176,572 KiB under local 400 MiB watchdog. Provider deployment/cgroup still unverified.
