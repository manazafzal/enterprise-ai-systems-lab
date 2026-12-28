BEGIN;
SET LOCAL ROLE controlplane_owner;
-- Administrative onboarding/revocation/promotion is a trusted offline role operation only.
CREATE FUNCTION controlplane.set_member(t uuid,u uuid,r text,onoff boolean) RETURNS void
 LANGUAGE plpgsql SET search_path='' AS $$
 BEGIN
 PERFORM 1 FROM controlplane.tenants WHERE id=t FOR UPDATE;
 INSERT INTO controlplane.members VALUES(t,u,r,onoff,1)
 ON CONFLICT(tenant,subject) DO UPDATE SET role=excluded.role,active=excluded.active,epoch=controlplane.members.epoch+1;
 END $$;
CREATE FUNCTION controlplane.promote_policy(t uuid,v integer,m bigint,q integer) RETURNS void
 LANGUAGE plpgsql SET search_path='' AS $$
 BEGIN
 PERFORM 1 FROM controlplane.tenants WHERE id=t FOR UPDATE;
 IF EXISTS(SELECT 1 FROM controlplane.active_policy WHERE tenant=t AND version>=v) THEN RAISE EXCEPTION 'policy rollback forbidden' USING ERRCODE='22023'; END IF;
 INSERT INTO controlplane.policies VALUES(t,v,m,q,controlplane.policy_digest(t,v,m,q));
 INSERT INTO controlplane.active_policy VALUES(t,v) ON CONFLICT(tenant) DO UPDATE SET version=excluded.version;
 END $$;
-- Prevent accidental owner truncation of append-only tables. DBA can disable triggers: not WORM.
DO $$ DECLARE n text; BEGIN FOREACH n IN ARRAY ARRAY['policies','intents','approvals','effects','receipts','replays'] LOOP
 EXECUTE pg_catalog.format('CREATE TRIGGER no_truncate BEFORE TRUNCATE ON controlplane.%I FOR EACH STATEMENT EXECUTE FUNCTION controlplane.immutable()',n);
 END LOOP; END $$;
REVOKE ALL ON ALL TABLES IN SCHEMA controlplane FROM PUBLIC;
REVOKE INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER ON ALL TABLES IN SCHEMA controlplane FROM authenticated, service_role;
REVOKE EXECUTE ON ALL FUNCTIONS IN SCHEMA controlplane FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA controlplane FROM service_role;
COMMIT;
