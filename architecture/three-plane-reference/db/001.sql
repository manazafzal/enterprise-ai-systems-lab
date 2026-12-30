BEGIN;
CREATE SCHEMA plane_control;
CREATE SCHEMA plane_execution;
CREATE SCHEMA plane_audit;
CREATE SCHEMA plane_shadow;
REVOKE ALL ON SCHEMA plane_control,plane_execution,plane_audit,plane_shadow FROM PUBLIC;
CREATE TABLE plane_control.keys(kid text PRIMARY KEY,public_key text NOT NULL,valid_from bigint NOT NULL,valid_to bigint NOT NULL,revoked_at bigint,CHECK(valid_to>valid_from));
CREATE TABLE plane_control.bundles(version bigint PRIMARY KEY,hash text UNIQUE NOT NULL,envelope jsonb NOT NULL,kid text NOT NULL REFERENCES plane_control.keys,issued bigint NOT NULL,expires bigint NOT NULL,CHECK(expires>issued AND expires-issued<=300000));
CREATE TABLE plane_control.head(id boolean PRIMARY KEY DEFAULT true CHECK(id),version bigint REFERENCES plane_control.bundles);
INSERT INTO plane_control.head VALUES(true,NULL);
CREATE TABLE plane_execution.requests(id text PRIMARY KEY,digest text NOT NULL,version bigint NOT NULL REFERENCES plane_control.bundles,policy_hash text NOT NULL,result jsonb NOT NULL,stage text NOT NULL CHECK(stage IN ('ADMITTED','CANCELLED','COMPLETED')));
CREATE TABLE plane_execution.outbox(seq bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,id text NOT NULL REFERENCES plane_execution.requests,kind text NOT NULL CHECK(kind IN ('ADMITTED','CANCELLED','COMPLETED')),body jsonb NOT NULL,UNIQUE(id,kind));
CREATE TABLE plane_audit.events(seq bigint PRIMARY KEY,id text NOT NULL,kind text NOT NULL,body jsonb NOT NULL);
CREATE TABLE plane_audit.cursor(id boolean PRIMARY KEY DEFAULT true CHECK(id),high_water bigint NOT NULL DEFAULT 0);
INSERT INTO plane_audit.cursor VALUES(true,0);
CREATE TABLE plane_shadow.disagreements(id text PRIMARY KEY,policy_version bigint NOT NULL REFERENCES plane_control.bundles,request_digest text NOT NULL,observed text NOT NULL,proposed text NOT NULL,reason text NOT NULL,CHECK(observed<>proposed));
-- Global short transaction lock serializes the illustrative monolith. It is also the
-- sequence allocator fence, so audit checkpointing cannot skip an uncommitted lower seq.
CREATE FUNCTION plane_control.guard() RETURNS void LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog AS $$SELECT pg_advisory_xact_lock(18793,41)$$;
CREATE FUNCTION plane_control.publish(v bigint,h text,e jsonb,k text,i bigint,x bigint) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
BEGIN
 PERFORM plane_control.guard();
 IF EXISTS(SELECT 1 FROM plane_control.head WHERE version>=v) THEN RAISE EXCEPTION 'STALE_VERSION'; END IF;
 IF NOT EXISTS(SELECT 1 FROM plane_control.keys WHERE kid=k AND i>=valid_from AND i<valid_to AND revoked_at IS NULL AND x<=valid_to) THEN RAISE EXCEPTION 'INVALID_KEY'; END IF;
 INSERT INTO plane_control.bundles VALUES(v,h,e,k,i,x);
 UPDATE plane_control.head SET version=v;
END$$;
CREATE FUNCTION plane_control.revoke(k text,t bigint) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
BEGIN PERFORM plane_control.guard(); UPDATE plane_control.keys SET revoked_at=t WHERE kid=k AND revoked_at IS NULL; END$$;
CREATE FUNCTION plane_control.current_policy() RETURNS TABLE(version bigint,hash text,envelope jsonb,kid text,public_key text,valid_from bigint,valid_to bigint,revoked_at bigint,issued bigint,expires bigint) LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog AS $$
SELECT b.version,b.hash,b.envelope,b.kid,k.public_key,k.valid_from,k.valid_to,k.revoked_at,b.issued,b.expires FROM plane_control.head h JOIN plane_control.bundles b USING(version) JOIN plane_control.keys k USING(kid)$$;
CREATE FUNCTION plane_execution.admit(r text,d text,v bigint,h text,result jsonb) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE old plane_execution.requests%ROWTYPE; ts bigint;
BEGIN
 PERFORM plane_control.guard();
 ts:=(extract(epoch from clock_timestamp())*1000)::bigint;
 SELECT * INTO old FROM plane_execution.requests WHERE id=r;
 IF FOUND THEN IF old.digest<>d THEN RAISE EXCEPTION 'IDEMPOTENCY_CONFLICT'; END IF; RETURN to_jsonb(old); END IF;
 IF NOT EXISTS(SELECT 1 FROM plane_control.current_policy() p WHERE p.version=v AND p.hash=h AND p.issued<=ts AND p.expires>ts AND p.valid_from<=ts AND p.valid_to>ts AND (p.revoked_at IS NULL OR p.revoked_at>ts)) THEN RAISE EXCEPTION 'STALE_POLICY'; END IF;
 -- Reserve a terminal slot per admitted request in this bounded reference.
 IF (SELECT count(*) FROM plane_execution.outbox WHERE seq>(SELECT high_water FROM plane_audit.cursor))>=4 OR (SELECT count(*) FROM plane_execution.requests WHERE stage='ADMITTED')>=4 THEN RAISE EXCEPTION 'BACKPRESSURE'; END IF;
 IF jsonb_typeof(result)<>'object' OR result->>'decision' NOT IN ('ALLOW','REVIEW','DENY') OR result->>'decision' IS NULL THEN RAISE EXCEPTION 'INVALID_RESULT'; END IF;
 INSERT INTO plane_execution.requests VALUES(r,d,v,h,result,'ADMITTED') RETURNING * INTO old;
 INSERT INTO plane_execution.outbox(id,kind,body) VALUES(r,'ADMITTED',to_jsonb(old));
 RETURN to_jsonb(old);
END$$;
CREATE FUNCTION plane_execution.disposition(r text,target text) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE old plane_execution.requests%ROWTYPE; ts bigint;
BEGIN
 PERFORM plane_control.guard();
 ts:=(extract(epoch from clock_timestamp())*1000)::bigint;
 SELECT * INTO old FROM plane_execution.requests WHERE id=r;
 IF NOT FOUND THEN RAISE EXCEPTION 'UNKNOWN_REQUEST'; END IF;
 IF old.stage=target THEN RETURN to_jsonb(old); END IF;
 IF old.stage<>'ADMITTED' OR target NOT IN ('CANCELLED','COMPLETED') THEN RAISE EXCEPTION 'INVALID_TRANSITION'; END IF;
 IF target='COMPLETED' AND NOT EXISTS(SELECT 1 FROM plane_control.current_policy() p WHERE p.version=old.version AND p.hash=old.policy_hash AND p.expires>ts AND p.valid_to>ts AND (p.revoked_at IS NULL OR p.revoked_at>ts)) THEN RAISE EXCEPTION 'SUPERSEDED_POLICY'; END IF;
 -- completion is simulated only; a non-ALLOW cannot be completed.
 IF target='COMPLETED' AND old.result->>'decision'<>'ALLOW' THEN RAISE EXCEPTION 'NOT_ALLOWED'; END IF;
 UPDATE plane_execution.requests SET stage=target WHERE id=r RETURNING * INTO old;
 INSERT INTO plane_execution.outbox(id,kind,body) VALUES(r,target,to_jsonb(old));
 RETURN to_jsonb(old);
END$$;
CREATE FUNCTION plane_audit.consume(n integer) RETURNS bigint LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE hw bigint;
BEGIN
 IF n<1 OR n>100 THEN RAISE EXCEPTION 'INVALID_BATCH'; END IF;
 PERFORM plane_control.guard();
 SELECT high_water INTO hw FROM plane_audit.cursor WHERE id FOR UPDATE;
 WITH batch AS (SELECT * FROM plane_execution.outbox WHERE seq>hw ORDER BY seq LIMIT n)
 INSERT INTO plane_audit.events SELECT seq,id,kind,body FROM batch ON CONFLICT DO NOTHING;
 UPDATE plane_audit.cursor SET high_water=COALESCE((SELECT max(seq) FROM plane_audit.events),0) RETURNING high_water INTO hw;
 RETURN hw;
END$$;
CREATE FUNCTION plane_shadow.record_diff(i text,v bigint,d text,o text,p text,r text) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
BEGIN
 IF o NOT IN ('ALLOW','REVIEW','DENY') OR p NOT IN ('ALLOW','REVIEW','DENY') OR length(r)>200 THEN RAISE EXCEPTION 'INVALID_DIFF'; END IF;
 INSERT INTO plane_shadow.disagreements VALUES(i,v,d,o,p,r) ON CONFLICT DO NOTHING;
 IF NOT EXISTS(SELECT 1 FROM plane_shadow.disagreements WHERE id=i AND policy_version=v AND request_digest=d AND observed=o AND proposed=p AND reason=r) THEN RAISE EXCEPTION 'DIFF_CONFLICT'; END IF;
END$$;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA plane_control,plane_execution,plane_audit,plane_shadow FROM PUBLIC;
GRANT USAGE ON SCHEMA plane_control TO control_publisher,execution_operator,shadow_ro;
GRANT USAGE ON SCHEMA plane_execution TO execution_operator,shadow_ro;
GRANT USAGE ON SCHEMA plane_audit TO audit_consumer;
GRANT USAGE ON SCHEMA plane_shadow TO shadow_writer;
GRANT EXECUTE ON FUNCTION plane_control.publish(bigint,text,jsonb,text,bigint,bigint),plane_control.revoke(text,bigint) TO control_publisher;
GRANT EXECUTE ON FUNCTION plane_control.current_policy() TO execution_operator,shadow_ro;
GRANT EXECUTE ON FUNCTION plane_execution.admit(text,text,bigint,text,jsonb),plane_execution.disposition(text,text) TO execution_operator;
GRANT EXECUTE ON FUNCTION plane_audit.consume(integer) TO audit_consumer;
GRANT SELECT ON plane_audit.events,plane_audit.cursor TO audit_consumer;
GRANT SELECT ON plane_execution.requests TO shadow_ro;
GRANT EXECUTE ON FUNCTION plane_shadow.record_diff(text,bigint,text,text,text,text) TO shadow_writer;
COMMIT;
