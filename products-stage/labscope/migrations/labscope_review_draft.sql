-- REVIEW DRAFT ONLY: not a generated or applied Supabase migration.
-- Separate private schema, no PostgREST exposure, no browser access. Reviewed
-- server-side ingestion must validate canonical body bytes, digest, and auth.
-- Production role and retention are separate migration reviews.
begin;
create schema labscope;
revoke all on schema labscope from public, anon, authenticated, service_role;
create table labscope.run_manifests (
    run_sha256 text primary key check (run_sha256 ~ '^[0-9a-f]{64}$'),
    tenant_id uuid not null,
    actor_id uuid not null,
    benchmark_version text not null,
    fixture_sha256 text not null check (fixture_sha256 ~ '^[0-9a-f]{64}$'),
    split text not null check (split in ('dev','heldout')),
    candidate text not null check (candidate in ('reference','alternative','mutant','exact_match')),
    cases_count integer not null check (cases_count between 1 and 100),
    pass_count integer not null check (pass_count between 0 and cases_count),
    elapsed_ns bigint not null check (elapsed_ns >= 0),
    canonical_body bytea not null check (octet_length(canonical_body) between 1 and 262144),
    created_at timestamptz not null default now()
);
create index run_manifests_tenant_created_idx on labscope.run_manifests (tenant_id,created_at desc);
alter table labscope.run_manifests enable row level security;
alter table labscope.run_manifests force row level security;
revoke all on labscope.run_manifests from public, anon, authenticated, service_role;
-- No access policies or grants intentionally. Before applying, review
-- trusted server identity, tenant membership and exact digest verification,
-- append-only insert policy/role, read path, quota and retention procedure.
commit;
