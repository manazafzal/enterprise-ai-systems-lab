BEGIN;
-- Run as isolated database administrator. Must not be granted to API-facing roles.
CREATE ROLE controlplane_owner NOLOGIN NOINHERIT NOBYPASSRLS;
CREATE SCHEMA controlplane AUTHORIZATION controlplane_owner;
REVOKE ALL ON SCHEMA controlplane FROM PUBLIC;
GRANT USAGE ON SCHEMA controlplane TO authenticated;
GRANT USAGE ON SCHEMA auth TO controlplane_owner;
GRANT EXECUTE ON FUNCTION auth.uid() TO controlplane_owner;
SET LOCAL ROLE controlplane_owner;
ALTER DEFAULT PRIVILEGES REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC;
CREATE TABLE controlplane.tenants (
 id uuid PRIMARY KEY, label text NOT NULL CHECK(length(label) BETWEEN 1 AND 100)
);
CREATE TABLE controlplane.members (
 tenant uuid NOT NULL REFERENCES controlplane.tenants(id),
 subject uuid NOT NULL, role text NOT NULL CHECK(role IN ('operator','reviewer')),
 active boolean NOT NULL DEFAULT true, epoch bigint NOT NULL DEFAULT 1 CHECK(epoch>0),
 PRIMARY KEY(tenant,subject)
);
CREATE TABLE controlplane.policies (
 tenant uuid NOT NULL REFERENCES controlplane.tenants(id), version integer NOT NULL CHECK(version>0),
 max_cents bigint NOT NULL CHECK(max_cents BETWEEN 1 AND 50000),
 quorum integer NOT NULL CHECK(quorum BETWEEN 1 AND 2),
 digest bytea NOT NULL CHECK(octet_length(digest)=32),
 PRIMARY KEY(tenant,version), UNIQUE(tenant,version,digest)
);
CREATE TABLE controlplane.active_policy (
 tenant uuid PRIMARY KEY REFERENCES controlplane.tenants(id),
 version integer NOT NULL,
 FOREIGN KEY(tenant,version) REFERENCES controlplane.policies(tenant,version)
);
-- DB-local canonical encoding, NOT RFC8785. Typed values serialized as jsonb; policy binds all fields.
CREATE FUNCTION controlplane.policy_digest(t uuid,v integer,m bigint,q integer) RETURNS bytea
 LANGUAGE sql IMMUTABLE SET search_path='' AS $$
 SELECT pg_catalog.sha256(pg_catalog.convert_to(pg_catalog.jsonb_build_array(t,v,m,q)::text,'UTF8')) $$;
ALTER TABLE controlplane.policies ADD CHECK(digest=controlplane.policy_digest(tenant,version,max_cents,quorum));
-- Reads trust only verified gateway auth.uid() + current authoritative membership; not app_metadata or request subject.
CREATE FUNCTION controlplane.is_member(t uuid) RETURNS boolean
 LANGUAGE sql STABLE SECURITY DEFINER SET search_path='' AS $$
 SELECT EXISTS(SELECT 1 FROM controlplane.members m WHERE m.tenant=t AND m.subject=auth.uid() AND m.active)
 $$;
CREATE FUNCTION controlplane.require_role(t uuid,r text) RETURNS uuid
 LANGUAGE plpgsql SECURITY DEFINER SET search_path='' AS $$
 DECLARE u uuid := auth.uid();
 BEGIN
   IF u IS NULL OR NOT EXISTS(SELECT 1 FROM controlplane.members m WHERE m.tenant=t AND m.subject=u AND m.role=r AND m.active)
   THEN RAISE EXCEPTION 'not authorized' USING ERRCODE='42501'; END IF;
   RETURN u;
 END $$;
CREATE FUNCTION controlplane.immutable() RETURNS trigger LANGUAGE plpgsql SET search_path='' AS $$
 BEGIN RAISE EXCEPTION 'immutable record' USING ERRCODE='55000'; END $$;
CREATE TRIGGER policy_immutable BEFORE UPDATE OR DELETE ON controlplane.policies
 FOR EACH ROW EXECUTE FUNCTION controlplane.immutable();
-- Internal privileged role, never exposed. FORCE RLS does not restrain superuser or BYPASSRLS.
ALTER TABLE controlplane.members ENABLE ROW LEVEL SECURITY;
ALTER TABLE controlplane.members FORCE ROW LEVEL SECURITY;
CREATE POLICY members_internal ON controlplane.members TO controlplane_owner USING(true) WITH CHECK(true);
DO $$ DECLARE n text; BEGIN
 FOREACH n IN ARRAY ARRAY['tenants','policies','active_policy'] LOOP
 EXECUTE pg_catalog.format('ALTER TABLE controlplane.%I ENABLE ROW LEVEL SECURITY',n);
 EXECUTE pg_catalog.format('ALTER TABLE controlplane.%I FORCE ROW LEVEL SECURITY',n);
 EXECUTE pg_catalog.format('CREATE POLICY internal ON controlplane.%I TO controlplane_owner USING(true) WITH CHECK(true)',n);
 END LOOP;
END $$;
CREATE POLICY tenant_read ON controlplane.tenants FOR SELECT TO authenticated USING(controlplane.is_member(id));
CREATE POLICY policy_read ON controlplane.policies FOR SELECT TO authenticated USING(controlplane.is_member(tenant));
CREATE POLICY active_read ON controlplane.active_policy FOR SELECT TO authenticated USING(controlplane.is_member(tenant));
GRANT SELECT ON controlplane.tenants,controlplane.policies,controlplane.active_policy TO authenticated;
GRANT EXECUTE ON FUNCTION controlplane.is_member(uuid) TO authenticated;
COMMIT;
