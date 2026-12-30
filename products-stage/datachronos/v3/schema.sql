-- Additive isolated study. All source data are public or labelled synthetic.
CREATE SCHEMA portfolio_v3_chronos;
REVOKE ALL ON SCHEMA portfolio_v3_chronos FROM PUBLIC;
CREATE TABLE portfolio_v3_chronos.manifest(singleton boolean PRIMARY KEY CHECK(singleton),data jsonb NOT NULL);
CREATE TABLE portfolio_v3_chronos.source_row(
 event_id text PRIMARY KEY,source_ordinal integer NOT NULL UNIQUE CHECK(source_ordinal>=2),
 effective_on date NOT NULL,account text NOT NULL,expense_type text NOT NULL,
 amount_pence bigint NOT NULL CHECK(amount_pence BETWEEN -1000000000000 AND 1000000000000)
);
CREATE TABLE portfolio_v3_chronos.batch(
 version bigint PRIMARY KEY,request_key text UNIQUE NOT NULL,request_hash text NOT NULL,
 kind text NOT NULL CHECK(kind IN ('PUBLIC_SOURCE_BASELINE','SYNTHETIC_CORRECTION')),
 recorded_at timestamptz NOT NULL UNIQUE
);
CREATE TABLE portfolio_v3_chronos.head(singleton boolean PRIMARY KEY CHECK(singleton),version bigint NOT NULL REFERENCES portfolio_v3_chronos.batch);
CREATE TABLE portfolio_v3_chronos.revision(
 event_id text NOT NULL,version bigint NOT NULL REFERENCES portfolio_v3_chronos.batch,
 supersedes_version bigint,
 source_ordinal integer REFERENCES portfolio_v3_chronos.source_row(source_ordinal),
 effective_on date,account text,amount_pence bigint,tombstone boolean NOT NULL,
 PRIMARY KEY(event_id,version),
 FOREIGN KEY(event_id,supersedes_version) REFERENCES portfolio_v3_chronos.revision(event_id,version),
 CHECK(supersedes_version IS NULL OR supersedes_version<version),
 CHECK((tombstone AND effective_on IS NULL AND account IS NULL AND amount_pence IS NULL) OR
       (NOT tombstone AND effective_on IS NOT NULL AND account IS NOT NULL AND amount_pence IS NOT NULL AND amount_pence BETWEEN -1000000000000 AND 1000000000000))
);
CREATE INDEX chronos_revision_history ON portfolio_v3_chronos.revision(event_id,version DESC);
CREATE TABLE portfolio_v3_chronos.daily_balance(
 account text NOT NULL,effective_on date NOT NULL,event_count integer NOT NULL CHECK(event_count>=0),
 amount_pence bigint NOT NULL,PRIMARY KEY(account,effective_on)
);
CREATE TABLE portfolio_v3_chronos.account_digest(
 version bigint NOT NULL REFERENCES portfolio_v3_chronos.batch,account text NOT NULL,digest text NOT NULL,PRIMARY KEY(version,account)
);
CREATE TABLE portfolio_v3_chronos.audit(
 version bigint NOT NULL REFERENCES portfolio_v3_chronos.batch,checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 mismatched_keys bigint NOT NULL,incorrect_digests bigint NOT NULL,result text NOT NULL CHECK(result IN ('PASS','FAIL')),
 PRIMARY KEY(version,checked_at)
);
-- Audit history cannot be rewritten through the runtime API. This trigger also prevents accidental owner-level row mutation.
CREATE FUNCTION portfolio_v3_chronos.immutable() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN RAISE EXCEPTION 'immutable ledger row'; END $$;
CREATE TRIGGER source_immutable BEFORE UPDATE OR DELETE ON portfolio_v3_chronos.source_row FOR EACH ROW EXECUTE FUNCTION portfolio_v3_chronos.immutable();
CREATE TRIGGER revision_immutable BEFORE UPDATE OR DELETE ON portfolio_v3_chronos.revision FOR EACH ROW EXECUTE FUNCTION portfolio_v3_chronos.immutable();
CREATE TRIGGER batch_immutable BEFORE UPDATE OR DELETE ON portfolio_v3_chronos.batch FOR EACH ROW EXECUTE FUNCTION portfolio_v3_chronos.immutable();
CREATE TRIGGER digest_immutable BEFORE UPDATE OR DELETE ON portfolio_v3_chronos.account_digest FOR EACH ROW EXECUTE FUNCTION portfolio_v3_chronos.immutable();
CREATE TRIGGER audit_immutable BEFORE UPDATE OR DELETE ON portfolio_v3_chronos.audit FOR EACH ROW EXECUTE FUNCTION portfolio_v3_chronos.immutable();
CREATE TRIGGER manifest_immutable BEFORE UPDATE OR DELETE ON portfolio_v3_chronos.manifest FOR EACH ROW EXECUTE FUNCTION portfolio_v3_chronos.immutable();
CREATE FUNCTION portfolio_v3_chronos.current_digest(p_account text) RETURNS text LANGUAGE sql STABLE SET search_path=pg_catalog AS $$
 SELECT encode(sha256(convert_to(coalesce(string_agg(effective_on::text||'|'||event_count::text||'|'||amount_pence::text,E'\n' ORDER BY effective_on),''),'UTF8')),'hex')
 FROM portfolio_v3_chronos.daily_balance WHERE account=p_account AND event_count>0;
$$;
CREATE FUNCTION portfolio_v3_chronos.apply_batch(p_key text,p_parent bigint,p_recorded timestamptz,p_events jsonb,p_treatment text DEFAULT 'DENY_CLOSED_PERIOD') RETURNS jsonb
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE h bigint; v bigint; prev_ts timestamptz; req_hash text; previous record; item jsonb; old record; old_exists boolean;
 eid text; op text; a text; d date; m bigint; s integer; touched text[]:=ARRAY[]::text[]; acct text;
BEGIN
 -- December 2025 is closed for this study; only a separately labelled synthetic restatement overlay may be recorded.
 IF p_treatment IS DISTINCT FROM 'SYNTHETIC_RESTATEMENT' THEN RAISE EXCEPTION 'closed period: explicit synthetic restatement required'; END IF;
 IF p_key IS NULL OR p_key !~ '^[A-Za-z0-9_-]{8,96}$' OR p_parent IS NULL OR p_recorded IS NULL OR NOT isfinite(p_recorded) OR p_events IS NULL OR jsonb_typeof(p_events)<>'array' THEN RAISE EXCEPTION 'invalid batch'; END IF;
 IF jsonb_array_length(p_events)<1 OR jsonb_array_length(p_events)>100 OR octet_length(p_events::text)>65536 THEN RAISE EXCEPTION 'bounded batch required'; END IF;
 req_hash:=encode(sha256(convert_to(jsonb_build_object('parent',p_parent,'recorded',p_recorded AT TIME ZONE 'UTC','events',p_events,'treatment',p_treatment)::text,'UTF8')),'hex');
 -- Serialize the head and all old-row reads as part of the same transaction.
 SELECT version INTO STRICT h FROM portfolio_v3_chronos.head WHERE singleton FOR UPDATE;
 SELECT * INTO previous FROM portfolio_v3_chronos.batch WHERE request_key=p_key;
 IF FOUND THEN
   IF previous.request_hash<>req_hash THEN RAISE EXCEPTION 'idempotency conflict'; END IF;
   RETURN jsonb_build_object('version',previous.version,'status','IDEMPOTENT_REPLAY');
 END IF;
 IF h<>p_parent THEN RAISE EXCEPTION 'stale parent'; END IF;
 IF EXISTS(SELECT 1 FROM portfolio_v3_chronos.audit WHERE result='FAIL') THEN RAISE EXCEPTION 'failed audit; reconciliation required'; END IF;
 IF h-(SELECT coalesce(max(version),0) FROM portfolio_v3_chronos.audit WHERE result='PASS')>=8 THEN RAISE EXCEPTION 'audit backlog limit'; END IF;
 SELECT recorded_at INTO STRICT prev_ts FROM portfolio_v3_chronos.batch WHERE version=h;
 IF p_recorded<=prev_ts THEN RAISE EXCEPTION 'nonmonotonic recorded time'; END IF;
 IF (SELECT count(DISTINCT value->>'event_id') FROM jsonb_array_elements(p_events))<>jsonb_array_length(p_events) THEN RAISE EXCEPTION 'duplicate or missing event identity';END IF;
 v:=h+1;
 INSERT INTO portfolio_v3_chronos.batch VALUES(v,p_key,req_hash,'SYNTHETIC_CORRECTION',p_recorded);
 FOR item IN SELECT value FROM jsonb_array_elements(p_events) LOOP
   IF jsonb_typeof(item) IS DISTINCT FROM 'object' OR coalesce(item->>'event_id','') !~ '^(dft-row-[0-9]+|synthetic-[A-Za-z0-9_-]{1,64})$' OR coalesce(item->>'op','') NOT IN ('insert','update','delete') THEN RAISE EXCEPTION 'invalid change';END IF;
   eid:=item->>'event_id';op:=item->>'op';
   SELECT * INTO old FROM portfolio_v3_chronos.revision WHERE event_id=eid ORDER BY version DESC LIMIT 1;
   old_exists:=FOUND AND NOT old.tombstone;
   IF (op='insert' AND (FOUND OR eid NOT LIKE 'synthetic-%')) OR (op<>'insert' AND NOT old_exists) THEN RAISE EXCEPTION 'invalid event lineage'; END IF;
   IF op='delete' THEN
     IF item - ARRAY['event_id','op'] <> '{}'::jsonb THEN RAISE EXCEPTION 'unknown delete keys';END IF;
     a:=NULL;d:=NULL;m:=NULL;
   ELSE
     IF item - ARRAY['event_id','op','account','effective_on','amount_pence'] <> '{}'::jsonb OR jsonb_typeof(item->'account') IS DISTINCT FROM 'string' OR jsonb_typeof(item->'effective_on') IS DISTINCT FROM 'string' OR jsonb_typeof(item->'amount_pence') IS DISTINCT FROM 'number' OR (item->>'amount_pence') !~ '^-?[0-9]{1,13}$' OR (item->>'effective_on') !~ '^2025-12-[0-9]{2}$' THEN RAISE EXCEPTION 'typed correction required';END IF;
     a:=item->>'account';d:=(item->>'effective_on')::date;m:=(item->>'amount_pence')::bigint;
     IF NOT EXISTS(SELECT 1 FROM portfolio_v3_chronos.source_row WHERE account=a) OR abs(m)>1000000000000 THEN RAISE EXCEPTION 'account or amount out of scope'; END IF;
   END IF;
   s:=CASE WHEN old_exists THEN old.source_ordinal ELSE NULL END;
   IF old_exists THEN
     UPDATE portfolio_v3_chronos.daily_balance SET event_count=event_count-1,amount_pence=amount_pence-old.amount_pence WHERE account=old.account AND effective_on=old.effective_on;
     IF NOT FOUND THEN RAISE EXCEPTION 'old balance missing'; END IF;
     touched:=array_append(touched,old.account);
   END IF;
   IF op<>'delete' THEN
     INSERT INTO portfolio_v3_chronos.daily_balance VALUES(a,d,1,m) ON CONFLICT(account,effective_on) DO UPDATE SET event_count=portfolio_v3_chronos.daily_balance.event_count+1,amount_pence=portfolio_v3_chronos.daily_balance.amount_pence+excluded.amount_pence;
     touched:=array_append(touched,a);
   END IF;
   INSERT INTO portfolio_v3_chronos.revision VALUES(eid,v,CASE WHEN old_exists THEN old.version ELSE NULL END,s,d,a,m,op='delete');
 END LOOP;
 DELETE FROM portfolio_v3_chronos.daily_balance WHERE event_count=0 AND amount_pence=0;
 FOR acct IN SELECT DISTINCT x FROM unnest(touched) x LOOP
   INSERT INTO portfolio_v3_chronos.account_digest VALUES(v,acct,portfolio_v3_chronos.current_digest(acct));
 END LOOP;
 UPDATE portfolio_v3_chronos.head SET version=v WHERE singleton;
 RETURN jsonb_build_object('version',v,'status','PENDING_INDEPENDENT_AUDIT','affected_accounts',(SELECT count(DISTINCT x) FROM unnest(touched) x));
END $$;
-- Full independent reconstruction with ROW_NUMBER; latest revision by recorded/version time then effective day.
CREATE FUNCTION portfolio_v3_chronos.full_rebuild(p_known timestamptz,p_effective date)
RETURNS TABLE(account text,effective_on date,event_count bigint,amount_pence numeric)
LANGUAGE sql STABLE SET search_path=pg_catalog AS $$
 WITH ordered AS (
   SELECT r.*,row_number() OVER(PARTITION BY r.event_id ORDER BY b.recorded_at DESC,r.version DESC) AS rn
   FROM portfolio_v3_chronos.revision r JOIN portfolio_v3_chronos.batch b ON b.version=r.version
   WHERE b.recorded_at<=p_known
 ) SELECT o.account,o.effective_on,count(*),sum(o.amount_pence) FROM ordered o
   WHERE o.rn=1 AND NOT o.tombstone AND o.effective_on<=p_effective GROUP BY o.account,o.effective_on ORDER BY o.account,o.effective_on;
$$;
CREATE FUNCTION portfolio_v3_chronos.audit_head() RETURNS jsonb LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE h bigint; known timestamptz; bad bigint; dig bigint; status text;
BEGIN
 SELECT version INTO STRICT h FROM portfolio_v3_chronos.head WHERE singleton FOR UPDATE;
 SELECT recorded_at INTO STRICT known FROM portfolio_v3_chronos.batch WHERE version=h;
 WITH rebuilt AS (SELECT * FROM portfolio_v3_chronos.full_rebuild(known,'2025-12-31'))
 SELECT count(*) INTO bad FROM rebuilt r FULL JOIN portfolio_v3_chronos.daily_balance d USING(account,effective_on)
 WHERE r.event_count IS DISTINCT FROM d.event_count OR r.amount_pence IS DISTINCT FROM d.amount_pence;
 WITH accounts AS (SELECT DISTINCT account FROM portfolio_v3_chronos.source_row),
 latest AS (SELECT DISTINCT ON(account) account,digest FROM portfolio_v3_chronos.account_digest WHERE version<=h ORDER BY account,version DESC)
 SELECT count(*) INTO dig FROM accounts a LEFT JOIN latest l USING(account) WHERE l.digest IS DISTINCT FROM portfolio_v3_chronos.current_digest(a.account);
 status:=CASE WHEN bad=0 AND dig=0 THEN 'PASS' ELSE 'FAIL' END;
 INSERT INTO portfolio_v3_chronos.audit(version,mismatched_keys,incorrect_digests,result) VALUES(h,bad,dig,status);
 RETURN jsonb_build_object('version',h,'mismatched_keys',bad,'incorrect_digests',dig,'status',status);
END $$;
-- Curated public demo reads fixed snapshots only; never returns customer or arbitrary input data.
CREATE FUNCTION public.portfolio_v3_chronos_demo(p_view text) RETURNS jsonb LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE h bigint; known timestamptz; chosen bigint; version0 timestamptz; baseline_total numeric; summary jsonb; audits jsonb;
BEGIN
 IF p_view IS NULL OR p_view NOT IN ('baseline','corrected') THEN RAISE EXCEPTION 'unknown curated view'; END IF;
 chosen:=CASE WHEN p_view='baseline' THEN 0 ELSE 1 END;
 SELECT version INTO STRICT h FROM portfolio_v3_chronos.head WHERE singleton;
 IF h<chosen THEN RAISE EXCEPTION 'curated snapshot unavailable';END IF;
 SELECT recorded_at INTO STRICT known FROM portfolio_v3_chronos.batch WHERE version=chosen;
 SELECT recorded_at INTO STRICT version0 FROM portfolio_v3_chronos.batch WHERE version=0;
 SELECT sum(amount_pence) INTO baseline_total FROM portfolio_v3_chronos.source_row;
 SELECT jsonb_build_object('events',coalesce(sum(event_count),0),'amount_pence',coalesce(sum(amount_pence),0)::text,'accounts',count(DISTINCT account),'daily_keys',count(*),'account_totals',
 (SELECT jsonb_agg(x ORDER BY x->>'account') FROM (SELECT jsonb_build_object('account',account,'events',sum(event_count),'amount_pence',sum(amount_pence)::text) x FROM portfolio_v3_chronos.full_rebuild(known,'2025-12-31') GROUP BY account) q),
 'daily_totals',(SELECT jsonb_agg(x ORDER BY x->>'effective_on') FROM (SELECT jsonb_build_object('effective_on',effective_on,'events',sum(event_count),'amount_pence',sum(amount_pence)::text) x FROM portfolio_v3_chronos.full_rebuild(known,'2025-12-31') GROUP BY effective_on) q))
 INTO summary FROM portfolio_v3_chronos.full_rebuild(known,'2025-12-31');
 SELECT jsonb_agg(jsonb_build_object('version',version,'mismatched_keys',mismatched_keys,'incorrect_digests',incorrect_digests,'result',result) ORDER BY version,checked_at) INTO audits FROM (SELECT * FROM portfolio_v3_chronos.audit WHERE version<=chosen ORDER BY version DESC,checked_at DESC LIMIT 10) q;
 RETURN jsonb_build_object('study','DataChronos v3','view',p_view,'version',chosen,'recorded_at',known,'effective_through','2025-12-31','currency','GBP','minor_unit','pence','source',(SELECT data FROM portfolio_v3_chronos.manifest WHERE singleton),'baseline_amount_pence',baseline_total::text,'summary',summary,'audit',coalesce(audits,'[]'::jsonb),'scope','Official public source baseline; later corrections synthetic scenario only. Recorded times model publication/fixture times, not official transaction knowledge timestamps. Closed-period synthetic analytical restatement only; no real ledger posting.');
END $$;
REVOKE ALL ON ALL TABLES IN SCHEMA portfolio_v3_chronos FROM PUBLIC;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA portfolio_v3_chronos FROM PUBLIC;
REVOKE ALL ON FUNCTION public.portfolio_v3_chronos_demo(text) FROM PUBLIC;
-- Supabase roles exist on hosted staging; local test creates them explicitly.
REVOKE ALL ON SCHEMA portfolio_v3_chronos FROM anon,authenticated,service_role;
REVOKE ALL ON ALL TABLES IN SCHEMA portfolio_v3_chronos FROM anon,authenticated,service_role;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA portfolio_v3_chronos FROM anon,authenticated,service_role;
REVOKE ALL ON FUNCTION public.portfolio_v3_chronos_demo(text) FROM anon,authenticated,service_role;
GRANT EXECUTE ON FUNCTION public.portfolio_v3_chronos_demo(text) TO service_role;
