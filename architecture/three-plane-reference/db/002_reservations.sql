BEGIN;
CREATE SCHEMA plane_reservation;
REVOKE ALL ON SCHEMA plane_reservation FROM PUBLIC;
CREATE TABLE plane_reservation.principals(db_role name PRIMARY KEY,tenant text NOT NULL,actor text NOT NULL);
CREATE TABLE plane_reservation.items(tenant text NOT NULL,actor text NOT NULL,idempotency_key text NOT NULL,digest text NOT NULL,state text NOT NULL CHECK(state IN ('RESERVED','EXECUTING','DONE','EXPIRED','RECONCILING')),epoch bigint NOT NULL CHECK(epoch>0),lease_until timestamptz NOT NULL,PRIMARY KEY(tenant,actor,idempotency_key));
ALTER TABLE plane_reservation.items ENABLE ROW LEVEL SECURITY;
-- SQL procedures derive stable principal from the authenticated database connection,
-- not caller-controlled session settings. No tenant/actor inputs to client-facing RPC.
CREATE FUNCTION plane_reservation.reserve(k text,d text,lease_ms integer) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE p plane_reservation.principals%ROWTYPE; item plane_reservation.items%ROWTYPE;
BEGIN
 SELECT * INTO STRICT p FROM plane_reservation.principals WHERE db_role=session_user;
 IF length(k) NOT BETWEEN 1 AND 120 OR d !~ '^[0-9a-f]{64}$' OR lease_ms NOT BETWEEN 1 AND 60000 THEN RAISE EXCEPTION 'INVALID_INPUT'; END IF;
 PERFORM plane_control.guard();
 SELECT * INTO item FROM plane_reservation.items WHERE tenant=p.tenant AND actor=p.actor AND idempotency_key=k FOR UPDATE;
 IF FOUND THEN
  IF item.digest<>d THEN RAISE EXCEPTION 'DIGEST_CONFLICT'; END IF;
  -- Only a never-claimed reservation may be safely reacquired. Unknown
  -- execution stays RECONCILING, never auto-redispatched.
  IF item.state='RESERVED' AND item.lease_until<=clock_timestamp() THEN
   UPDATE plane_reservation.items SET state='RESERVED',epoch=epoch+1,lease_until=clock_timestamp()+lease_ms*interval '1 ms' WHERE tenant=p.tenant AND actor=p.actor AND idempotency_key=k RETURNING * INTO item;
  ELSIF item.state='EXECUTING' AND item.lease_until<=clock_timestamp() THEN
   UPDATE plane_reservation.items SET state='RECONCILING' WHERE tenant=p.tenant AND actor=p.actor AND idempotency_key=k RETURNING * INTO item;
  END IF;
 ELSE
  INSERT INTO plane_reservation.items VALUES(p.tenant,p.actor,k,d,'RESERVED',1,clock_timestamp()+lease_ms*interval '1 ms') RETURNING * INTO item;
 END IF;
 RETURN to_jsonb(item);
END$$;
CREATE FUNCTION plane_reservation.claim(k text,e bigint) RETURNS boolean LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE p plane_reservation.principals%ROWTYPE; row_count integer;
BEGIN
 SELECT * INTO STRICT p FROM plane_reservation.principals WHERE db_role=session_user;
 PERFORM plane_control.guard();
 UPDATE plane_reservation.items SET state='EXECUTING' WHERE tenant=p.tenant AND actor=p.actor AND idempotency_key=k AND state='RESERVED' AND epoch=e AND lease_until>clock_timestamp();
 GET DIAGNOSTICS row_count=ROW_COUNT;
 RETURN row_count=1;
END$$;
CREATE FUNCTION plane_reservation.complete(k text,e bigint) RETURNS boolean LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE p plane_reservation.principals%ROWTYPE; row_count integer;
BEGIN
 SELECT * INTO STRICT p FROM plane_reservation.principals WHERE db_role=session_user;
 PERFORM plane_control.guard();
 UPDATE plane_reservation.items SET state='DONE' WHERE tenant=p.tenant AND actor=p.actor AND idempotency_key=k AND state='EXECUTING' AND epoch=e AND lease_until>clock_timestamp();
 GET DIAGNOSTICS row_count=ROW_COUNT;
 RETURN row_count=1;
END$$;
CREATE FUNCTION plane_reservation.inspect(k text) RETURNS jsonb LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog AS $$
SELECT to_jsonb(i) FROM plane_reservation.items i JOIN plane_reservation.principals p USING(tenant,actor) WHERE p.db_role=session_user AND i.idempotency_key=k$$;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA plane_reservation FROM PUBLIC;
GRANT USAGE ON SCHEMA plane_reservation TO fixture_actor_a,fixture_actor_b,fixture_actor_other_tenant;
GRANT EXECUTE ON FUNCTION plane_reservation.reserve(text,text,integer),plane_reservation.claim(text,bigint),plane_reservation.complete(text,bigint),plane_reservation.inspect(text) TO fixture_actor_a,fixture_actor_b,fixture_actor_other_tenant;
INSERT INTO plane_reservation.principals VALUES('fixture_actor_a','tenant-a','actor-a'),('fixture_actor_b','tenant-a','actor-b'),('fixture_actor_other_tenant','tenant-b','actor-a');
COMMIT;
