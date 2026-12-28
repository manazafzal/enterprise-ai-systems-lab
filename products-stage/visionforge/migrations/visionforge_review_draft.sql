-- REVIEW ONLY; never applied. Dedicated unexposed schema. No browser grants.
begin;
create schema visionforge;
revoke all on schema visionforge from public, anon, authenticated, service_role;
create table visionforge.inspection_run (
 id text primary key check(id ~ '^[0-9a-f]{64}$'),
 tenant_id uuid not null,
 actor_id uuid not null,
 model_version text not null,
 dataset_sha256 text not null check(dataset_sha256 ~ '^[0-9a-f]{64}$'),
 label_budget integer not null check(label_budget in (12,24,48)),
 body bytea not null check(octet_length(body) between 1 and 1048576),
 elapsed_ns bigint not null check(elapsed_ns>=0),
 created_at timestamptz not null default now()
);
create index visionforge_tenant_created on visionforge.inspection_run(tenant_id,created_at desc);
alter table visionforge.inspection_run enable row level security;
alter table visionforge.inspection_run force row level security;
revoke all on visionforge.inspection_run from public, anon, authenticated, service_role;
-- Writer authorization/tenant membership, exact hash validation, read role,
-- safe retention, audit and negative RLS tests require separate reviewed migration.
commit;
