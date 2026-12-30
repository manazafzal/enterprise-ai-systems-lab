BEGIN;
CREATE SCHEMA portfolio_v3_atlas;
REVOKE ALL ON SCHEMA portfolio_v3_atlas FROM PUBLIC, anon, authenticated, service_role;
CREATE TABLE portfolio_v3_atlas.incidents (
  tenant_id text NOT NULL CHECK (tenant_id ~ '^[a-z0-9_-]{1,64}$'),
  incident_id text NOT NULL CHECK (incident_id ~ '^[a-z0-9_-]{1,64}$'),
  version integer NOT NULL CHECK (version>0),
  title text NOT NULL CHECK(length(title) BETWEEN 1 AND 200),
  source_kind text NOT NULL CHECK(source_kind IN ('provider_public_notice','owned_local_otel_fixture')),
  source_url text,
  manifest_sha256 text NOT NULL CHECK(manifest_sha256 ~ '^[0-9a-f]{64}$'),
  public_demo boolean NOT NULL DEFAULT false,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY(tenant_id,incident_id,version),
  CHECK((source_kind='provider_public_notice' AND source_url LIKE 'https://status.cloud.google.com/incidents/%')
        OR (source_kind='owned_local_otel_fixture' AND source_url IS NULL)),
  CHECK(NOT public_demo OR tenant_id='public-study')
);
CREATE TABLE portfolio_v3_atlas.observations (
  tenant_id text NOT NULL,
  incident_id text NOT NULL,
  version integer NOT NULL,
  observation_id text NOT NULL CHECK(length(observation_id) BETWEEN 1 AND 80),
  published_at timestamptz NOT NULL,
  kind text NOT NULL CHECK(kind IN ('SYMPTOM','DEPENDENCY','RECOVERY','ATTRIBUTION','OTEL_SPAN')),
  asserted_class text,
  signal_group text NOT NULL CHECK(length(signal_group) BETWEEN 1 AND 80),
  details jsonb NOT NULL CHECK(jsonb_typeof(details)='object' AND pg_column_size(details)<10000),
  PRIMARY KEY(tenant_id,incident_id,version,observation_id),
  FOREIGN KEY(tenant_id,incident_id,version) REFERENCES portfolio_v3_atlas.incidents,
  CHECK((kind='ATTRIBUTION' AND asserted_class IN ('SHARED_CONTROL_PLANE','REGIONAL_NETWORK_CAPACITY','INDEPENDENT_PRODUCT','OTHER_UNKNOWN'))
        OR (kind<>'ATTRIBUTION' AND asserted_class IS NULL))
);
CREATE INDEX atlas_v3_observation_time ON portfolio_v3_atlas.observations(tenant_id,incident_id,version,published_at);
CREATE TABLE portfolio_v3_atlas.audit_outcomes (
  tenant_id text NOT NULL, incident_id text NOT NULL, version integer NOT NULL,
  run_id text NOT NULL CHECK(length(run_id) BETWEEN 1 AND 80),
  as_of timestamptz NOT NULL,
  engine_version text NOT NULL CHECK(length(engine_version) BETWEEN 1 AND 80),
  status text NOT NULL CHECK(status IN ('REVIEW','NO_FAILURE_OBSERVED','REPEATED_ONE_MINIMAL_LOCAL_FIXTURE',
                                   'PROVIDER_PRELIMINARY_ATTRIBUTION','PROVIDER_FINAL_ATTRIBUTION','REPEATED_ORDERED_SEQUENCE')),
  result jsonb NOT NULL CHECK(jsonb_typeof(result)='object' AND pg_column_size(result)<200000),
  result_sha256 text NOT NULL CHECK(result_sha256 ~ '^[0-9a-f]{64}$'),
  PRIMARY KEY(tenant_id,incident_id,version,run_id),
  FOREIGN KEY(tenant_id,incident_id,version) REFERENCES portfolio_v3_atlas.incidents
);
CREATE TABLE portfolio_v3_atlas.evaluated_hypotheses (
  tenant_id text NOT NULL, incident_id text NOT NULL, version integer NOT NULL, run_id text NOT NULL,
  hypothesis_id text NOT NULL CHECK(length(hypothesis_id) BETWEEN 1 AND 100),
  disposition text NOT NULL CHECK(disposition IN ('PROVIDER_ATTRIBUTED','NOT_ESTABLISHED','OBSERVED_LEAF','REPEATED_INTERVENTION_MEMBER')),
  witnesses jsonb NOT NULL CHECK(jsonb_typeof(witnesses)='array' AND pg_column_size(witnesses)<5000),
  PRIMARY KEY(tenant_id,incident_id,version,run_id,hypothesis_id,disposition),
  FOREIGN KEY(tenant_id,incident_id,version,run_id) REFERENCES portfolio_v3_atlas.audit_outcomes
);
ALTER TABLE portfolio_v3_atlas.incidents ENABLE ROW LEVEL SECURITY;
ALTER TABLE portfolio_v3_atlas.observations ENABLE ROW LEVEL SECURITY;
ALTER TABLE portfolio_v3_atlas.audit_outcomes ENABLE ROW LEVEL SECURITY;
ALTER TABLE portfolio_v3_atlas.evaluated_hypotheses ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON ALL TABLES IN SCHEMA portfolio_v3_atlas FROM PUBLIC, anon, authenticated, service_role;
CREATE FUNCTION portfolio_v3_atlas.immutable_row() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN RAISE EXCEPTION 'atlas evidence is append-only'; END; $$;
REVOKE ALL ON FUNCTION portfolio_v3_atlas.immutable_row() FROM PUBLIC;
CREATE TRIGGER incidents_immutable BEFORE UPDATE OR DELETE ON portfolio_v3_atlas.incidents
FOR EACH ROW EXECUTE FUNCTION portfolio_v3_atlas.immutable_row();
CREATE TRIGGER observations_immutable BEFORE UPDATE OR DELETE ON portfolio_v3_atlas.observations
FOR EACH ROW EXECUTE FUNCTION portfolio_v3_atlas.immutable_row();
CREATE TRIGGER audit_immutable BEFORE UPDATE OR DELETE ON portfolio_v3_atlas.audit_outcomes
FOR EACH ROW EXECUTE FUNCTION portfolio_v3_atlas.immutable_row();
CREATE TRIGGER hypotheses_immutable BEFORE UPDATE OR DELETE ON portfolio_v3_atlas.evaluated_hypotheses
FOR EACH ROW EXECUTE FUNCTION portfolio_v3_atlas.immutable_row();

-- Fixed public-synthetic/public-notice reader. Private schema is not exposed to
-- PostgREST and all app roles are denied direct table access. This deliberately
-- uses a restricted definer function owned by migration owner, with a fixed
-- tenant predicate and no dynamic SQL. Only the server role can invoke it.
CREATE FUNCTION public.portfolio_v3_atlas_demo(p_case text) RETURNS jsonb
LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE
  i portfolio_v3_atlas.incidents%ROWTYPE;
  obs jsonb;
  audits jsonb;
  hypotheses jsonb;
  checks jsonb;
BEGIN
  IF p_case IS NULL OR p_case NOT IN ('gcp-2025-06-12','gcp-2026-08-20','masked-chain',
      'missing-span','unstable-repeat','healthy-complete','budget-review','order-sensitive') THEN
    RAISE EXCEPTION 'Unknown curated case' USING ERRCODE='22023';
  END IF;
  SELECT * INTO STRICT i FROM portfolio_v3_atlas.incidents
   WHERE tenant_id='public-study' AND incident_id=p_case AND public_demo
   ORDER BY version DESC LIMIT 1;
  SELECT COALESCE(jsonb_agg(jsonb_build_object('id',o.observation_id,'published_at',o.published_at,
      'kind',o.kind,'signal_group',o.signal_group,'asserted_class',o.asserted_class,'details',o.details)
      ORDER BY o.published_at,o.observation_id),'[]'::jsonb) INTO obs
   FROM portfolio_v3_atlas.observations o WHERE (o.tenant_id,o.incident_id,o.version)=(i.tenant_id,i.incident_id,i.version);
  SELECT COALESCE(jsonb_agg(jsonb_build_object('run_id',a.run_id,'as_of',a.as_of,'engine_version',a.engine_version,
      'status',a.status,'result_sha256',a.result_sha256,'result',a.result) ORDER BY a.as_of,a.run_id),'[]'::jsonb)
    INTO audits FROM portfolio_v3_atlas.audit_outcomes a
    WHERE (a.tenant_id,a.incident_id,a.version)=(i.tenant_id,i.incident_id,i.version);
  SELECT COALESCE(jsonb_agg(jsonb_build_object('run_id',h.run_id,'hypothesis_id',h.hypothesis_id,
      'disposition',h.disposition,'witnesses',h.witnesses) ORDER BY h.run_id,h.hypothesis_id,h.disposition),
      '[]'::jsonb) INTO hypotheses FROM portfolio_v3_atlas.evaluated_hypotheses h
    WHERE (h.tenant_id,h.incident_id,h.version)=(i.tenant_id,i.incident_id,i.version);
  IF i.source_kind='provider_public_notice' THEN
    -- Independently replay as-of visibility and explicit attribution from stored observation facts.
    SELECT jsonb_agg(jsonb_build_object('run_id',a.run_id,
      'visible_count',q.n,'distinct_assertions',q.c,'recomputed_attribution',CASE WHEN q.c=1 THEN q.claim ELSE NULL END,
      'pass',q.n=(a.result->>'visible_count')::integer AND
        ((q.c=1 AND q.claim=a.result->>'attribution' AND
            a.status=CASE WHEN q.final THEN 'PROVIDER_FINAL_ATTRIBUTION' ELSE 'PROVIDER_PRELIMINARY_ATTRIBUTION' END)
         OR (q.c<>1 AND a.status='REVIEW' AND a.result->>'attribution' IS NULL))) ORDER BY a.as_of,a.run_id)
    INTO checks FROM portfolio_v3_atlas.audit_outcomes a CROSS JOIN LATERAL
      (SELECT count(*) n,count(DISTINCT o.asserted_class) c,min(o.asserted_class) claim,
              COALESCE(bool_or(o.kind='ATTRIBUTION' AND o.details->>'phase'='FINAL'),false) final
       FROM portfolio_v3_atlas.observations o WHERE (o.tenant_id,o.incident_id,o.version)=(a.tenant_id,a.incident_id,a.version)
         AND o.published_at<=a.as_of) q
    WHERE (a.tenant_id,a.incident_id,a.version)=(i.tenant_id,i.incident_id,i.version);
  ELSE
    -- Recompute success counts and consumed budget from persisted observed trial outcomes.
    SELECT jsonb_agg(jsonb_build_object('run_id',a.run_id,'execution_count',q.n,'groups',q.groups,'baseline_reset_count',q.reset_count,
      'pass',q.n=(a.result->>'executions')::integer AND q.n<=(a.result->>'max_executions')::integer
             AND q.groups>0 AND q.match AND q.reset_count=1 AND
             (a.status<>'REPEATED_ORDERED_SEQUENCE' OR (
              a.result->>'reverse_state'='FAILURE' AND a.result->>'strict_superset_state'='FAILURE' AND
              EXISTS (SELECT 1 FROM jsonb_array_elements(a.result->'trial_groups') x
                WHERE x->'repairs'=a.result->'ordered_sequence' AND x->>'state'='SUCCESS') AND
              EXISTS (SELECT 1 FROM jsonb_array_elements(a.result->'trial_groups') x
                WHERE x->'repairs'=a.result->'reverse_sequence' AND x->>'state'='FAILURE') AND
              EXISTS (SELECT 1 FROM jsonb_array_elements(a.result->'trial_groups') x
                WHERE x->'repairs'=a.result->'strict_superset_sequence' AND x->>'state'='FAILURE'))))) INTO checks
    FROM portfolio_v3_atlas.audit_outcomes a CROSS JOIN LATERAL (
      SELECT count(*) groups,COALESCE(sum((g->>'repeats')::int),0) n,
        (SELECT count(DISTINCT t->>'reset_sha256') FROM jsonb_array_elements(a.result->'trial_groups') j
           CROSS JOIN LATERAL jsonb_array_elements(j->'trials') t) reset_count,
        COALESCE(bool_and(
          jsonb_array_length(g->'trials')=(g->>'repeats')::int AND
          (SELECT count(*) FROM jsonb_array_elements(g->'trials') t
            WHERE (t->>'complete')::boolean AND (t->>'failed_routes')::integer=0)=(g->>'successes')::int),false) match
      FROM jsonb_array_elements(a.result->'trial_groups') g
    ) q WHERE (a.tenant_id,a.incident_id,a.version)=(i.tenant_id,i.incident_id,i.version);
  END IF;
  RETURN jsonb_build_object('schema_version','portfolio-v3-atlas/1','incident',jsonb_build_object(
      'case',i.incident_id,'title',i.title,'version',i.version,'source_kind',i.source_kind,
      'source_url',i.source_url,'manifest_sha256',i.manifest_sha256),
    'observations',obs,'audit_outcomes',audits,'hypotheses',hypotheses,'replay_checks',COALESCE(checks,'[]'::jsonb),
    'health',jsonb_build_object('database_read',true,'observation_count',jsonb_array_length(obs),
      'audit_count',jsonb_array_length(audits),'all_replay_checks_pass',
      COALESCE((SELECT bool_and((c->>'pass')::boolean) FROM jsonb_array_elements(checks) c),false),
      'live_processes_reexecuted',false,'production_root_cause_proven',false),
    'limits','Public provider facts or owned local synthetic traces; no production causal certainty, network probing, or external action. Server rechecks immutable stored evidence, not new service execution.');
END; $$;
REVOKE ALL ON FUNCTION public.portfolio_v3_atlas_demo(text) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.portfolio_v3_atlas_demo(text) TO service_role;
COMMIT;
