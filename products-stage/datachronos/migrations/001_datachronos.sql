-- DESIGN ONLY: not applied, no shared DB changes. PostgreSQL separate schema.
BEGIN;
CREATE SCHEMA datachronos;
REVOKE ALL ON SCHEMA datachronos FROM PUBLIC;
CREATE TABLE datachronos.snapshot (
 tenant_id uuid NOT NULL, id bigint GENERATED ALWAYS AS IDENTITY, parent_id bigint,
 schema_version smallint NOT NULL CHECK(schema_version IN (1,2)), state text NOT NULL CHECK(state IN('prepared','verified','blocked')),
 source_sha256 text CHECK(source_sha256 ~ '^[a-f0-9]{64}$'),feature_sha256 text CHECK(feature_sha256 ~ '^[a-f0-9]{64}$'),created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(tenant_id,id),FOREIGN KEY(tenant_id,parent_id) REFERENCES datachronos.snapshot(tenant_id,id)
);
CREATE TABLE datachronos.event_revision (
 tenant_id uuid NOT NULL,event_id bigint NOT NULL,account_id bigint NOT NULL, event_day date NOT NULL,amount_cents bigint NOT NULL CHECK(amount_cents>=0),
 valid_from bigint NOT NULL,valid_to bigint,
 PRIMARY KEY(tenant_id,event_id,valid_from),FOREIGN KEY(tenant_id,valid_from) REFERENCES datachronos.snapshot(tenant_id,id),FOREIGN KEY(tenant_id,valid_to) REFERENCES datachronos.snapshot(tenant_id,id),CHECK(valid_to IS NULL OR valid_to>valid_from)
);
CREATE UNIQUE INDEX datachronos_event_current ON datachronos.event_revision(tenant_id,event_id) WHERE valid_to IS NULL;
CREATE INDEX datachronos_event_impact ON datachronos.event_revision(tenant_id,account_id,event_day,valid_from,valid_to);
CREATE TABLE datachronos.feature_revision (
 tenant_id uuid NOT NULL,account_id bigint NOT NULL,event_day date NOT NULL,daily_count bigint NOT NULL,daily_amount bigint NOT NULL,trailing7_count bigint NOT NULL,trailing30_amount bigint NOT NULL,
 valid_from bigint NOT NULL,valid_to bigint,PRIMARY KEY(tenant_id,account_id,event_day,valid_from),
 FOREIGN KEY(tenant_id,valid_from) REFERENCES datachronos.snapshot(tenant_id,id),FOREIGN KEY(tenant_id,valid_to) REFERENCES datachronos.snapshot(tenant_id,id),CHECK(valid_to IS NULL OR valid_to>valid_from)
);
CREATE UNIQUE INDEX datachronos_feature_current ON datachronos.feature_revision(tenant_id,account_id,event_day) WHERE valid_to IS NULL;
CREATE TABLE datachronos.changed_key (
 tenant_id uuid NOT NULL,snapshot_id bigint NOT NULL,event_id bigint NOT NULL,op text NOT NULL CHECK(op IN('insert','update','delete')),old_account bigint,old_day date,new_account bigint,new_day date,
 PRIMARY KEY(tenant_id,snapshot_id,event_id),FOREIGN KEY(tenant_id,snapshot_id) REFERENCES datachronos.snapshot(tenant_id,id)
);
CREATE TABLE datachronos.rebuild_evidence (
 tenant_id uuid NOT NULL,snapshot_id bigint NOT NULL,full_oracle_sha text NOT NULL CHECK(full_oracle_sha ~ '^[a-f0-9]{64}$'), incremental_sha text NOT NULL CHECK(incremental_sha ~ '^[a-f0-9]{64}$'), oracle_equal boolean NOT NULL,
 measurement jsonb NOT NULL, PRIMARY KEY(tenant_id,snapshot_id),FOREIGN KEY(tenant_id,snapshot_id) REFERENCES datachronos.snapshot(tenant_id,id),
 CHECK(NOT oracle_equal OR full_oracle_sha=incremental_sha)
);
ALTER TABLE datachronos.snapshot ENABLE ROW LEVEL SECURITY;ALTER TABLE datachronos.snapshot FORCE ROW LEVEL SECURITY;
ALTER TABLE datachronos.event_revision ENABLE ROW LEVEL SECURITY;ALTER TABLE datachronos.event_revision FORCE ROW LEVEL SECURITY;
ALTER TABLE datachronos.feature_revision ENABLE ROW LEVEL SECURITY;ALTER TABLE datachronos.feature_revision FORCE ROW LEVEL SECURITY;
ALTER TABLE datachronos.changed_key ENABLE ROW LEVEL SECURITY;ALTER TABLE datachronos.changed_key FORCE ROW LEVEL SECURITY;
ALTER TABLE datachronos.rebuild_evidence ENABLE ROW LEVEL SECURITY;ALTER TABLE datachronos.rebuild_evidence FORCE ROW LEVEL SECURITY;
-- Default-deny; no policies or privileges until dedicated identity mapping and RLS tests.
-- Deployment review: serialize tenant commits with advisory transaction lock + compare parent; restrict valid_to updates;
-- review interval exclusion, append-only receipt permissions, resource quotas, retention and safe tenant claims.
ROLLBACK; -- explicit dry-design safeguard
