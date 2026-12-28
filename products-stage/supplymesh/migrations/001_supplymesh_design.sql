-- DESIGN ONLY. Not executed. Requires audited auth.uid() gateway and verified membership.
-- Role supplymesh_worker must be NOLOGIN/least privilege; never expose privileged keys.
-- All numerical lots/money in persisted snapshots fixed decimal; optimization output floats
-- remain proposed quantities until business unit/rounding rules revalidated.
BEGIN;
CREATE SCHEMA supplymesh;
REVOKE ALL ON SCHEMA supplymesh FROM PUBLIC;
CREATE TABLE supplymesh.tenant(id uuid PRIMARY KEY);
CREATE TABLE supplymesh.member(tenant uuid REFERENCES supplymesh.tenant(id), subject uuid, role text CHECK(role IN('planner','reviewer','reader')), active boolean NOT NULL DEFAULT true, PRIMARY KEY(tenant,subject));
CREATE TABLE supplymesh.snapshot(
 tenant uuid NOT NULL REFERENCES supplymesh.tenant(id), id uuid NOT NULL, sha256 bytea NOT NULL CHECK(octet_length(sha256)=32),
 source_kind text NOT NULL CHECK(source_kind IN('synthetic','official-public','permissioned')), source_url text, captured_at timestamptz NOT NULL,
 currency text CHECK(currency='USD'), unit text CHECK(unit='lot'), manifest jsonb NOT NULL,
 PRIMARY KEY(tenant,id), UNIQUE(tenant,id,sha256), CHECK(octet_length(manifest::text)<=262144));
CREATE TABLE supplymesh.run(
 tenant uuid NOT NULL, id uuid NOT NULL, snapshot uuid NOT NULL, source_digest bytea NOT NULL, actor uuid NOT NULL,
 risk numeric NOT NULL CHECK(risk BETWEEN 0 AND 1), service_floor numeric NOT NULL CHECK(service_floor BETWEEN 0 AND 1),
 engine_version text NOT NULL, state text NOT NULL CHECK(state IN('queued','running','optimal','infeasible','unsolved','review','cancelled')),
 attempt integer NOT NULL DEFAULT 0 CHECK(attempt BETWEEN 0 AND 3), created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(tenant,id), FOREIGN KEY(tenant,snapshot,source_digest) REFERENCES supplymesh.snapshot(tenant,id,sha256),
 FOREIGN KEY(tenant,actor) REFERENCES supplymesh.member(tenant,subject));
CREATE TABLE supplymesh.result(
 tenant uuid NOT NULL, run uuid NOT NULL, digest bytea NOT NULL CHECK(octet_length(digest)=32),
 summary jsonb NOT NULL CHECK(octet_length(summary::text)<=65536), artifact_uri text NOT NULL,
 PRIMARY KEY(tenant,run), UNIQUE(tenant,run,digest), FOREIGN KEY(tenant,run) REFERENCES supplymesh.run(tenant,id));
CREATE TABLE supplymesh.review(
 tenant uuid NOT NULL, run uuid NOT NULL, digest bytea NOT NULL, reviewer uuid NOT NULL, decision text NOT NULL CHECK(decision IN('accept_for_planning','reject')),
 reviewed_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(tenant,run,reviewer), FOREIGN KEY(tenant,run,digest) REFERENCES supplymesh.result(tenant,run,digest), FOREIGN KEY(tenant,reviewer) REFERENCES supplymesh.member(tenant,subject));
CREATE TABLE supplymesh.job(
 tenant uuid NOT NULL, run uuid NOT NULL, lease_id uuid, lease_until timestamptz, attempts integer NOT NULL DEFAULT 0 CHECK(attempts BETWEEN 0 AND 3),
 PRIMARY KEY(tenant,run), FOREIGN KEY(tenant,run) REFERENCES supplymesh.run(tenant,id));
DO $$ DECLARE t text; BEGIN FOREACH t IN ARRAY ARRAY['tenant','member','snapshot','run','result','review','job'] LOOP
 EXECUTE format('ALTER TABLE supplymesh.%I ENABLE ROW LEVEL SECURITY',t);
 EXECUTE format('ALTER TABLE supplymesh.%I FORCE ROW LEVEL SECURITY',t);
 EXECUTE format('REVOKE ALL ON supplymesh.%I FROM PUBLIC',t);
 END LOOP; END $$;
-- Fail closed: NO API grants or policies yet. Next reviewed migration creates internal scoped
-- no-login owner, membership predicate using auth.uid(), scoped reader policies (not row
-- metadata alone), security-definer RPC fixed search_path and individual EXECUTE grants.
-- issue_run locks authoritative membership/snapshot and inserts run+job atomically;
-- bounded claim-job lease, result CAS with lease/version, append-only result/snapshot,
-- reviewer distinct from planner, authorized current membership at approval. No PO or supplier
-- dispatch table or external purchasing integration; accept_for_planning is not purchase.
COMMIT;
