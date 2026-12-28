-- Proposed only, never applied. Auth and role tests required before any staging.
CREATE SCHEMA dispute_trace;
CREATE TABLE dispute_trace.policies (
 tenant_id uuid NOT NULL, version_id uuid NOT NULL, policy_version text NOT NULL,
 effective_from timestamptz NOT NULL,effective_until timestamptz NOT NULL,
 window_hours int NOT NULL CHECK(window_hours BETWEEN 1 AND 168), window_basis text NOT NULL CHECK(window_basis='latest_material_ai_answer'), policy_sha256 bytea NOT NULL CHECK(octet_length(policy_sha256)=32),
 PRIMARY KEY(tenant_id,version_id), CHECK(effective_until>effective_from)
);
CREATE TABLE dispute_trace.cases (
 tenant_id uuid NOT NULL,case_id uuid NOT NULL,version_id uuid NOT NULL,
 conversation_ref text NOT NULL CHECK(length(conversation_ref)<=64),
 snapshot_through timestamptz NOT NULL,observed_at timestamptz NOT NULL,
 snapshot_sha256 bytea NOT NULL CHECK(octet_length(snapshot_sha256)=32),
 PRIMARY KEY(tenant_id,case_id), FOREIGN KEY(tenant_id,version_id) REFERENCES dispute_trace.policies(tenant_id,version_id),
 CHECK(snapshot_through<=observed_at)
);
CREATE TABLE dispute_trace.events (
 tenant_id uuid NOT NULL,case_id uuid NOT NULL,event_id text NOT NULL CHECK(length(event_id)<=64),
 observed_time timestamptz NOT NULL,event_type text NOT NULL,
 normalized_metadata jsonb NOT NULL,event_sha256 bytea NOT NULL CHECK(octet_length(event_sha256)=32),
 PRIMARY KEY(tenant_id,case_id,event_id), FOREIGN KEY(tenant_id,case_id) REFERENCES dispute_trace.cases(tenant_id,case_id)
);
CREATE INDEX events_time ON dispute_trace.events(tenant_id,case_id,observed_time);
CREATE TABLE dispute_trace.review_packets (
 tenant_id uuid NOT NULL,run_id uuid NOT NULL,case_id uuid NOT NULL,engine_version text NOT NULL,
 packet_sha256 bytea NOT NULL CHECK(octet_length(packet_sha256)=32),evidence_summary jsonb NOT NULL,
 PRIMARY KEY(tenant_id,run_id), FOREIGN KEY(tenant_id,case_id) REFERENCES dispute_trace.cases(tenant_id,case_id)
);
ALTER TABLE dispute_trace.policies ENABLE ROW LEVEL SECURITY;
ALTER TABLE dispute_trace.policies FORCE ROW LEVEL SECURITY;
ALTER TABLE dispute_trace.cases ENABLE ROW LEVEL SECURITY;
ALTER TABLE dispute_trace.cases FORCE ROW LEVEL SECURITY;
ALTER TABLE dispute_trace.events ENABLE ROW LEVEL SECURITY;
ALTER TABLE dispute_trace.events FORCE ROW LEVEL SECURITY;
ALTER TABLE dispute_trace.review_packets ENABLE ROW LEVEL SECURITY;
ALTER TABLE dispute_trace.review_packets FORCE ROW LEVEL SECURITY;
REVOKE ALL ON SCHEMA dispute_trace FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA dispute_trace FROM PUBLIC;
-- Default deny only. Reviewed JWT-backed tenant membership, per-role narrow grants,
-- append-only source/version policies, deletion/retention and review state machine still required.
