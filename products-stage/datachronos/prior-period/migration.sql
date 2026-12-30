-- Isolated synthetic journal: no financial system calls or updates to frozen v3.
BEGIN;
CREATE SCHEMA portfolio_v3_chronos_adjustment;
REVOKE ALL ON SCHEMA portfolio_v3_chronos_adjustment FROM PUBLIC;
SET LOCAL search_path=portfolio_v3_chronos_adjustment,pg_catalog;
CREATE TABLE account (
 id text PRIMARY KEY, currency text NOT NULL CHECK(currency='GBP'),
 sealed_through date NOT NULL, control_account text NOT NULL UNIQUE,
 CHECK(id<>control_account)
);
CREATE TABLE original (
 id text PRIMARY KEY, account text NOT NULL REFERENCES account,
 effective_on date NOT NULL, recorded_at timestamptz NOT NULL,
 amount_minor bigint NOT NULL CHECK(amount_minor BETWEEN -1000000000000 AND 1000000000000)
);
CREATE TABLE head (singleton boolean PRIMARY KEY CHECK(singleton),version bigint NOT NULL CHECK(version>=0));
CREATE TABLE adjustment (
 version bigint PRIMARY KEY, request_key text NOT NULL UNIQUE,
 request_hash text NOT NULL CHECK(length(request_hash)=64),
 original_id text NOT NULL UNIQUE REFERENCES original, account text NOT NULL REFERENCES account,
 effective_on date NOT NULL, adjusts_day date NOT NULL CHECK(adjusts_day<effective_on),
 known_at timestamptz NOT NULL UNIQUE, currency text NOT NULL CHECK(currency='GBP'),
 delta_minor bigint NOT NULL CHECK(delta_minor BETWEEN -1000000000000 AND 1000000000000 AND delta_minor<>0)
);
CREATE TABLE posting (
 version bigint NOT NULL REFERENCES adjustment, leg text NOT NULL CHECK(leg IN ('expense','control')),
 account text NOT NULL, amount_minor bigint NOT NULL, PRIMARY KEY(version,leg)
);
CREATE TABLE outbox (
 version bigint PRIMARY KEY REFERENCES adjustment, topic text NOT NULL CHECK(topic='synthetic.prior_period_adjustment'),
 payload jsonb NOT NULL
);
CREATE FUNCTION immutable() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN RAISE EXCEPTION 'immutable journal'; END $$;
CREATE TRIGGER immutable_account BEFORE UPDATE OR DELETE ON account FOR EACH ROW EXECUTE FUNCTION immutable();
CREATE TRIGGER immutable_original BEFORE UPDATE OR DELETE ON original FOR EACH ROW EXECUTE FUNCTION immutable();
CREATE TRIGGER immutable_adjustment BEFORE UPDATE OR DELETE ON adjustment FOR EACH ROW EXECUTE FUNCTION immutable();
CREATE TRIGGER immutable_posting BEFORE UPDATE OR DELETE ON posting FOR EACH ROW EXECUTE FUNCTION immutable();
CREATE TRIGGER immutable_outbox BEFORE UPDATE OR DELETE ON outbox FOR EACH ROW EXECUTE FUNCTION immutable();
CREATE FUNCTION apply_adjustment(k text,parent bigint,ref text,post_day date,known timestamptz,ccy text,delta bigint)
RETURNS jsonb LANGUAGE plpgsql SET search_path=portfolio_v3_chronos_adjustment,pg_catalog AS $$
DECLARE h bigint; prior adjustment%ROWTYPE; o original%ROWTYPE; a account%ROWTYPE; digest text; v bigint;
BEGIN
 IF k IS NULL OR k !~ '^[A-Za-z0-9_-]{8,96}$' OR parent IS NULL OR parent<0 OR ref IS NULL OR ref !~ '^fixture-[A-Za-z0-9_-]{1,64}$' OR post_day IS NULL OR known IS NULL OR ccy IS DISTINCT FROM 'GBP' OR delta IS NULL OR delta=0 OR delta NOT BETWEEN -1000000000000 AND 1000000000000 THEN RAISE EXCEPTION 'invalid typed adjustment'; END IF;
 digest:=encode(sha256(convert_to(jsonb_build_object('parent',parent,'original',ref,'effective_on',post_day,'known_at',known AT TIME ZONE 'UTC','currency',ccy,'delta_minor',delta)::text,'UTF8')),'hex');
 SELECT version INTO STRICT h FROM head WHERE singleton FOR UPDATE;
 SELECT * INTO prior FROM adjustment WHERE request_key=k;
 IF FOUND THEN
   IF prior.request_hash<>digest THEN RAISE EXCEPTION 'idempotency conflict'; END IF;
   RETURN jsonb_build_object('version',prior.version,'status','IDEMPOTENT_REPLAY');
 END IF;
 IF h<>parent THEN RAISE EXCEPTION 'stale parent'; END IF;
 SELECT * INTO STRICT o FROM original WHERE id=ref;
 SELECT * INTO STRICT a FROM account WHERE id=o.account;
 IF ccy<>a.currency OR o.effective_on>a.sealed_through OR post_day<=a.sealed_through OR known<=o.recorded_at OR (known AT TIME ZONE 'UTC')::date<post_day OR known<=coalesce((SELECT max(known_at) FROM adjustment),'-infinity'::timestamptz) THEN RAISE EXCEPTION 'sealed or invalid temporal/currency policy'; END IF;
 IF EXISTS(SELECT 1 FROM adjustment WHERE original_id=ref) THEN RAISE EXCEPTION 'original already adjusted'; END IF;
 v:=h+1;
 INSERT INTO adjustment VALUES(v,k,digest,ref,a.id,post_day,o.effective_on,known,ccy,delta);
 INSERT INTO posting VALUES(v,'expense',a.id,delta),(v,'control',a.control_account,-delta);
 INSERT INTO outbox VALUES(v,'synthetic.prior_period_adjustment',jsonb_build_object('version',v,'original_id',ref,'effective_on',post_day,'adjusts_day',o.effective_on,'currency',ccy,'delta_minor',delta::text,'request_hash',digest));
 UPDATE head SET version=v WHERE singleton;
 RETURN jsonb_build_object('version',v,'status','POSTED_SYNTHETIC','delta_minor',delta::text);
END $$;
CREATE FUNCTION as_of(t date,k timestamptz)
RETURNS TABLE(account_id text,currency text,amount_minor numeric) LANGUAGE sql STABLE SET search_path=portfolio_v3_chronos_adjustment,pg_catalog AS $$
 WITH legs AS (
 SELECT o.account::text aid,a.currency::text ccy,o.amount_minor amt FROM original o JOIN account a ON a.id=o.account WHERE o.effective_on<=t AND o.recorded_at<=k
 UNION ALL SELECT a.control_account,a.currency,-o.amount_minor FROM original o JOIN account a ON a.id=o.account WHERE o.effective_on<=t AND o.recorded_at<=k
 UNION ALL SELECT p.account,j.currency,p.amount_minor FROM posting p JOIN adjustment j USING(version) WHERE j.effective_on<=t AND j.known_at<=k
 ) SELECT aid,ccy,sum(amt) FROM legs GROUP BY aid,ccy ORDER BY aid,ccy;
$$;
INSERT INTO account VALUES('expense-travel','GBP','2025-12-31','clearing-travel'),('expense-supply','GBP','2026-01-31','clearing-supply');
INSERT INTO original VALUES('fixture-1','expense-travel','2025-12-12','2026-01-01 00:00:00+00',100000),('fixture-2','expense-travel','2025-12-20','2026-01-01 00:00:00+00',40000),('fixture-3','expense-supply','2026-01-20','2026-02-01 00:00:00+00',80000);
INSERT INTO head VALUES(true,0);
ALTER TABLE account ENABLE ROW LEVEL SECURITY;
ALTER TABLE original ENABLE ROW LEVEL SECURITY;
ALTER TABLE head ENABLE ROW LEVEL SECURITY;
ALTER TABLE adjustment ENABLE ROW LEVEL SECURITY;
ALTER TABLE posting ENABLE ROW LEVEL SECURITY;
ALTER TABLE outbox ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON ALL TABLES IN SCHEMA portfolio_v3_chronos_adjustment FROM PUBLIC,anon,authenticated,service_role;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA portfolio_v3_chronos_adjustment FROM PUBLIC,anon,authenticated,service_role;
REVOKE ALL ON SCHEMA portfolio_v3_chronos_adjustment FROM anon,authenticated,service_role;
COMMIT;
