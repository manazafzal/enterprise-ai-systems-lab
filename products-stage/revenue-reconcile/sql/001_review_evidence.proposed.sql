-- PROPOSED ONLY. Review identity, RLS, tariff, retention and provider privileges before deployment.
-- Dedicated schema; no operational ledger/posting/reconciliation side effects.
BEGIN;
CREATE SCHEMA revenue_reconcile;
REVOKE ALL ON SCHEMA revenue_reconcile FROM PUBLIC;
CREATE TABLE revenue_reconcile.case_registry (
 tenant uuid NOT NULL, case_id uuid NOT NULL, created_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(tenant,case_id)
);
CREATE TABLE revenue_reconcile.source_document (
 tenant uuid NOT NULL,case_id uuid NOT NULL,document_id uuid NOT NULL,
 source_hash bytea NOT NULL CHECK(octet_length(source_hash)=32),
 format text NOT NULL CHECK(format IN ('json','csv')),
 source_ref text NOT NULL CHECK(length(source_ref)<=200),
 PRIMARY KEY(tenant,case_id,document_id),UNIQUE(tenant,case_id,source_hash),
 FOREIGN KEY(tenant,case_id) REFERENCES revenue_reconcile.case_registry
);
CREATE TABLE revenue_reconcile.source_line (
 tenant uuid NOT NULL,case_id uuid NOT NULL,document_id uuid NOT NULL,line_id text NOT NULL,
 kind text NOT NULL CHECK(kind IN ('PO','RECEIPT','INVOICE','CREDIT')),
 vendor text NOT NULL,currency text NOT NULL CHECK(currency IN ('AUD','USD','EUR')),sku text NOT NULL,unit text NOT NULL CHECK(unit IN ('EA','BOX','KG')),
 qty bigint NOT NULL CHECK(qty BETWEEN 0 AND 1000),unit_cents bigint NOT NULL CHECK(unit_cents BETWEEN 0 AND 10000000),
 total_cents bigint NOT NULL CHECK(total_cents BETWEEN -10000000 AND 10000000),
 page integer NOT NULL CHECK(page>0), x0 integer NOT NULL,y0 integer NOT NULL,x1 integer NOT NULL,y1 integer NOT NULL,
 CHECK(x0>=0 AND y0>=0 AND x1>x0 AND y1>y0),
 CHECK((kind='CREDIT' AND qty=0 AND unit_cents=0 AND total_cents<0) OR (kind<>'CREDIT' AND qty>0 AND total_cents=qty*unit_cents)),
 PRIMARY KEY(tenant,case_id,document_id,line_id),FOREIGN KEY(tenant,case_id,document_id) REFERENCES revenue_reconcile.source_document
);
CREATE TABLE revenue_reconcile.review_run (
 tenant uuid NOT NULL,case_id uuid NOT NULL,run_id uuid NOT NULL,
 evidence_hash bytea NOT NULL CHECK(octet_length(evidence_hash)=32),
 algorithm_version text NOT NULL,decision text NOT NULL CHECK(decision IN ('HOLD','PROPOSE_REVIEW')),
 reason text NOT NULL,packet jsonb NOT NULL CHECK(pg_column_size(packet)<524288),
 PRIMARY KEY(tenant,case_id,run_id), FOREIGN KEY(tenant,case_id) REFERENCES revenue_reconcile.case_registry
);
-- Append-only reviewer disposition (never a payment instruction).
CREATE TABLE revenue_reconcile.review_event (
 tenant uuid NOT NULL,case_id uuid NOT NULL,run_id uuid NOT NULL,event_id uuid NOT NULL,
 actor uuid NOT NULL,disposition text NOT NULL CHECK(disposition IN ('ACCEPT_PROPOSAL','REJECT_PROPOSAL','NEEDS_EVIDENCE')),
 occurred_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(tenant,case_id,run_id,event_id),
 FOREIGN KEY(tenant,case_id,run_id) REFERENCES revenue_reconcile.review_run
);
-- Deny all API access until product-specific trusted tenant role mappings and RPCs reviewed.
-- No auth metadata, caller GUC, raw subject or direct service table grants are installed here.
DO $$ DECLARE n text;BEGIN FOREACH n IN ARRAY ARRAY['case_registry','source_document','source_line','review_run','review_event'] LOOP
 EXECUTE format('ALTER TABLE revenue_reconcile.%I ENABLE ROW LEVEL SECURITY',n);
 EXECUTE format('ALTER TABLE revenue_reconcile.%I FORCE ROW LEVEL SECURITY',n);
 END LOOP;END $$;
REVOKE ALL ON ALL TABLES IN SCHEMA revenue_reconcile FROM PUBLIC;
CREATE FUNCTION revenue_reconcile.reject_mutation() RETURNS trigger LANGUAGE plpgsql SET search_path='' AS $$
 BEGIN RAISE EXCEPTION 'immutable evidence' USING ERRCODE='55000';END $$;
DO $$ DECLARE n text;BEGIN FOREACH n IN ARRAY ARRAY['source_document','source_line','review_run','review_event'] LOOP
 EXECUTE format('CREATE TRIGGER immutable BEFORE UPDATE OR DELETE ON revenue_reconcile.%I FOR EACH ROW EXECUTE FUNCTION revenue_reconcile.reject_mutation()',n);
 EXECUTE format('CREATE TRIGGER no_truncate BEFORE TRUNCATE ON revenue_reconcile.%I FOR EACH STATEMENT EXECUTE FUNCTION revenue_reconcile.reject_mutation()',n);
 END LOOP;END $$;
COMMIT;
