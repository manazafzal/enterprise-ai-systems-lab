# DataChronos v3 · published-spending reconciliation study

This is **an additive engineering and free-staging candidate**, not a customer deployment. The earlier `products-stage/datachronos/engine.py` remains the synthetic local oracle; `../engine.patch` corrects its transaction ownership, persistence and adds explicit independent auditing. This project does not train or invoke an LLM. It demonstrates financial data lineage and correction controls useful beneath AI/ERP decision systems.

## Real source, explicit scope

- UK Department for Transport, **departmental spending over £25,000, December 2025**, published 30 April 2026: https://www.gov.uk/government/publications/dft-spending-over-25000-december-2025
- Catalogue: https://www.data.gov.uk/dataset/804be0c6-ae01-4899-bbb9-2317dff1a4f9/spend-over-25-000-in-department-for-transport-and-its-arms-length-bodies
- Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). CSV published under Crown copyright. Source SHA-256 `3f7cc785878163a0d544127131f650427bd69e979dcaa631f596bd85a7b2c77b`.
- Exact deterministic subset: all 543 rows where the Entity field equals `Department for Transport` (of 2,626 lines in source), 8 expense areas. Supplier, transaction number, postcode and free-text description **excluded**. Retain effective payment date, organisational categories, signed integer pence, source ordinal as row ID. There are 141 repeated transaction-number occurrences beyond first; do not falsely discard invoice line items as duplicated payments.
- Version 0 reflects the *selected* real public rows, not total UK department expenditure. Version 1 uses four explicitly **synthetic** adjustments (amount/date change, cost-area move, deletion and late insertion) to demonstrate correction. It is not a genuine amended official report. Actual event receipt timestamps were not published; `recorded_at` models publication-date midnight UTC for baseline and simulated later knowledge for corrections. Amounts are pence as decimal strings in API. No personal/customer data retained in curated artifacts. Raw source download is not part of release.

## Design

`portfolio_v3_chronos`: append-only source row, batch, event revision, delta-maintained daily balances, account digests and audit log. Stable keyed idempotency binds payload hash, expected head and timestamp; the head is locked first, then old and new line states read inside the same write transaction. SHA-256 digests cover per-account ordered daily balances. SQL window-function rebuild evaluates recorded-as-of and effective-through separately. Compare rebuilt results to maintained aggregates and repeat digest checks; audit freezes further operator writes after detected corruption, and an eight-version pending bound forces a full audit. Explicitly the digest is integrity evidence, not signed external attestation. Private schema and SQL owner-only ingestion; service role only receives fixed curated demo RPC. All runtime code is bounded/no uploaded SQL, no user-initiated mutation, no external effect. The hosted free tier is staging only (pausing/rate limits possible).

### Deployment files
- `migration.sql`: one additive migration for fresh `portfolio_v3_chronos` schema; includes immutable manifest, curated projection and two versioned snapshots. PostgreSQL 17.12 tested. Does not touch existing `datachronos` or other hosted tables. The migration expects standard Supabase roles `anon`, `authenticated`, `service_role`.
- `index.ts`: Supabase Edge Function (name suggested `datachronos-v3`). Needs `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` already provided server-side by the function runtime. **No keys in browser**. Deploy public invocation only if desired; it is intentionally fixed-view, read-only, and public dataset only. Authenticated operator ingestion is not hosted; operator-owned migration/test only.
- `schedule-reference.sql`: optional documented database-side full rebuild schedule; no network or artificial keepalive. Not executed locally or remotely. `portfolio_v3_chronos.audit_head()` is the tested manual equivalent, private/no browser execution. Avoid scheduling idle demo work solely to prevent pausing. The SQLite correction's separate `audit_warehouse.py` accepts an existing file; optional `--all-pending` reviews pending historical versions plus head, fails visibly on mismatches. Neither a production SLA nor automatic scheduled monitoring proven by this code.
- `prepare_source.py`: pin-verifying projection generator. Example `python prepare_source.py path/to/official.csv curated.json`; fails closed on changed source hash or schema. `curated.json`, `synthetic-corrections.json` are reproducible fixed inputs.

## Public response contract

`GET /functions/v1/datachronos-v3?view=baseline` or `?view=corrected`. Optional CORS restricted to portfolio origin; curl no Origin accepted. `POST` denied, unknown/repeated query parameters 400, unknown view 400, config or provider failure 503. Returns JSON object:

- `study: "DataChronos v3"`, `view`, `version: 0|1`, `recorded_at`, `effective_through`, `currency: "GBP"`, `minor_unit: "pence"`, `scope`.
- `source`: publisher, official URLs, OGL, pinned hash, selection/projection count, quarantine count, repeated transaction number count; never vendor identities.
- `baseline_amount_pence`: decimal string.
- `summary`: `events`, `amount_pence` decimal string, `accounts`, `daily_keys`, `account_totals` (account, events, amount_pence), `daily_totals` (effective_on, events, amount_pence), all bounded to selected month.
- `audit`: up to 10 past actual persisted `version`, `result`, `mismatched_keys`, `incorrect_digests` only; no claim later cron ran until evidence exists.

## Evidence

Native disposable loopback PostgreSQL, independently expected from Python fold: 543 real baseline events, 2,900,228,687.01 GBP; 543 scenario events, 2,746,516,650.49 GBP after synthetic overlay. Exact daily results match both snapshots. 8 concurrently issued identical requests: one commit and seven replays; independent same-parent competing requests: one success and one stale-parent denial; two rollback checks pass. Six role boundary checks pass; same-account correction old/new/digest paths tested. Independent full rebuild audit after concurrency: 0 mismatched keys, 0 wrong digests; controlled local aggregate error changes each count to exactly 1 and freezes updates. Test runner `./test-native.sh` and `native-results.log` demonstrate actual PostgreSQL, not mocks. No deployment or production certification from engineering agent. Full scans can be deferred, so exact discrepancy detection is delayed until audit; pending results cannot claim full verification. The SQLite legacy global source and feature hashes still scan their rows in deferred mode, so this change only removes mandatory full oracle reconstruction, not all full-snapshot overhead. Postgres current balance deltas + per-affected-account digests avoid that legacy global scan.

### Closed-period and lineage control

Every adjustment has an explicit preceding `supersedes_version` self-reference for update/delete, or NULL for new synthetic event. Immutable original source is always queryable at the original recorded coordinate. `full_rebuild(K,T)` applies recorded knowledge cutoff `K` first and effective-through date `T` second. December is treated as closed: the owner-only stored procedure's default treatment denies any adjustment; the only allowed treatment is explicit `SYNTHETIC_RESTATEMENT`, an analytical what-if overlay. A genuine financial prior-period restatement or next-open-period compensating entry/approval workflow is **not implemented or authorized** and must remain rejected (not an official book-posting system). Native test proves default denial leaves zero rows and no moved head. `revision` is append-only with no updates/deletes allowed through the application.

### 1,000-operation native model test and externally anchored checkpoint

`test-model.sh` provisions two isolated disposable PostgreSQL databases. The first holds the curated source+overlay; the second holds a separate older baseline-only snapshot. `test_model_and_checkpoint.py` independently folds 1,000 deterministic generated restatement events (seed 71915, 10 batches × 100 inserts/updates/deletes) and checks actual delta rows and full SQL reconstruction against Python for **every** batch, plus native audit. `model-checkpoint-results.json`: all passed, 0 orphan versions, unchanged byte-identical historical public views, final head 11, batch end-to-end including tests 68–92ms for this bounded local dataset (not production latency). An external checkpoint file contains ordered SHA-256 account-root and batch-chain-root for curated version 1. The local test signs it with ephemeral Ed25519 and erases its private key; retained `checkpoint-public.pem` and `checkpoint-signature.b64` show actual signature provenance. The tampered copy fails verification. Older restored baseline DB has passing internal audit but fails the externally pinned version/root check; a signed anchor kept outside the mutable database detects this rollback/truncation scenario. No external timestamp/notary or production key; verifier must independently pin key fingerprint and checkpoint location. The signed proof attests the locally tested curated fixture only. Do not claim the public staging DB is already signed or its scheduler ran.

Verification of the bundled checkpoint signature (OpenSSL Ed25519 raw input):

```sh
base64 -d checkpoint-signature.b64 > /tmp/chronos-checkpoint.sig
openssl pkeyutl -verify -rawin -pubin -inkey checkpoint-public.pem \
  -in checkpoint.json -sigfile /tmp/chronos-checkpoint.sig
```

### Verification hygiene repair (local candidate, 30 December 2026)

The original test overwrote the published checkpoint, public key and signature while reporting
success. A disposable checkout reproduced all three tracked writes under `PGOPTIONS='-c timezone=UTC'`;
the archived V1 batch root changes with the database session's timestamp serialization, not the
underlying ledger. The published V1 key fingerprint, signature and ledger match are now independently
verified using explicit Australia/Brisbane serialization (+10) for historical compatibility.
The new V2 test anchor uses explicit UTC and an ephemeral key in a temporary directory; no
tracked artifact is issued or rewritten. The older internally valid baseline cannot satisfy the newer
anchor. No claim that the staged ledger is signed.

Reproduce locally after setting PG_BIN_DIR and PG_SHARE_DIR to your disposable PostgreSQL installation:

- `PGOPTIONS='-c timezone=UTC' bash test-model.sh --verify-only` — strictly read-only external
  artifact verification against a disposable seeded database, no issuance of a new key.
- `bash test-model.sh` — historical ten batches ×100 operations plus a separate boundary batch
  for same-amount, date-only, account move, reversal, deletion and late insert; closed-period
  default denies the batch, full independent SQL and Python comparisons after explicit synthetic
  restatement. Archive files must not change.
- `bash test-native.sh` — separate processes issue eight identical requests and two competing head
  updates; exact replay, stale parent, atomic rollback and freeze on mismatch.
- `bash test-recovery.sh` — an independent psql client starts an update inside an open transaction;
  controlled immediate stop/restart of its disposable server rolls it back. Reapply once then replay;
  real pg_dump/pg_restore to a new local database verifies exact checkpoint and audit. This is one
  local test, not a recovery SLA, and no production database was contacted.

The root manifest repair addresses only the intentional upgraded engine.py delta against the archived
original. From the repository root, `python tools/refresh-datachronos-manifest.py` is no-write;
`--write` requires the single expected old digest and rejects any other mismatching manifest entry.
The original history remains in upgrade-evidence and Git.

Local synthetic scaling comparison: from products-stage/datachronos run
`python benchmark_remediation.py`. It controls initial seed, batch, and history depth and compares
incremental/full verification, full candidate rebuild, and affected-account verification. Full audit is
measured separately; pending results remain pending until audited. Rows returned are not disk-page reads.
No LLM is invoked; the arithmetic is deterministic. The singleton SQL head serializes competing
writers, a deliberate correctness tradeoff. The SQLite profile measures lock wait under single-writer
conditions; contention is separately tested with independent connections. These local results do not
claim production throughput or supported financial prior-period posting.

### 1,200 native scenario checks on the public spending projection

`test-scenario-campaign.sh` starts a disposable loopback PostgreSQL database;
it never uses a hosted connection. It loads the unchanged pinned public DfT
projection (543 records) and the original four synthetic amendments; all
new requests are explicitly fictional operator workflows. The campaign
uses seed 20261230, 30 distinct scenario families with 40 varied instances
each: invoices, credits, zero amounts, transfers, date corrections,
reversals, voids, imports, exact retries, stale reviews, unsupported
accounting inputs, and atomic rejection of mixed valid/invalid batches.
The data-dependent historical cutoffs and corrected totals are checked
against an independent in-memory Python fold, not the SQL implementation.
A single request or rejected workflow is one case; a replay is counted as
its own operator workflow (one matched retry of a distinct original request).
Repeated assertions inside one case do not increase the denominator.

**Observed on PostgreSQL 16.16 and 17.12:** 1,200/1,200 PASS on both; case requests and results were identical after removing timings (1,200 distinct cases, not 2,400).
Each run had 440 committed corrections,
40 exact retries returning the stored version without re-execution, and
720 rejected requests. Every case preserves the expected daily aggregate
and historical effective/recorded view; all 440 committed changes record
a native audit with zero mismatches and zero incorrect digests. The initial
public snapshot remains unchanged. This is AI-executed automated testing,
not independent human field testing or production certification. It does
not establish statistical rates for real finance operators, arbitrary dates,
general-ledger posting, or multitenant production usage.

A newly reproduced correctness defect let a PostgreSQL `infinity` timestamp
advance the head to a state that rejected every later finite correction.
The finite-timestamp guard is now in the fresh schema. An optional
`upgrade-finite-record-time.sql` is supplied for existing v3 installations;
local migration testing preserved the curated read response, head, revision
count, and owner-only writer permissions. This is not a deployment claim.

Reproduce on PostgreSQL 16/17 with Python and `psycopg[binary]==3.3.2`:

```sh
export PG_BIN_DIR=/usr/lib/postgresql/17/bin
export PG_SHARE_DIR=/usr/share/postgresql/17
bash test-scenario-campaign.sh --output /tmp/chronos-cases-new.jsonl
```

The JSONL contains each request, distinct scenario hash, declared outcome,
expected and observed ledger digests and version, native SQL status, full
historical check and duration. The shell wrapper rejects use of an existing
evidence filename. Evidence records timings, so the file hash is specific
to that execution. The historical fixture is unchanged; its published raw
source SHA and the selected-row derivation are documented above.

## Operational lineage and late-arrival control (local additive upgrade)

**Engineering decision.** Original revisions already have immutable source/dependency
links, but a reviewer could not directly compare old/new event digests or distinguish
a quarantined late adjustment from an approved synthetic overlay. This additive owner-only
migration generates a SHA-256 receipt for every revision, including a versioned payload,
reason code and predecessor receipt. It backfills the original 547 revisions by reading
the actual immutable rows, without asserting historical human approvals. A separate
quarantine record and immutable release/closure record represent the late-review lifecycle.

* Allowed: stage a bounded synthetic correction for the closed public December 2025
  projection; release it only with the exact evidence digest, explicit synthetic
  treatment and unchanged parent version. Exact repeats return the existing result.
* Forbidden: financial posting, real prior-period restatement, arbitrary public mutation
  or unreviewed release. Default outcome HOLD; stale head, mismatched evidence,
  unsupported account, nonfinite timestamp, failed integrity verification, missing
  approvals and over-capacity queue all deny release. The owner is the explicit local
  control boundary, not a production reviewer identity.
* Resource bounds: maximum 100 pending quarantine requests, 100 changes per request
  and 64 KiB JSON. A cancelled/superseded record frees capacity without erasing
  history. Full receipt verification on release is intentionally conservative and not
  throughput-tested. Legacy owner-only direct `apply_batch` remains for existing
  reproducibility; it is not a public entry point and does not enforce the new quarantine
  lifecycle. The migration adds receipt capture to this legacy path too.
* Receipt contract: exact PG JSONB serialization UTF-8 bytes, explicit UTC timestamp
  and date format, integer pence as string, reason and predecessor; independent SHA-256
  recomputation and comparison of the receipt against the revision/batch. Unkeyed
  hashes do not prove authenticity against an owner who rewrites history. The existing
  signed checkpoint is a different historical fixture and does not attest new receipts.
* Replay: SQL `full_rebuild(known,effective)` remains an independent recorded/effective
  reconstruction. The operation tests confirm correction to an earlier effective date,
  later void, unchanged historical snapshots, exact integer totals, receipt immutability,
  role denial, atomic validation failure and late-queue capacity.
  **Residual risk:** this is a local, single public-data tenant study with owner authority,
  no deployed new API, no independently confirmed accounting treatment, real customer
  ledger or real human review. A trustable external event-root anchor and production
  auth still need implementation. No claim of operational SLA.

Run on PostgreSQL 16/17 using the existing native runner environment:

```sh
bash test-operational-lineage.sh >/tmp/chronos-operational.json
cmp /tmp/chronos-operational.json operational-evidence/cases.json
```

The recorded [eight named operational cases](operational-evidence/cases.json) contain
input summary, actual outcome, digest or receipt excerpt, consequences, and
residual risks. Replay uses the same frozen public source projection and synthetic
events; native PG17.12 execution verified all 550 revision receipts, including an
independent UTF-8 hash recomputation. The reviewed accounting workflow is
deliberately not enabled on hosted staging.
