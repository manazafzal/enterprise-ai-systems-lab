# Atlas v3 staging API

## Additive deployment (parent-controlled)

Apply `backend/migration.sql`, then `backend/seed.sql` to the approved Supabase staging project only. No existing schema/table altered. New namespace `portfolio_v3_atlas`; new public function `public.portfolio_v3_atlas_demo(p_case text)`. Requires standard Supabase roles `anon`, `authenticated`, `service_role`, which the disposable test creates locally. Do not grant browser client roles execute permission on the RPC or direct schema access.

Deploy `backend/index.ts` as dedicated Edge Function **portfolio-atlas-v3**, with `verify_jwt=false` only because this is an explicitly public, curated historical/local-synthetic read-only fixture API with its own fixed method/case allowlist. It uses Supabase's server-only URL/service-role env values for the single fixed RPC; returns no keys. Do not turn unrelated function authentication off. CORS exact www-free portfolio origin `https://manazafzal.com.au`, OPTIONS accepted, no cookies. Origin-less direct GET allowed; this is public non-sensitive content. No arbitrary external request destinations, writes or user-submitted data. Any failed persisted replay check or DB outage returns 503, never stale "PASS" or invented fallback. Successful GET cache 60s; no paid APIs. Reverse proxy via existing owned site only if approved.

## Public route and response schema

GET `https://<approved-project>.supabase.co/functions/v1/portfolio-atlas-v3?case=masked-chain`

Only GET, OPTIONS. Optional default case `masked-chain`. Fixed supported keys:
- `masked-chain`
- `missing-span`
- `unstable-repeat`
- `healthy-complete`
- `budget-review`
- `order-sensitive`
- `gcp-2025-06-12`
- `gcp-2026-08-20`

200 JSON:
- `schema_version`: "portfolio-v3-atlas/1"
- `incident`: case, title, version, source_kind, source_url or null, manifest_sha256
- `observations[]`: id, published_at, kind, signal_group, asserted_class, details; provider source URL at incident-level; actual OTel spans for owned fixture include trace/parent/service IDs and actual ns timestamps
- `audit_outcomes[]`: run_id, as_of, status, engine_version, result_sha256, result
  - local cases: result.status, one_minimal array, executions, max_executions, repeats, baseline, trial_groups. Each group records repairs, successes, repeats, success_rate, wilson95_descriptive, state and individual trials (complete, issues, failed_routes, leaf_baseline, span_count, elapsed_ms, trace_sha256)
  - historical cases: separate 8 as-of outcomes, status, attribution or null, source URL, visible_count, observation_ids, correlated_signal_groups, naive_scope_baseline, reason; no independent causal proof
- `hypotheses[]`: run_id, hypothesis_id, disposition, witnesses (explicit provider statements or observed fixture leaves / repeated-substitution members)
- `replay_checks[]`: independently SQL-calculated run_id and pass. Historical: visible_count, distinct_assertions and recomputed_attribution. Local: execution_count, groups and baseline_reset_count; ordered outcome must have successful order and recorded failed reverse/superset witnesses.
- `health`: database_read, observation_count, audit_count, all_replay_checks_pass, live_processes_reexecuted=false, production_root_cause_proven=false
- `limits`: human-readable boundary.

400 malformed case/extra params; 403 incorrect explicit Origin; 405 attempted write; 503 replay inconsistency / service misconfiguration / unavailable DB, no raw error metadata. Frontend may label **Hosted persisted replay**, not live processes, real production diagnosis or production-grade availability. This server rechecks persisted outcomes each request; local real 20-process reproduction remains in the code package.
