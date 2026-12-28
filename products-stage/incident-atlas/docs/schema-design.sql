-- PROPOSED ONLY. No execution or migration applied. Schema integrates with shared tenancy
-- only after trusted identity/RLS design review. Example roles and memberships omitted deliberately.
CREATE SCHEMA incident_atlas;
CREATE TABLE incident_atlas.trace_batches (
 tenant_id uuid NOT NULL, batch_id uuid NOT NULL, source_kind text NOT NULL CHECK(source_kind IN ('controlled_fixture','authorized_otel')),
 schema_version text NOT NULL, artifact_sha256 bytea NOT NULL CHECK(octet_length(artifact_sha256)=32),
 received_at timestamptz NOT NULL DEFAULT now(), PRIMARY KEY(tenant_id,batch_id)
);
CREATE TABLE incident_atlas.spans (
 tenant_id uuid NOT NULL, batch_id uuid NOT NULL, trace_id bytea NOT NULL CHECK(octet_length(trace_id)=16),
 span_id bytea NOT NULL CHECK(octet_length(span_id)=8), parent_id bytea CHECK(octet_length(parent_id)=8),
 service text NOT NULL CHECK(length(service) BETWEEN 1 AND 64), operation text NOT NULL CHECK(length(operation) BETWEEN 1 AND 64),
 start_tick bigint NOT NULL CHECK(start_tick>=0), end_tick bigint NOT NULL CHECK(end_tick>start_tick),
 status text NOT NULL CHECK(status IN ('OK','ERROR')), error_type text CHECK(length(error_type)<=64),
 PRIMARY KEY(tenant_id,batch_id,trace_id,span_id), FOREIGN KEY(tenant_id,batch_id) REFERENCES incident_atlas.trace_batches(tenant_id,batch_id),
 CHECK((status='OK' AND error_type IS NULL) OR (status='ERROR' AND error_type IS NOT NULL))
);
-- Missing parents are retained, not FK-enforced, because emitted spans can be incomplete;
-- validate exact parent ID and interval before inference.
CREATE INDEX span_trace ON incident_atlas.spans(tenant_id,batch_id,trace_id,start_tick);
CREATE TABLE incident_atlas.analysis_runs (
 tenant_id uuid NOT NULL, run_id uuid NOT NULL, batch_id uuid NOT NULL, reference_batch_id uuid,
 engine_version text NOT NULL, config_sha256 bytea NOT NULL CHECK(octet_length(config_sha256)=32),
 result_sha256 bytea NOT NULL CHECK(octet_length(result_sha256)=32), status text NOT NULL CHECK(status IN ('HYPOTHESIS','NO_ERROR_OBSERVED','INSUFFICIENT_OR_AMBIGUOUS')),
 result_summary jsonb NOT NULL, PRIMARY KEY(tenant_id,run_id),
 FOREIGN KEY(tenant_id,batch_id) REFERENCES incident_atlas.trace_batches(tenant_id,batch_id),
 FOREIGN KEY(tenant_id,reference_batch_id) REFERENCES incident_atlas.trace_batches(tenant_id,batch_id)
);
ALTER TABLE incident_atlas.trace_batches ENABLE ROW LEVEL SECURITY;
ALTER TABLE incident_atlas.trace_batches FORCE ROW LEVEL SECURITY;
ALTER TABLE incident_atlas.spans ENABLE ROW LEVEL SECURITY;
ALTER TABLE incident_atlas.spans FORCE ROW LEVEL SECURITY;
ALTER TABLE incident_atlas.analysis_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE incident_atlas.analysis_runs FORCE ROW LEVEL SECURITY;
-- Default deny until real JWT membership helper and least-privilege role grants implemented.
REVOKE ALL ON SCHEMA incident_atlas FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA incident_atlas FROM PUBLIC;
