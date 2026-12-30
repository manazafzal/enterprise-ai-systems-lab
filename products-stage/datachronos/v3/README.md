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
