BEGIN;
SET LOCAL ROLE controlplane_owner;
CREATE TABLE controlplane.intents(
 tenant uuid NOT NULL REFERENCES controlplane.tenants(id), id uuid NOT NULL,
 actor uuid NOT NULL, actor_epoch bigint NOT NULL,
 nonce uuid NOT NULL, policy_version integer NOT NULL, policy_digest bytea NOT NULL,
 amount_cents bigint NOT NULL CHECK(amount_cents BETWEEN 1 AND 50000),
 destination text NOT NULL CHECK(destination='local:sandbox:credit'),
 expires_at timestamptz NOT NULL, digest bytea NOT NULL CHECK(octet_length(digest)=32),
 created_at timestamptz NOT NULL, PRIMARY KEY(tenant,id), UNIQUE(tenant,nonce), UNIQUE(tenant,id,digest),
 FOREIGN KEY(tenant,actor) REFERENCES controlplane.members(tenant,subject),
 FOREIGN KEY(tenant,policy_version,policy_digest) REFERENCES controlplane.policies(tenant,version,digest)
);
CREATE TABLE controlplane.approvals(
 tenant uuid NOT NULL, intent uuid NOT NULL, digest bytea NOT NULL,
 reviewer uuid NOT NULL, reviewer_epoch bigint NOT NULL, created_at timestamptz NOT NULL,
 PRIMARY KEY(tenant,intent,reviewer), FOREIGN KEY(tenant,intent,digest) REFERENCES controlplane.intents(tenant,id,digest),
 FOREIGN KEY(tenant,reviewer) REFERENCES controlplane.members(tenant,subject)
);
CREATE FUNCTION controlplane.intent_digest(t uuid,i uuid,u uuid,e bigint,n uuid,v integer,p bytea,a bigint,d text,x timestamptz) RETURNS bytea
 LANGUAGE sql IMMUTABLE SET search_path='' AS $$
 SELECT pg_catalog.sha256(pg_catalog.convert_to(pg_catalog.jsonb_build_array('v1',t,i,u,e,n,v,pg_catalog.encode(p,'hex'),a,d,extract(epoch FROM x))::text,'UTF8')) $$;
ALTER TABLE controlplane.intents ADD CHECK(digest=controlplane.intent_digest(tenant,id,actor,actor_epoch,nonce,policy_version,policy_digest,amount_cents,destination,expires_at));
CREATE TRIGGER intent_immutable BEFORE UPDATE OR DELETE ON controlplane.intents FOR EACH ROW EXECUTE FUNCTION controlplane.immutable();
CREATE TRIGGER approval_immutable BEFORE UPDATE OR DELETE ON controlplane.approvals FOR EACH ROW EXECUTE FUNCTION controlplane.immutable();
DO $$ DECLARE n text; BEGIN FOREACH n IN ARRAY ARRAY['intents','approvals'] LOOP
 EXECUTE pg_catalog.format('ALTER TABLE controlplane.%I ENABLE ROW LEVEL SECURITY',n);
 EXECUTE pg_catalog.format('ALTER TABLE controlplane.%I FORCE ROW LEVEL SECURITY',n);
 EXECUTE pg_catalog.format('CREATE POLICY internal ON controlplane.%I TO controlplane_owner USING(true) WITH CHECK(true)',n);
 EXECUTE pg_catalog.format('GRANT SELECT ON controlplane.%I TO authenticated',n);
 END LOOP; END $$;
-- The tenant row lock is shared across every controlled membership/policy/intent/approval/effect mutation.
CREATE FUNCTION controlplane.issue(t uuid,subject0 uuid,n uuid,a bigint,d text) RETURNS controlplane.intents
 LANGUAGE plpgsql SECURITY DEFINER SET search_path='' AS $$
 DECLARE u uuid; e bigint; p controlplane.policies; i uuid:=pg_catalog.gen_random_uuid(); x timestamptz; z controlplane.intents;
 BEGIN
 PERFORM 1 FROM controlplane.tenants WHERE id=t FOR UPDATE;
 u:=controlplane.require_role(t,subject0,'operator');
 SELECT epoch INTO STRICT e FROM controlplane.members WHERE tenant=t AND subject=u;
 SELECT p0.* INTO STRICT p FROM controlplane.active_policy ap JOIN controlplane.policies p0 USING(tenant,version) WHERE ap.tenant=t;
 IF n IS NULL OR a IS NULL OR a<1 OR a>p.max_cents OR d IS DISTINCT FROM 'local:sandbox:credit' THEN RAISE EXCEPTION 'invalid intent' USING ERRCODE='22023'; END IF;
 x:=pg_catalog.clock_timestamp()+interval '5 minutes';
 INSERT INTO controlplane.intents VALUES(t,i,u,e,n,p.version,p.digest,a,d,x,controlplane.intent_digest(t,i,u,e,n,p.version,p.digest,a,d,x),pg_catalog.clock_timestamp()) RETURNING * INTO z;
 RETURN z;
 END $$;
CREATE FUNCTION controlplane.approve(t uuid,subject0 uuid,i uuid,h bytea) RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path='' AS $$
 DECLARE u uuid; z controlplane.intents; e bigint;
 BEGIN
 PERFORM 1 FROM controlplane.tenants WHERE id=t FOR UPDATE;
 u:=controlplane.require_role(t,subject0,'reviewer');
 SELECT * INTO z FROM controlplane.intents WHERE tenant=t AND id=i;
 IF NOT FOUND OR z.actor=u OR z.digest IS DISTINCT FROM h OR z.expires_at<=pg_catalog.clock_timestamp() OR NOT EXISTS(SELECT 1 FROM controlplane.active_policy ap WHERE ap.tenant=t AND ap.version=z.policy_version) THEN RAISE EXCEPTION 'invalid approval' USING ERRCODE='42501'; END IF;
 SELECT epoch INTO STRICT e FROM controlplane.members WHERE tenant=t AND subject=u;
 INSERT INTO controlplane.approvals VALUES(t,i,h,u,e,pg_catalog.clock_timestamp());
 END $$;
GRANT EXECUTE ON FUNCTION controlplane.issue(uuid,uuid,uuid,bigint,text),controlplane.approve(uuid,uuid,uuid,bytea) TO service_role;
RESET ROLE;
CREATE POLICY member_read ON controlplane.intents FOR SELECT TO authenticated USING(EXISTS(SELECT 1 FROM controlplane.members m WHERE m.tenant=intents.tenant AND m.subject=auth.uid() AND m.active));
CREATE POLICY member_read ON controlplane.approvals FOR SELECT TO authenticated USING(EXISTS(SELECT 1 FROM controlplane.members m WHERE m.tenant=approvals.tenant AND m.subject=auth.uid() AND m.active));
COMMIT;
