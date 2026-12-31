-- Additive owner-only operational lineage and late-arrival review for the public
-- DfT study. Run after migration.sql in a disposable/local database first.
-- Historic records are backfilled from actual immutable revisions, not fabricated
-- approval history. Receipt digest is integrity evidence, NOT a signature.
BEGIN;
LOCK TABLE portfolio_v3_chronos.head IN ACCESS EXCLUSIVE MODE;
CREATE TABLE portfolio_v3_chronos.revision_receipt(
  event_id text NOT NULL,
  version bigint NOT NULL,
  previous_hash text,
  event_hash text NOT NULL CHECK(event_hash ~ '^[0-9a-f]{64}$'),
  reason_code text NOT NULL CHECK(reason_code IN
    ('PUBLIC_SOURCE','SYNTHETIC_INSERT','SYNTHETIC_REPLACE','SYNTHETIC_VOID')),
  payload jsonb NOT NULL,
  PRIMARY KEY(event_id,version),
  FOREIGN KEY(event_id,version) REFERENCES portfolio_v3_chronos.revision(event_id,version)
);
CREATE TRIGGER receipt_immutable BEFORE UPDATE OR DELETE
ON portfolio_v3_chronos.revision_receipt FOR EACH ROW
EXECUTE FUNCTION portfolio_v3_chronos.immutable();

CREATE FUNCTION portfolio_v3_chronos.record_revision_receipt()
RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE prev text; reason text; body jsonb; batch_row record;
BEGIN
  SELECT * INTO STRICT batch_row FROM portfolio_v3_chronos.batch WHERE version=NEW.version;
  IF NEW.supersedes_version IS NOT NULL THEN
    SELECT event_hash INTO STRICT prev FROM portfolio_v3_chronos.revision_receipt
    WHERE event_id=NEW.event_id AND version=NEW.supersedes_version;
  END IF;
  reason:=CASE WHEN NEW.version=0 THEN 'PUBLIC_SOURCE'
    WHEN NEW.tombstone THEN 'SYNTHETIC_VOID'
    WHEN NEW.supersedes_version IS NULL THEN 'SYNTHETIC_INSERT'
    ELSE 'SYNTHETIC_REPLACE' END;
  body:=jsonb_build_object(
    'encoding','chronos-revision/1-pg-jsonb-utf8',
    'event_id',NEW.event_id,'version',NEW.version,'supersedes_version',NEW.supersedes_version,
    'source_ordinal',NEW.source_ordinal,'effective_on',to_char(NEW.effective_on,'YYYY-MM-DD'),
    'account',NEW.account,'amount_pence',NEW.amount_pence::text,'tombstone',NEW.tombstone,
    'recorded_at',to_char(batch_row.recorded_at AT TIME ZONE 'UTC','YYYY-MM-DD"T"HH24:MI:SS.US"Z"'),
    'request_hash',batch_row.request_hash,'reason_code',reason,'previous_hash',prev);
  INSERT INTO portfolio_v3_chronos.revision_receipt
  VALUES(NEW.event_id,NEW.version,prev,encode(sha256(convert_to(body::text,'UTF8')),'hex'),reason,body);
  RETURN NEW;
END $$;

-- Historical receipts calculated via the exact same function on a private copy,
-- avoiding any update of the immutable source revision table.
CREATE TEMP TABLE receipt_backfill (LIKE portfolio_v3_chronos.revision INCLUDING DEFAULTS);
CREATE TRIGGER receipt_backfill_trigger AFTER INSERT ON receipt_backfill FOR EACH ROW
EXECUTE FUNCTION portfolio_v3_chronos.record_revision_receipt();
INSERT INTO receipt_backfill SELECT * FROM portfolio_v3_chronos.revision ORDER BY version,event_id;
DROP TABLE receipt_backfill;
CREATE TRIGGER chronos_revision_receipt AFTER INSERT ON portfolio_v3_chronos.revision FOR EACH ROW
EXECUTE FUNCTION portfolio_v3_chronos.record_revision_receipt();

-- Recompute receipts and link edges independently of current daily balance.
CREATE FUNCTION portfolio_v3_chronos.verify_revision_receipts() RETURNS jsonb
LANGUAGE sql STABLE SET search_path=pg_catalog AS $$
  WITH checks AS (
    SELECT r.event_id,r.version,
      c.event_hash IS NOT NULL AND c.event_hash=encode(sha256(convert_to(c.payload::text,'UTF8')),'hex')
        AND c.previous_hash IS NOT DISTINCT FROM p.event_hash
        AND c.payload->>'previous_hash' IS NOT DISTINCT FROM c.previous_hash
        AND c.payload->>'reason_code'=c.reason_code
        AND c.payload->>'reason_code'=CASE WHEN r.version=0 THEN 'PUBLIC_SOURCE'
          WHEN r.tombstone THEN 'SYNTHETIC_VOID' WHEN r.supersedes_version IS NULL
          THEN 'SYNTHETIC_INSERT' ELSE 'SYNTHETIC_REPLACE' END
        AND c.payload->>'encoding'='chronos-revision/1-pg-jsonb-utf8'
        AND c.payload->>'event_id'=r.event_id
        AND c.payload->>'version'=r.version::text
        AND c.payload->>'supersedes_version' IS NOT DISTINCT FROM r.supersedes_version::text
        AND c.payload->>'source_ordinal' IS NOT DISTINCT FROM r.source_ordinal::text
        AND c.payload->>'effective_on' IS NOT DISTINCT FROM to_char(r.effective_on,'YYYY-MM-DD')
        AND c.payload->>'account' IS NOT DISTINCT FROM r.account
        AND c.payload->>'amount_pence' IS NOT DISTINCT FROM r.amount_pence::text
        AND c.payload->>'tombstone'=r.tombstone::text
        AND c.payload->>'recorded_at'=to_char(b.recorded_at AT TIME ZONE 'UTC','YYYY-MM-DD"T"HH24:MI:SS.US"Z"')
        AND c.payload->>'request_hash'=b.request_hash AS ok
    FROM portfolio_v3_chronos.revision r
    JOIN portfolio_v3_chronos.batch b USING(version)
    LEFT JOIN portfolio_v3_chronos.revision_receipt c USING(event_id,version)
    LEFT JOIN portfolio_v3_chronos.revision_receipt p
      ON p.event_id=r.event_id AND p.version=r.supersedes_version
  )
  SELECT jsonb_build_object('receipts',count(*),'invalid',count(*) FILTER(WHERE ok IS DISTINCT FROM true),
    'status',CASE WHEN bool_and(coalesce(ok,false)) THEN 'PASS' ELSE 'FAIL' END)
  FROM checks;
$$;

-- Late-arriving events remain quarantined until an owner explicitly approves
-- a synthetic restatement against the exact head. A separate immutable release
-- row is created atomically with apply_batch; rejection leaves the hold intact.
CREATE TABLE portfolio_v3_chronos.late_quarantine(
  request_key text PRIMARY KEY,
  parent_version bigint NOT NULL REFERENCES portfolio_v3_chronos.batch(version),
  recorded_at timestamptz NOT NULL,
  events jsonb NOT NULL,
  request_hash text NOT NULL,
  reason_code text NOT NULL CHECK(reason_code='CLOSED_PERIOD_LATE_ARRIVAL')
);
CREATE TABLE portfolio_v3_chronos.late_release(
  request_key text PRIMARY KEY REFERENCES portfolio_v3_chronos.late_quarantine,
  version bigint UNIQUE NOT NULL REFERENCES portfolio_v3_chronos.batch(version),
  treatment text NOT NULL CHECK(treatment='SYNTHETIC_RESTATEMENT'),
  request_hash text NOT NULL
);
CREATE TABLE portfolio_v3_chronos.late_closed(
  request_key text PRIMARY KEY REFERENCES portfolio_v3_chronos.late_quarantine,
  reason_code text NOT NULL CHECK(reason_code IN ('CANCELLED','SUPERSEDED')),
  request_hash text NOT NULL
);
CREATE TRIGGER closure_immutable BEFORE UPDATE OR DELETE
ON portfolio_v3_chronos.late_closed FOR EACH ROW EXECUTE FUNCTION portfolio_v3_chronos.immutable();
CREATE TRIGGER quarantine_immutable BEFORE UPDATE OR DELETE
ON portfolio_v3_chronos.late_quarantine FOR EACH ROW EXECUTE FUNCTION portfolio_v3_chronos.immutable();
CREATE TRIGGER release_immutable BEFORE UPDATE OR DELETE
ON portfolio_v3_chronos.late_release FOR EACH ROW EXECUTE FUNCTION portfolio_v3_chronos.immutable();

CREATE FUNCTION portfolio_v3_chronos.quarantine_late(p_key text,p_parent bigint,p_recorded timestamptz,p_events jsonb)
RETURNS jsonb LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE h bigint; digest text; prior text; known timestamptz;
BEGIN
  IF p_key IS NULL OR p_key !~ '^[A-Za-z0-9_-]{8,96}$'
    OR p_parent IS NULL OR p_recorded IS NULL OR NOT isfinite(p_recorded)
    OR p_events IS NULL OR jsonb_typeof(p_events) IS DISTINCT FROM 'array'
    THEN RAISE EXCEPTION 'invalid quarantine request'; END IF;
  IF jsonb_array_length(p_events) NOT BETWEEN 1 AND 100 OR octet_length(p_events::text)>65536
    THEN RAISE EXCEPTION 'quarantine bound'; END IF;
  -- All accepted edits refer to the closed December 2025 projection.
  -- Only later knowledge timestamps qualify. Detailed event validation belongs
  -- to apply_batch at release time, so incomplete records cannot mutate ledger.
  IF p_recorded <= '2026-01-01T00:00:00Z'::timestamptz THEN RAISE EXCEPTION 'not late'; END IF;
  digest:=encode(sha256(convert_to(jsonb_build_object(
    'parent',p_parent,'recorded_utc',p_recorded AT TIME ZONE 'UTC','events',p_events)::text,'UTF8')),'hex');
  SELECT version INTO STRICT h FROM portfolio_v3_chronos.head WHERE singleton FOR UPDATE;
  SELECT request_hash INTO prior FROM portfolio_v3_chronos.late_quarantine WHERE request_key=p_key;
  IF FOUND THEN
    IF prior<>digest THEN RAISE EXCEPTION 'quarantine idempotency conflict'; END IF;
  ELSE
    IF h<>p_parent THEN RAISE EXCEPTION 'stale quarantine parent'; END IF;
    SELECT recorded_at INTO STRICT known FROM portfolio_v3_chronos.batch WHERE version=h;
    IF p_recorded<=known THEN RAISE EXCEPTION 'nonmonotonic recorded time'; END IF;
    IF (SELECT count(*) FROM portfolio_v3_chronos.late_quarantine q
        LEFT JOIN portfolio_v3_chronos.late_release l USING(request_key)
        LEFT JOIN portfolio_v3_chronos.late_closed c USING(request_key)
        WHERE l.request_key IS NULL AND c.request_key IS NULL)>=100 THEN RAISE EXCEPTION 'quarantine capacity exhausted'; END IF;
    INSERT INTO portfolio_v3_chronos.late_quarantine
    VALUES(p_key,p_parent,p_recorded,p_events,digest,'CLOSED_PERIOD_LATE_ARRIVAL');
  END IF;
  RETURN jsonb_build_object('status',CASE WHEN EXISTS(
    SELECT FROM portfolio_v3_chronos.late_release WHERE request_key=p_key)
    THEN 'RELEASED' WHEN EXISTS(SELECT FROM portfolio_v3_chronos.late_closed WHERE request_key=p_key)
    THEN 'CLOSED' ELSE 'HOLD' END,'request_hash',digest,'reason_code','CLOSED_PERIOD_LATE_ARRIVAL');
END $$;

CREATE FUNCTION portfolio_v3_chronos.release_late(p_key text,p_expected_hash text,p_treatment text)
RETURNS jsonb LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE q record; released record; outcome jsonb; h bigint;
BEGIN
  IF p_treatment IS DISTINCT FROM 'SYNTHETIC_RESTATEMENT' THEN RAISE EXCEPTION 'explicit synthetic restatement required'; END IF;
  SELECT version INTO STRICT h FROM portfolio_v3_chronos.head WHERE singleton FOR UPDATE;
  SELECT * INTO STRICT q FROM portfolio_v3_chronos.late_quarantine WHERE request_key=p_key;
  IF p_expected_hash IS DISTINCT FROM q.request_hash THEN RAISE EXCEPTION 'evidence digest mismatch'; END IF;
  SELECT * INTO released FROM portfolio_v3_chronos.late_release WHERE request_key=p_key;
  IF FOUND THEN
    RETURN jsonb_build_object('status','IDEMPOTENT_REPLAY','version',released.version,'request_hash',q.request_hash);
  END IF;
  IF EXISTS(SELECT FROM portfolio_v3_chronos.late_closed WHERE request_key=p_key)
    THEN RAISE EXCEPTION 'quarantine closed'; END IF;
  IF h<>q.parent_version THEN RAISE EXCEPTION 're-review required: stale head'; END IF;
  IF (portfolio_v3_chronos.verify_revision_receipts()->>'status') IS DISTINCT FROM 'PASS'
    THEN RAISE EXCEPTION 'revision integrity review required'; END IF;
  IF EXISTS(SELECT FROM portfolio_v3_chronos.batch WHERE request_key=p_key)
    THEN RAISE EXCEPTION 'request key reserved outside quarantine workflow'; END IF;
  outcome:=portfolio_v3_chronos.apply_batch(p_key,q.parent_version,q.recorded_at,q.events,p_treatment);
  INSERT INTO portfolio_v3_chronos.late_release VALUES(p_key,(outcome->>'version')::bigint,p_treatment,q.request_hash);
  RETURN outcome||jsonb_build_object('request_hash',q.request_hash);
END $$;

CREATE FUNCTION portfolio_v3_chronos.close_late(p_key text,p_expected_hash text,p_reason text)
RETURNS jsonb LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE digest text; current_reason text;
BEGIN
  PERFORM version FROM portfolio_v3_chronos.head WHERE singleton FOR UPDATE;
  SELECT request_hash INTO STRICT digest FROM portfolio_v3_chronos.late_quarantine WHERE request_key=p_key;
  IF p_expected_hash IS DISTINCT FROM digest OR p_reason IS NULL
     OR p_reason NOT IN ('CANCELLED','SUPERSEDED') THEN RAISE EXCEPTION 'invalid closure'; END IF;
  IF EXISTS(SELECT FROM portfolio_v3_chronos.late_release WHERE request_key=p_key)
    THEN RAISE EXCEPTION 'already released'; END IF;
  INSERT INTO portfolio_v3_chronos.late_closed VALUES(p_key,p_reason,digest) ON CONFLICT DO NOTHING;
  SELECT reason_code INTO STRICT current_reason FROM portfolio_v3_chronos.late_closed WHERE request_key=p_key;
  IF current_reason<>p_reason THEN RAISE EXCEPTION 'closure conflict'; END IF;
  RETURN jsonb_build_object('status','CLOSED','reason_code',current_reason,'request_hash',digest);
END $$;

REVOKE ALL ON ALL TABLES IN SCHEMA portfolio_v3_chronos FROM PUBLIC,anon,authenticated,service_role;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA portfolio_v3_chronos FROM PUBLIC,anon,authenticated,service_role;
COMMIT;
