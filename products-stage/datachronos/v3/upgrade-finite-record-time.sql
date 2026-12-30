-- Optional additive correction for an existing v3 installation. Owner-only; test locally first.
-- Preserves existing rows and function privileges. Nonfinite recorded times are now rejected.
CREATE OR REPLACE FUNCTION portfolio_v3_chronos.apply_batch(p_key text,p_parent bigint,p_recorded timestamptz,p_events jsonb,p_treatment text DEFAULT 'DENY_CLOSED_PERIOD') RETURNS jsonb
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
