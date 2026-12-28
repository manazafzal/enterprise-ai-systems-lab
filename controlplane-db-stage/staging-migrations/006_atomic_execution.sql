BEGIN;
SET LOCAL ROLE controlplane_owner;
CREATE TABLE controlplane.effects (
 tenant uuid NOT NULL, intent uuid NOT NULL, digest bytea NOT NULL, amount_cents bigint NOT NULL CHECK(amount_cents BETWEEN 1 AND 50000),
 PRIMARY KEY(tenant,intent), FOREIGN KEY(tenant,intent,digest) REFERENCES controlplane.intents(tenant,id,digest)
);
CREATE TABLE controlplane.receipts (
 tenant uuid NOT NULL REFERENCES controlplane.tenants(id), seq bigint NOT NULL CHECK(seq>0),
 intent uuid NOT NULL, digest bytea NOT NULL, actor uuid NOT NULL, amount_cents bigint NOT NULL,
 prev_hash bytea NOT NULL CHECK(octet_length(prev_hash)=32), receipt_hash bytea NOT NULL CHECK(octet_length(receipt_hash)=32),
 committed_at timestamptz NOT NULL, PRIMARY KEY(tenant,seq), UNIQUE(tenant,intent), UNIQUE(tenant,intent,receipt_hash),
 FOREIGN KEY(tenant,intent,digest) REFERENCES controlplane.intents(tenant,id,digest),
 FOREIGN KEY(tenant,actor) REFERENCES controlplane.members(tenant,subject)
);
CREATE FUNCTION controlplane.receipt_digest(t uuid,s bigint,i uuid,h bytea,u uuid,a bigint,p bytea,c timestamptz) RETURNS bytea
 LANGUAGE sql IMMUTABLE SET search_path='' AS $$
 SELECT pg_catalog.sha256(pg_catalog.convert_to(pg_catalog.jsonb_build_array('receipt-v1',t,s,i,pg_catalog.encode(h,'hex'),u,a,pg_catalog.encode(p,'hex'),extract(epoch FROM c))::text,'UTF8')) $$;
ALTER TABLE controlplane.receipts ADD CHECK(receipt_hash=controlplane.receipt_digest(tenant,seq,intent,digest,actor,amount_cents,prev_hash,committed_at));
CREATE TABLE controlplane.replays (
 tenant uuid NOT NULL, actor uuid NOT NULL, idempotency_key uuid NOT NULL,
 intent uuid NOT NULL, request_digest bytea NOT NULL CHECK(octet_length(request_digest)=32),
 receipt_hash bytea NOT NULL, PRIMARY KEY(tenant,actor,idempotency_key), UNIQUE(tenant,intent),
 FOREIGN KEY(tenant,intent,receipt_hash) REFERENCES controlplane.receipts(tenant,intent,receipt_hash),
 FOREIGN KEY(tenant,actor) REFERENCES controlplane.members(tenant,subject)
);
DO $$ DECLARE n text; BEGIN FOREACH n IN ARRAY ARRAY['effects','receipts','replays'] LOOP
 EXECUTE pg_catalog.format('ALTER TABLE controlplane.%I ENABLE ROW LEVEL SECURITY',n);
 EXECUTE pg_catalog.format('ALTER TABLE controlplane.%I FORCE ROW LEVEL SECURITY',n);
 EXECUTE pg_catalog.format('CREATE POLICY internal ON controlplane.%I TO controlplane_owner USING(true) WITH CHECK(true)',n);
 EXECUTE pg_catalog.format('GRANT SELECT ON controlplane.%I TO authenticated',n);
 EXECUTE pg_catalog.format('CREATE TRIGGER immutable BEFORE UPDATE OR DELETE ON controlplane.%I FOR EACH ROW EXECUTE FUNCTION controlplane.immutable()',n);
 END LOOP; END $$;
CREATE FUNCTION controlplane.execute_mock(t uuid,subject0 uuid,i uuid,h bytea,k uuid) RETURNS controlplane.receipts
 LANGUAGE plpgsql SECURITY DEFINER SET search_path='' AS $$
 DECLARE u uuid; z controlplane.intents; p controlplane.policies; prior controlplane.replays;
 r controlplane.receipts; seq0 bigint; prev bytea; now0 timestamptz; req bytea; cnt integer;
 BEGIN
 IF h IS NULL OR pg_catalog.octet_length(h)<>32 OR k IS NULL THEN RAISE EXCEPTION 'invalid request' USING ERRCODE='22023'; END IF;
 PERFORM 1 FROM controlplane.tenants WHERE id=t FOR UPDATE;
 u:=controlplane.require_role(t,subject0,'operator');
 SELECT * INTO z FROM controlplane.intents WHERE tenant=t AND id=i;
 IF NOT FOUND OR z.actor<>u OR z.digest IS DISTINCT FROM h THEN RAISE EXCEPTION 'invalid binding' USING ERRCODE='42501'; END IF;
 req:=pg_catalog.sha256(pg_catalog.convert_to(pg_catalog.jsonb_build_array('execute_mock-v1',t,i,u,pg_catalog.encode(h,'hex'))::text,'UTF8'));
 SELECT * INTO prior FROM controlplane.replays WHERE tenant=t AND actor=u AND idempotency_key=k;
 IF FOUND THEN
   IF prior.request_digest<>req THEN RAISE EXCEPTION 'idempotency conflict' USING ERRCODE='23505'; END IF;
   SELECT * INTO STRICT r FROM controlplane.receipts WHERE tenant=t AND intent=prior.intent AND receipt_hash=prior.receipt_hash;
   RETURN r;
 END IF;
 IF EXISTS(SELECT 1 FROM controlplane.effects WHERE tenant=t AND intent=i) THEN RAISE EXCEPTION 'intent already committed' USING ERRCODE='23505'; END IF;
 IF z.expires_at<=pg_catalog.clock_timestamp() OR NOT EXISTS(SELECT 1 FROM controlplane.members WHERE tenant=t AND subject=u AND epoch=z.actor_epoch AND active) THEN RAISE EXCEPTION 'expired or revoked' USING ERRCODE='42501'; END IF;
 SELECT p0.* INTO p FROM controlplane.active_policy ap JOIN controlplane.policies p0 USING(tenant,version) WHERE ap.tenant=t AND ap.version=z.policy_version;
 IF NOT FOUND OR p.digest<>z.policy_digest OR z.amount_cents>p.max_cents THEN RAISE EXCEPTION 'policy changed' USING ERRCODE='42501'; END IF;
 SELECT count(*) INTO cnt FROM controlplane.approvals a JOIN controlplane.members m ON (m.tenant,m.subject)=(a.tenant,a.reviewer)
 WHERE a.tenant=t AND a.intent=i AND a.digest=h AND a.reviewer<>u AND m.active AND m.role='reviewer' AND m.epoch=a.reviewer_epoch;
 IF cnt<p.quorum THEN RAISE EXCEPTION 'quorum missing' USING ERRCODE='42501'; END IF;
 SELECT seq,receipt_hash INTO seq0,prev FROM controlplane.receipts WHERE tenant=t ORDER BY seq DESC LIMIT 1;
 seq0:=coalesce(seq0,0)+1; prev:=coalesce(prev,pg_catalog.decode(pg_catalog.repeat('00',32),'hex')); now0:=pg_catalog.clock_timestamp();
 INSERT INTO controlplane.effects VALUES(t,i,h,z.amount_cents);
 INSERT INTO controlplane.receipts VALUES(t,seq0,i,h,u,z.amount_cents,prev,controlplane.receipt_digest(t,seq0,i,h,u,z.amount_cents,prev,now0),now0) RETURNING * INTO r;
 INSERT INTO controlplane.replays VALUES(t,u,k,i,req,r.receipt_hash);
 RETURN r;
 END $$;
GRANT EXECUTE ON FUNCTION controlplane.execute_mock(uuid,uuid,uuid,bytea,uuid) TO service_role;
RESET ROLE;
CREATE POLICY member_read ON controlplane.effects FOR SELECT TO authenticated USING(EXISTS(SELECT 1 FROM controlplane.members m WHERE m.tenant=effects.tenant AND m.subject=auth.uid() AND m.active));
CREATE POLICY member_read ON controlplane.receipts FOR SELECT TO authenticated USING(EXISTS(SELECT 1 FROM controlplane.members m WHERE m.tenant=receipts.tenant AND m.subject=auth.uid() AND m.active));
CREATE POLICY member_read ON controlplane.replays FOR SELECT TO authenticated USING(EXISTS(SELECT 1 FROM controlplane.members m WHERE m.tenant=replays.tenant AND m.subject=auth.uid() AND m.active));
COMMIT;
