# DataChronos local engineering verification

Pinned source e73143013d6eb0287e90fcc78085e26c88e115ce, isolated local clone.
All inputs public curated projection or synthetic fixtures; databases disposable PostgreSQL
17.12 and SQLite. No public deployment, no live external action, no paid services.
Verification logs are fresh local observations, not archived output or model inference.

Commands (separate shell processes):
- Repository root: `sha256sum -c SHA256SUMS` before repair (one expected mismatch).
  `git log -2 --format='%H %s' -- products-stage/datachronos/engine.py`;
  `git show 331aff4 --stat -- products-stage/datachronos/engine.py`;
  hashes of engine.py and upgrade-evidence/engine.original.py (history log).
  `python tools/refresh-datachronos-manifest.py` before/after, `--write` once,
  then `sha256sum -c SHA256SUMS` (pass).
- products-stage/datachronos: `PYTHONDONTWRITEBYTECODE=1 python -m unittest tests test_persistence -v`
  (26 pass, 18.921s).
- products-stage/datachronos/v3: PG_BIN_DIR and PG_SHARE_DIR point to extracted local
  PostgreSQL 17.12 binaries (not a remote server). Original disposable checkout:
  `PGOPTIONS='-c timezone=UTC' bash test-model.sh` exits 0 but rewrites three tracked files.
  The archived signature initially verified with openssl pkeyutl.
- Candidate: `bash test-native.sh` yields exact public 543 row totals and native
  concurrency/audit/rollback results. `PGOPTIONS='-c timezone=UTC' bash test-model.sh`
  verifies old anchor, 10x100 fold/rebuild batches, explicit boundary batch, and temp-key
  signature; anchor SHA-256 check passes. `bash test-model.sh --verify-only` verifies
  historical anchor without issuance. Separate default-timezone run also passed.
- `bash test-recovery.sh`: actual immediate stop while a transaction is open; restart
  and retry/replay, real pg_dump + pg_restore, compare checkpoint. Exit 0.
- products-stage/datachronos: `PYTHONDONTWRITEBYTECODE=1 python benchmark_remediation.py` exit 0.
  36 observations for batch sizes 1/100, depth 0/5, three modes, 3 repeats. Match all
  audited hashes. 1 row no history medians (ms) incremental immediate 248.095,
  full candidate 469.954, affected pending 6.006 then separate audit median
  286.538. 100-row no history immediate incremental 789.149, full candidate 652.238,
  affected pending 591.733. No across-workload universal speedup; pending is not
  equivalent to immediate full acceptance.

The source rows are not deduplicated by transaction number. Synthetic version 1 is an
analytical overlay and not an official revised report. Published source totals are
290022868701 pence / 543 rows baseline; 274651665049 pence / 543 rows corrected.
No independent third-party human review or sustained operating evidence. V1 checkpoint
uses historical +10 rendering; V2 ephemeral UTC format is separately versioned. The
new checkpoint is never claimed to be a historical artifact or production attestation.

Operational stop conditions: failed reconciliation freezes writers; unverified affected
mode remains pending; unknown external effect needs human reconciliation before repeat.
Current runner proves one process/server interruption and one restore only. No actual
remote action, production SLA or measured p95; no PostgreSQL 16 run and no hosted
verification done in this remediation. Release and deployment remain separately gated.

Native psql log removes table-padding trailing spaces only; raw original retained in the local proof directory.
