-- Test harness ONLY. A managed provider creates auth.uid from verified JWT.
CREATE ROLE authenticated NOLOGIN NOINHERIT;
CREATE ROLE anon NOLOGIN NOINHERIT;
CREATE SCHEMA auth;
CREATE FUNCTION auth.uid() RETURNS uuid LANGUAGE sql STABLE SET search_path='' AS $$
 SELECT NULLIF(pg_catalog.current_setting('test.verified_subject',true),'')::uuid
$$;
REVOKE ALL ON SCHEMA auth FROM PUBLIC;
REVOKE EXECUTE ON FUNCTION auth.uid() FROM PUBLIC;
GRANT USAGE ON SCHEMA auth TO authenticated;
GRANT EXECUTE ON FUNCTION auth.uid() TO authenticated;
CREATE ROLE service_role NOLOGIN NOINHERIT BYPASSRLS;
