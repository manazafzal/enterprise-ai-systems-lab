-- PROPOSED ONLY. Never run in production without staging identity/grant/runtime review.
-- PostgreSQL 17 + Supabase auth schema assumption; no live migration or privilege proof.
begin;
create schema infermesh;
revoke all on schema infermesh from public;
create table infermesh.memberships (
 tenant_id uuid not null, subject_id uuid not null references auth.users(id),
 role text not null check (role in ('viewer','editor','owner')),
 revoked_at timestamptz, primary key (tenant_id,subject_id)
);
create table infermesh.trace_versions (
 tenant_id uuid not null, trace_id uuid not null, version integer not null check(version>0),
 trace_sha256 bytea not null check(octet_length(trace_sha256)=32),
 bounded_trace jsonb not null check(jsonb_typeof(bounded_trace)='array' and jsonb_array_length(bounded_trace) between 1 and 1000),
 scenario text not null, provenance text not null check(provenance in ('synthetic','authorized_redacted')),
 created_at timestamptz not null default now(),
 primary key(tenant_id,trace_id,version),
 unique(tenant_id,trace_sha256)
);
create table infermesh.simulation_runs (
 tenant_id uuid not null, run_id uuid not null,
 trace_id uuid not null, trace_version integer not null,
 policy text not null check(policy in ('fcfs','shortest','deadline-fair','cache-fair')),
 engine_sha256 bytea not null check(octet_length(engine_sha256)=32),
 config_sha256 bytea not null check(octet_length(config_sha256)=32),
 config jsonb not null, result_sha256 bytea check(octet_length(result_sha256)=32),
 status text not null check(status in ('queued','running','complete','failed')),
 metrics jsonb, event_count integer check(event_count>=0),
 created_at timestamptz not null default now(), completed_at timestamptz,
 primary key(tenant_id,run_id),
 foreign key(tenant_id,trace_id,trace_version) references infermesh.trace_versions(tenant_id,trace_id,version),
 unique(tenant_id,trace_id,trace_version,policy,engine_sha256,config_sha256),
 check(status<>'complete' or (metrics is not null and result_sha256 is not null and completed_at is not null))
);
create table infermesh.request_results (
 tenant_id uuid not null, run_id uuid not null, request_id text not null,
 simulated_tenant text not null, worker_id text not null, arrival_ms integer not null,
 first_token_ms integer not null, completion_ms integer not null, deadline_ms integer not null,
 prefix_cached_tokens integer not null check(prefix_cached_tokens>=0),
 prompt_tokens integer not null check(prompt_tokens>0),
 output_tokens integer not null check(output_tokens>0),
 primary key(tenant_id,run_id,request_id),
 foreign key(tenant_id,run_id) references infermesh.simulation_runs(tenant_id,run_id),
 check(arrival_ms<=first_token_ms and first_token_ms<=completion_ms and deadline_ms>arrival_ms and prefix_cached_tokens<=prompt_tokens)
);
create table infermesh.event_segments (
 tenant_id uuid not null, run_id uuid not null, segment_id integer not null check(segment_id>=0),
 first_event integer not null check(first_event>=0), last_event integer not null check(last_event>=first_event),
 artifact_sha256 bytea not null check(octet_length(artifact_sha256)=32),
 artifact_ref text not null check(length(artifact_ref) between 1 and 256),
 primary key(tenant_id,run_id,segment_id),
 foreign key(tenant_id,run_id) references infermesh.simulation_runs(tenant_id,run_id)
);
create table infermesh.cpu_measurements (
 tenant_id uuid not null, probe_id uuid not null, sample_id integer not null check(sample_id>=0),
 model_label text not null, host_descriptor jsonb not null, model_sha256 bytea not null check(octet_length(model_sha256)=32),
 context_tokens integer not null check(context_tokens>0), repeat_index integer not null check(repeat_index>=0),
 phase text not null check(phase in ('full_prefill','cached_suffix','one_decode_token')),
 elapsed_ns bigint not null check(elapsed_ns>0), created_at timestamptz not null default now(),
 primary key(tenant_id,probe_id,sample_id)
);
-- Role assignment is an owner's onboarding operation; authenticated readers cannot create membership.
alter table infermesh.memberships enable row level security;
alter table infermesh.memberships force row level security;
create policy own_membership_select on infermesh.memberships for select to authenticated using(subject_id=auth.uid() and revoked_at is null);
do $$
declare t text;
begin
 foreach t in array array['trace_versions','simulation_runs','request_results','event_segments','cpu_measurements'] loop
  execute format('alter table infermesh.%I enable row level security',t);
  execute format('alter table infermesh.%I force row level security',t);
  execute format('create policy tenant_read on infermesh.%I for select to authenticated using (exists(select 1 from infermesh.memberships m where m.tenant_id=%I.tenant_id and m.subject_id=auth.uid() and m.revoked_at is null))',t,t);
 end loop;
end $$;
revoke all on all tables in schema infermesh from public, anon, authenticated;
grant usage on schema infermesh to authenticated;
grant select on infermesh.memberships,infermesh.trace_versions,infermesh.simulation_runs,infermesh.request_results,infermesh.event_segments,infermesh.cpu_measurements to authenticated;
-- NO write grants or RPCs in this proposal. Privileged executor, authenticated claim checks,
-- state transition/append-only guards and immutable artifact policy require a separately reviewed migration.
commit;
