BEGIN;
INSERT INTO portfolio_v3_atlas.incidents (tenant_id,incident_id,version,title,source_kind,source_url,manifest_sha256,public_demo) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'Global multi-product service disruption',
'provider_public_notice',
'https://status.cloud.google.com/incidents/ow5i3PPK96RduMcb1SsW',
'f4f4f7d47129f3e909996d825461bedad245faeb3fc0a86622d3a63ebb19707f',
true
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'j-01',
'2025-06-12T18:46:00Z',
'SYMPTOM',
'broad_api_impact',
NULL,
'{
  "id": "j-01",
  "published_at": "2025-06-12T18:46:00Z",
  "kind": "SYMPTOM",
  "phase": "INITIAL",
  "signal_group": "broad_api_impact",
  "scope": "global",
  "asserted_class": null,
  "summary": "Provider announced impairment across multiple cloud products."
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'j-02',
'2025-06-12T18:59:00Z',
'SYMPTOM',
'broad_api_impact',
NULL,
'{
  "id": "j-02",
  "published_at": "2025-06-12T18:59:00Z",
  "kind": "SYMPTOM",
  "phase": "INITIAL",
  "signal_group": "broad_api_impact",
  "scope": "global",
  "asserted_class": null,
  "summary": "API-request symptoms reported while investigation continued."
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'j-03',
'2025-06-12T19:41:00Z',
'DEPENDENCY',
'shared_recovery',
NULL,
'{
  "id": "j-03",
  "published_at": "2025-06-12T19:41:00Z",
  "kind": "DEPENDENCY",
  "phase": "MITIGATION",
  "signal_group": "shared_recovery",
  "scope": "global",
  "asserted_class": null,
  "summary": "Provider identified a shared underlying dependency and differential regional recovery; precise cause not disclosed in this update."
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'j-04',
'2025-06-12T20:16:00Z',
'RECOVERY',
'shared_recovery',
NULL,
'{
  "id": "j-04",
  "published_at": "2025-06-12T20:16:00Z",
  "kind": "RECOVERY",
  "phase": "MITIGATION",
  "signal_group": "shared_recovery",
  "scope": "global",
  "asserted_class": null,
  "summary": "Mitigation applied; primary infrastructure recovery still incomplete in one region."
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'j-05',
'2025-06-12T23:13:00Z',
'RECOVERY',
'residual_impact',
NULL,
'{
  "id": "j-05",
  "published_at": "2025-06-12T23:13:00Z",
  "kind": "RECOVERY",
  "phase": "RESIDUAL",
  "signal_group": "residual_impact",
  "scope": "global",
  "asserted_class": null,
  "summary": "Provider still reported residual data-processing, inference and health-dashboard effects."
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'j-06',
'2025-06-13T01:27:00Z',
'RECOVERY',
'residual_impact',
NULL,
'{
  "id": "j-06",
  "published_at": "2025-06-13T01:27:00Z",
  "kind": "RECOVERY",
  "phase": "RECOVERED",
  "signal_group": "residual_impact",
  "scope": "global",
  "asserted_class": null,
  "summary": "Provider announced service recovery after residual inference effects cleared."
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'j-07',
'2025-06-13T06:34:00Z',
'ATTRIBUTION',
'provider_cause',
'SHARED_CONTROL_PLANE',
'{
  "id": "j-07",
  "published_at": "2025-06-13T06:34:00Z",
  "kind": "ATTRIBUTION",
  "phase": "PRELIMINARY",
  "signal_group": "provider_cause",
  "scope": "global",
  "asserted_class": "SHARED_CONTROL_PLANE",
  "summary": "Preliminary report attributed the disruption to the shared API-control platform."
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'j-08',
'2025-06-13T23:45:00Z',
'ATTRIBUTION',
'provider_cause',
'SHARED_CONTROL_PLANE',
'{
  "id": "j-08",
  "published_at": "2025-06-13T23:45:00Z",
  "kind": "ATTRIBUTION",
  "phase": "FINAL",
  "signal_group": "provider_cause",
  "scope": "global",
  "asserted_class": "SHARED_CONTROL_PLANE",
  "summary": "Detailed report confirmed the provider''s shared-control-plane attribution and explained residual recovery."
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.audit_outcomes (tenant_id,incident_id,version,run_id,as_of,engine_version,status,result,result_sha256) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-01',
'2025-06-12T18:46:00Z',
'atlas-v3-local-1',
'REVIEW',
'{
  "incident": "gcp-2025-06-12",
  "as_of": "2025-06-12T18:46:00Z",
  "status": "REVIEW",
  "attribution": null,
  "reason": "Correlated symptoms/recovery alone cannot establish a cause.",
  "source_url": "https://status.cloud.google.com/incidents/ow5i3PPK96RduMcb1SsW",
  "correlated_signal_groups": [
    "broad_api_impact"
  ],
  "naive_scope_baseline": "SHARED_CONTROL_PLANE",
  "no_future_rows": true,
  "independent_causal_validation": false,
  "provider_claim_only": true,
  "visible_count": 1,
  "observation_ids": [
    "j-01"
  ]
}'::jsonb,
'411ad89a338dc8663c98211f13be24cb12ea6addb1f587772d4a76526b8e4878'
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-01',
'SHARED_CONTROL_PLANE',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-01',
'REGIONAL_NETWORK_CAPACITY',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-01',
'INDEPENDENT_PRODUCT',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-01',
'OTHER_UNKNOWN',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.audit_outcomes (tenant_id,incident_id,version,run_id,as_of,engine_version,status,result,result_sha256) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-02',
'2025-06-12T18:59:00Z',
'atlas-v3-local-1',
'REVIEW',
'{
  "incident": "gcp-2025-06-12",
  "as_of": "2025-06-12T18:59:00Z",
  "status": "REVIEW",
  "attribution": null,
  "reason": "Correlated symptoms/recovery alone cannot establish a cause.",
  "source_url": "https://status.cloud.google.com/incidents/ow5i3PPK96RduMcb1SsW",
  "correlated_signal_groups": [
    "broad_api_impact"
  ],
  "naive_scope_baseline": "SHARED_CONTROL_PLANE",
  "no_future_rows": true,
  "independent_causal_validation": false,
  "provider_claim_only": true,
  "visible_count": 2,
  "observation_ids": [
    "j-01",
    "j-02"
  ]
}'::jsonb,
'f060774d61825ee37b73badce91705c2ba310cd6763443bf577e51ff5de2fcb3'
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-02',
'SHARED_CONTROL_PLANE',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-02',
'REGIONAL_NETWORK_CAPACITY',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-02',
'INDEPENDENT_PRODUCT',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-02',
'OTHER_UNKNOWN',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.audit_outcomes (tenant_id,incident_id,version,run_id,as_of,engine_version,status,result,result_sha256) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-03',
'2025-06-12T19:41:00Z',
'atlas-v3-local-1',
'REVIEW',
'{
  "incident": "gcp-2025-06-12",
  "as_of": "2025-06-12T19:41:00Z",
  "status": "REVIEW",
  "attribution": null,
  "reason": "Correlated symptoms/recovery alone cannot establish a cause.",
  "source_url": "https://status.cloud.google.com/incidents/ow5i3PPK96RduMcb1SsW",
  "correlated_signal_groups": [
    "broad_api_impact",
    "shared_recovery"
  ],
  "naive_scope_baseline": "SHARED_CONTROL_PLANE",
  "no_future_rows": true,
  "independent_causal_validation": false,
  "provider_claim_only": true,
  "visible_count": 3,
  "observation_ids": [
    "j-01",
    "j-02",
    "j-03"
  ]
}'::jsonb,
'b9f11cdcb4c38c032fb3fa42dda76f79ac108b1975fbf248187f153abb115c56'
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-03',
'SHARED_CONTROL_PLANE',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-03',
'REGIONAL_NETWORK_CAPACITY',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-03',
'INDEPENDENT_PRODUCT',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-03',
'OTHER_UNKNOWN',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.audit_outcomes (tenant_id,incident_id,version,run_id,as_of,engine_version,status,result,result_sha256) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-04',
'2025-06-12T20:16:00Z',
'atlas-v3-local-1',
'REVIEW',
'{
  "incident": "gcp-2025-06-12",
  "as_of": "2025-06-12T20:16:00Z",
  "status": "REVIEW",
  "attribution": null,
  "reason": "Correlated symptoms/recovery alone cannot establish a cause.",
  "source_url": "https://status.cloud.google.com/incidents/ow5i3PPK96RduMcb1SsW",
  "correlated_signal_groups": [
    "broad_api_impact",
    "shared_recovery"
  ],
  "naive_scope_baseline": "SHARED_CONTROL_PLANE",
  "no_future_rows": true,
  "independent_causal_validation": false,
  "provider_claim_only": true,
  "visible_count": 4,
  "observation_ids": [
    "j-01",
    "j-02",
    "j-03",
    "j-04"
  ]
}'::jsonb,
'a2bb18110f623911be04f4e9e5011f9caf6a4e96a583e5435f4b24e6c4b8d8de'
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-04',
'SHARED_CONTROL_PLANE',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-04',
'REGIONAL_NETWORK_CAPACITY',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-04',
'INDEPENDENT_PRODUCT',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-04',
'OTHER_UNKNOWN',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.audit_outcomes (tenant_id,incident_id,version,run_id,as_of,engine_version,status,result,result_sha256) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-05',
'2025-06-12T23:13:00Z',
'atlas-v3-local-1',
'REVIEW',
'{
  "incident": "gcp-2025-06-12",
  "as_of": "2025-06-12T23:13:00Z",
  "status": "REVIEW",
  "attribution": null,
  "reason": "Correlated symptoms/recovery alone cannot establish a cause.",
  "source_url": "https://status.cloud.google.com/incidents/ow5i3PPK96RduMcb1SsW",
  "correlated_signal_groups": [
    "broad_api_impact",
    "residual_impact",
    "shared_recovery"
  ],
  "naive_scope_baseline": "SHARED_CONTROL_PLANE",
  "no_future_rows": true,
  "independent_causal_validation": false,
  "provider_claim_only": true,
  "visible_count": 5,
  "observation_ids": [
    "j-01",
    "j-02",
    "j-03",
    "j-04",
    "j-05"
  ]
}'::jsonb,
'bb15e19bc98778018fea3c2e08c73d15d164187a05640df32a7bf21da9d2034f'
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-05',
'SHARED_CONTROL_PLANE',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-05',
'REGIONAL_NETWORK_CAPACITY',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-05',
'INDEPENDENT_PRODUCT',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-05',
'OTHER_UNKNOWN',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.audit_outcomes (tenant_id,incident_id,version,run_id,as_of,engine_version,status,result,result_sha256) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-06',
'2025-06-13T01:27:00Z',
'atlas-v3-local-1',
'REVIEW',
'{
  "incident": "gcp-2025-06-12",
  "as_of": "2025-06-13T01:27:00Z",
  "status": "REVIEW",
  "attribution": null,
  "reason": "Correlated symptoms/recovery alone cannot establish a cause.",
  "source_url": "https://status.cloud.google.com/incidents/ow5i3PPK96RduMcb1SsW",
  "correlated_signal_groups": [
    "broad_api_impact",
    "residual_impact",
    "shared_recovery"
  ],
  "naive_scope_baseline": "SHARED_CONTROL_PLANE",
  "no_future_rows": true,
  "independent_causal_validation": false,
  "provider_claim_only": true,
  "visible_count": 6,
  "observation_ids": [
    "j-01",
    "j-02",
    "j-03",
    "j-04",
    "j-05",
    "j-06"
  ]
}'::jsonb,
'3023baaab0ae5c4290f17b24070418143bb4856a58d3efc9c4164e1d21caf124'
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-06',
'SHARED_CONTROL_PLANE',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-06',
'REGIONAL_NETWORK_CAPACITY',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-06',
'INDEPENDENT_PRODUCT',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-06',
'OTHER_UNKNOWN',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.audit_outcomes (tenant_id,incident_id,version,run_id,as_of,engine_version,status,result,result_sha256) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-07',
'2025-06-13T06:34:00Z',
'atlas-v3-local-1',
'PROVIDER_PRELIMINARY_ATTRIBUTION',
'{
  "incident": "gcp-2025-06-12",
  "as_of": "2025-06-13T06:34:00Z",
  "status": "PROVIDER_PRELIMINARY_ATTRIBUTION",
  "attribution": "SHARED_CONTROL_PLANE",
  "reason": "Provider reported this broad attribution; independent causation not proven.",
  "source_url": "https://status.cloud.google.com/incidents/ow5i3PPK96RduMcb1SsW",
  "correlated_signal_groups": [
    "broad_api_impact",
    "provider_cause",
    "residual_impact",
    "shared_recovery"
  ],
  "naive_scope_baseline": "SHARED_CONTROL_PLANE",
  "no_future_rows": true,
  "independent_causal_validation": false,
  "provider_claim_only": true,
  "visible_count": 7,
  "observation_ids": [
    "j-01",
    "j-02",
    "j-03",
    "j-04",
    "j-05",
    "j-06",
    "j-07"
  ]
}'::jsonb,
'930e93421ad26e40316e577ec173be54fe0676f52c8b41e64865c71c02005c44'
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-07',
'SHARED_CONTROL_PLANE',
'PROVIDER_ATTRIBUTED',
'[
  "j-07"
]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-07',
'REGIONAL_NETWORK_CAPACITY',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-07',
'INDEPENDENT_PRODUCT',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-07',
'OTHER_UNKNOWN',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.audit_outcomes (tenant_id,incident_id,version,run_id,as_of,engine_version,status,result,result_sha256) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-08',
'2025-06-13T23:45:00Z',
'atlas-v3-local-1',
'PROVIDER_FINAL_ATTRIBUTION',
'{
  "incident": "gcp-2025-06-12",
  "as_of": "2025-06-13T23:45:00Z",
  "status": "PROVIDER_FINAL_ATTRIBUTION",
  "attribution": "SHARED_CONTROL_PLANE",
  "reason": "Provider reported this broad attribution; independent causation not proven.",
  "source_url": "https://status.cloud.google.com/incidents/ow5i3PPK96RduMcb1SsW",
  "correlated_signal_groups": [
    "broad_api_impact",
    "provider_cause",
    "residual_impact",
    "shared_recovery"
  ],
  "naive_scope_baseline": "SHARED_CONTROL_PLANE",
  "no_future_rows": true,
  "independent_causal_validation": false,
  "provider_claim_only": true,
  "visible_count": 8,
  "observation_ids": [
    "j-01",
    "j-02",
    "j-03",
    "j-04",
    "j-05",
    "j-06",
    "j-07",
    "j-08"
  ]
}'::jsonb,
'440fc8b0fc2fdc094909f765ae8ff45d2b2a457c23ff1d00c0382501045bfdc9'
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-08',
'SHARED_CONTROL_PLANE',
'PROVIDER_ATTRIBUTED',
'[
  "j-07",
  "j-08"
]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-08',
'REGIONAL_NETWORK_CAPACITY',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-08',
'INDEPENDENT_PRODUCT',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2025-06-12',
1,
'asof-j-08',
'OTHER_UNKNOWN',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.incidents (tenant_id,incident_id,version,title,source_kind,source_url,manifest_sha256,public_demo) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'Oregon regional multi-product disruption',
'provider_public_notice',
'https://status.cloud.google.com/incidents/utF3FMFdQfwBzJcGG6vf',
'a3fe51e91ea79c643286df1c845bb6ecef18890460eea223b88137a97f86908c',
true
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'a-01',
'2026-08-20T16:44:00Z',
'SYMPTOM',
'regional_product_impact',
NULL,
'{
  "id": "a-01",
  "published_at": "2026-08-20T16:44:00Z",
  "kind": "SYMPTOM",
  "phase": "INITIAL",
  "signal_group": "regional_product_impact",
  "scope": "regional",
  "asserted_class": null,
  "summary": "Initial notice described degradation and latency in multiple Oregon-region products."
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'a-02',
'2026-08-20T17:13:00Z',
'RECOVERY',
'shared_recovery',
NULL,
'{
  "id": "a-02",
  "published_at": "2026-08-20T17:13:00Z",
  "kind": "RECOVERY",
  "phase": "MITIGATION",
  "signal_group": "shared_recovery",
  "scope": "regional",
  "asserted_class": null,
  "summary": "Mitigation underway with infrastructure recovery trends reported."
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'a-03',
'2026-08-20T17:32:00Z',
'RECOVERY',
'shared_recovery',
NULL,
'{
  "id": "a-03",
  "published_at": "2026-08-20T17:32:00Z",
  "kind": "RECOVERY",
  "phase": "MITIGATION",
  "signal_group": "shared_recovery",
  "scope": "regional",
  "asserted_class": null,
  "summary": "Recovery efforts continued across affected services."
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'a-04',
'2026-08-20T18:03:00Z',
'RECOVERY',
'residual_impact',
NULL,
'{
  "id": "a-04",
  "published_at": "2026-08-20T18:03:00Z",
  "kind": "RECOVERY",
  "phase": "RESIDUAL",
  "signal_group": "residual_impact",
  "scope": "regional",
  "asserted_class": null,
  "summary": "Broad mitigation reported while some individual products remained affected."
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'a-05',
'2026-08-20T19:21:00Z',
'RECOVERY',
'residual_impact',
NULL,
'{
  "id": "a-05",
  "published_at": "2026-08-20T19:21:00Z",
  "kind": "RECOVERY",
  "phase": "RESIDUAL",
  "signal_group": "residual_impact",
  "scope": "regional",
  "asserted_class": null,
  "summary": "Provider continued recovering remaining products."
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'a-06',
'2026-08-20T19:37:00Z',
'ATTRIBUTION',
'provider_cause',
'REGIONAL_NETWORK_CAPACITY',
'{
  "id": "a-06",
  "published_at": "2026-08-20T19:37:00Z",
  "kind": "ATTRIBUTION",
  "phase": "PRELIMINARY",
  "signal_group": "provider_cause",
  "scope": "regional",
  "asserted_class": "REGIONAL_NETWORK_CAPACITY",
  "summary": "Status update attributed degradation to unexpected regional network capacity loss during planned maintenance."
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'a-07',
'2026-08-25T06:20:00Z',
'ATTRIBUTION',
'provider_cause',
'REGIONAL_NETWORK_CAPACITY',
'{
  "id": "a-07",
  "published_at": "2026-08-25T06:20:00Z",
  "kind": "ATTRIBUTION",
  "phase": "PRELIMINARY",
  "signal_group": "provider_cause",
  "scope": "regional",
  "asserted_class": "REGIONAL_NETWORK_CAPACITY",
  "summary": "Preliminary report reaffirmed regional network capacity as the underlying explanation."
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'a-08',
'2026-08-27T21:45:00Z',
'ATTRIBUTION',
'provider_cause',
'REGIONAL_NETWORK_CAPACITY',
'{
  "id": "a-08",
  "published_at": "2026-08-27T21:45:00Z",
  "kind": "ATTRIBUTION",
  "phase": "FINAL",
  "signal_group": "provider_cause",
  "scope": "regional",
  "asserted_class": "REGIONAL_NETWORK_CAPACITY",
  "summary": "Detailed report reaffirmed the network-capacity attribution and differentiated recovery phases."
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.audit_outcomes (tenant_id,incident_id,version,run_id,as_of,engine_version,status,result,result_sha256) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-01',
'2026-08-20T16:44:00Z',
'atlas-v3-local-1',
'REVIEW',
'{
  "incident": "gcp-2026-08-20",
  "as_of": "2026-08-20T16:44:00Z",
  "status": "REVIEW",
  "attribution": null,
  "reason": "Correlated symptoms/recovery alone cannot establish a cause.",
  "source_url": "https://status.cloud.google.com/incidents/utF3FMFdQfwBzJcGG6vf",
  "correlated_signal_groups": [
    "regional_product_impact"
  ],
  "naive_scope_baseline": "REGIONAL_NETWORK_CAPACITY",
  "no_future_rows": true,
  "independent_causal_validation": false,
  "provider_claim_only": true,
  "visible_count": 1,
  "observation_ids": [
    "a-01"
  ]
}'::jsonb,
'ff0c8d79de1626c853375118fdaf39c0a63d9ad93ca9917ffd41d164b3af9f66'
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-01',
'SHARED_CONTROL_PLANE',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-01',
'REGIONAL_NETWORK_CAPACITY',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-01',
'INDEPENDENT_PRODUCT',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-01',
'OTHER_UNKNOWN',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.audit_outcomes (tenant_id,incident_id,version,run_id,as_of,engine_version,status,result,result_sha256) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-02',
'2026-08-20T17:13:00Z',
'atlas-v3-local-1',
'REVIEW',
'{
  "incident": "gcp-2026-08-20",
  "as_of": "2026-08-20T17:13:00Z",
  "status": "REVIEW",
  "attribution": null,
  "reason": "Correlated symptoms/recovery alone cannot establish a cause.",
  "source_url": "https://status.cloud.google.com/incidents/utF3FMFdQfwBzJcGG6vf",
  "correlated_signal_groups": [
    "regional_product_impact",
    "shared_recovery"
  ],
  "naive_scope_baseline": "REGIONAL_NETWORK_CAPACITY",
  "no_future_rows": true,
  "independent_causal_validation": false,
  "provider_claim_only": true,
  "visible_count": 2,
  "observation_ids": [
    "a-01",
    "a-02"
  ]
}'::jsonb,
'79bce70e7ab2626bbdaf51dd4886e5741f4b668872b8eebcf93e6a89ab32d094'
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-02',
'SHARED_CONTROL_PLANE',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-02',
'REGIONAL_NETWORK_CAPACITY',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-02',
'INDEPENDENT_PRODUCT',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-02',
'OTHER_UNKNOWN',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.audit_outcomes (tenant_id,incident_id,version,run_id,as_of,engine_version,status,result,result_sha256) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-03',
'2026-08-20T17:32:00Z',
'atlas-v3-local-1',
'REVIEW',
'{
  "incident": "gcp-2026-08-20",
  "as_of": "2026-08-20T17:32:00Z",
  "status": "REVIEW",
  "attribution": null,
  "reason": "Correlated symptoms/recovery alone cannot establish a cause.",
  "source_url": "https://status.cloud.google.com/incidents/utF3FMFdQfwBzJcGG6vf",
  "correlated_signal_groups": [
    "regional_product_impact",
    "shared_recovery"
  ],
  "naive_scope_baseline": "REGIONAL_NETWORK_CAPACITY",
  "no_future_rows": true,
  "independent_causal_validation": false,
  "provider_claim_only": true,
  "visible_count": 3,
  "observation_ids": [
    "a-01",
    "a-02",
    "a-03"
  ]
}'::jsonb,
'567384704a8e6213943eafe680c1bd1fce76c41133058bfa4358bdbef531f451'
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-03',
'SHARED_CONTROL_PLANE',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-03',
'REGIONAL_NETWORK_CAPACITY',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-03',
'INDEPENDENT_PRODUCT',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-03',
'OTHER_UNKNOWN',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.audit_outcomes (tenant_id,incident_id,version,run_id,as_of,engine_version,status,result,result_sha256) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-04',
'2026-08-20T18:03:00Z',
'atlas-v3-local-1',
'REVIEW',
'{
  "incident": "gcp-2026-08-20",
  "as_of": "2026-08-20T18:03:00Z",
  "status": "REVIEW",
  "attribution": null,
  "reason": "Correlated symptoms/recovery alone cannot establish a cause.",
  "source_url": "https://status.cloud.google.com/incidents/utF3FMFdQfwBzJcGG6vf",
  "correlated_signal_groups": [
    "regional_product_impact",
    "residual_impact",
    "shared_recovery"
  ],
  "naive_scope_baseline": "REGIONAL_NETWORK_CAPACITY",
  "no_future_rows": true,
  "independent_causal_validation": false,
  "provider_claim_only": true,
  "visible_count": 4,
  "observation_ids": [
    "a-01",
    "a-02",
    "a-03",
    "a-04"
  ]
}'::jsonb,
'7214ac63a4415694f465f77bd56cb5e328bb1191977dbfb61ddddc04dd833256'
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-04',
'SHARED_CONTROL_PLANE',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-04',
'REGIONAL_NETWORK_CAPACITY',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-04',
'INDEPENDENT_PRODUCT',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-04',
'OTHER_UNKNOWN',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.audit_outcomes (tenant_id,incident_id,version,run_id,as_of,engine_version,status,result,result_sha256) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-05',
'2026-08-20T19:21:00Z',
'atlas-v3-local-1',
'REVIEW',
'{
  "incident": "gcp-2026-08-20",
  "as_of": "2026-08-20T19:21:00Z",
  "status": "REVIEW",
  "attribution": null,
  "reason": "Correlated symptoms/recovery alone cannot establish a cause.",
  "source_url": "https://status.cloud.google.com/incidents/utF3FMFdQfwBzJcGG6vf",
  "correlated_signal_groups": [
    "regional_product_impact",
    "residual_impact",
    "shared_recovery"
  ],
  "naive_scope_baseline": "REGIONAL_NETWORK_CAPACITY",
  "no_future_rows": true,
  "independent_causal_validation": false,
  "provider_claim_only": true,
  "visible_count": 5,
  "observation_ids": [
    "a-01",
    "a-02",
    "a-03",
    "a-04",
    "a-05"
  ]
}'::jsonb,
'2177e4531646dab91d31badb87bf2add9e83fb2af42fa4fabf1edaa7c7b35880'
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-05',
'SHARED_CONTROL_PLANE',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-05',
'REGIONAL_NETWORK_CAPACITY',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-05',
'INDEPENDENT_PRODUCT',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-05',
'OTHER_UNKNOWN',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.audit_outcomes (tenant_id,incident_id,version,run_id,as_of,engine_version,status,result,result_sha256) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-06',
'2026-08-20T19:37:00Z',
'atlas-v3-local-1',
'PROVIDER_PRELIMINARY_ATTRIBUTION',
'{
  "incident": "gcp-2026-08-20",
  "as_of": "2026-08-20T19:37:00Z",
  "status": "PROVIDER_PRELIMINARY_ATTRIBUTION",
  "attribution": "REGIONAL_NETWORK_CAPACITY",
  "reason": "Provider reported this broad attribution; independent causation not proven.",
  "source_url": "https://status.cloud.google.com/incidents/utF3FMFdQfwBzJcGG6vf",
  "correlated_signal_groups": [
    "provider_cause",
    "regional_product_impact",
    "residual_impact",
    "shared_recovery"
  ],
  "naive_scope_baseline": "REGIONAL_NETWORK_CAPACITY",
  "no_future_rows": true,
  "independent_causal_validation": false,
  "provider_claim_only": true,
  "visible_count": 6,
  "observation_ids": [
    "a-01",
    "a-02",
    "a-03",
    "a-04",
    "a-05",
    "a-06"
  ]
}'::jsonb,
'ee1110d0c68157c7057eddf2dbe817c408fb34e44b67f43ca56d77270c95c1f6'
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-06',
'SHARED_CONTROL_PLANE',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-06',
'REGIONAL_NETWORK_CAPACITY',
'PROVIDER_ATTRIBUTED',
'[
  "a-06"
]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-06',
'INDEPENDENT_PRODUCT',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-06',
'OTHER_UNKNOWN',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.audit_outcomes (tenant_id,incident_id,version,run_id,as_of,engine_version,status,result,result_sha256) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-07',
'2026-08-25T06:20:00Z',
'atlas-v3-local-1',
'PROVIDER_PRELIMINARY_ATTRIBUTION',
'{
  "incident": "gcp-2026-08-20",
  "as_of": "2026-08-25T06:20:00Z",
  "status": "PROVIDER_PRELIMINARY_ATTRIBUTION",
  "attribution": "REGIONAL_NETWORK_CAPACITY",
  "reason": "Provider reported this broad attribution; independent causation not proven.",
  "source_url": "https://status.cloud.google.com/incidents/utF3FMFdQfwBzJcGG6vf",
  "correlated_signal_groups": [
    "provider_cause",
    "regional_product_impact",
    "residual_impact",
    "shared_recovery"
  ],
  "naive_scope_baseline": "REGIONAL_NETWORK_CAPACITY",
  "no_future_rows": true,
  "independent_causal_validation": false,
  "provider_claim_only": true,
  "visible_count": 7,
  "observation_ids": [
    "a-01",
    "a-02",
    "a-03",
    "a-04",
    "a-05",
    "a-06",
    "a-07"
  ]
}'::jsonb,
'a416e42e4728c1dfd54d1c1a233043a3a963b268746140b051b9b5976b56b63e'
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-07',
'SHARED_CONTROL_PLANE',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-07',
'REGIONAL_NETWORK_CAPACITY',
'PROVIDER_ATTRIBUTED',
'[
  "a-06",
  "a-07"
]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-07',
'INDEPENDENT_PRODUCT',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-07',
'OTHER_UNKNOWN',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.audit_outcomes (tenant_id,incident_id,version,run_id,as_of,engine_version,status,result,result_sha256) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-08',
'2026-08-27T21:45:00Z',
'atlas-v3-local-1',
'PROVIDER_FINAL_ATTRIBUTION',
'{
  "incident": "gcp-2026-08-20",
  "as_of": "2026-08-27T21:45:00Z",
  "status": "PROVIDER_FINAL_ATTRIBUTION",
  "attribution": "REGIONAL_NETWORK_CAPACITY",
  "reason": "Provider reported this broad attribution; independent causation not proven.",
  "source_url": "https://status.cloud.google.com/incidents/utF3FMFdQfwBzJcGG6vf",
  "correlated_signal_groups": [
    "provider_cause",
    "regional_product_impact",
    "residual_impact",
    "shared_recovery"
  ],
  "naive_scope_baseline": "REGIONAL_NETWORK_CAPACITY",
  "no_future_rows": true,
  "independent_causal_validation": false,
  "provider_claim_only": true,
  "visible_count": 8,
  "observation_ids": [
    "a-01",
    "a-02",
    "a-03",
    "a-04",
    "a-05",
    "a-06",
    "a-07",
    "a-08"
  ]
}'::jsonb,
'4537978a9205bd3523133f82fe47c52e27e5047de27597f0b7d49ff2417078ff'
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-08',
'SHARED_CONTROL_PLANE',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-08',
'REGIONAL_NETWORK_CAPACITY',
'PROVIDER_ATTRIBUTED',
'[
  "a-06",
  "a-07",
  "a-08"
]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-08',
'INDEPENDENT_PRODUCT',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'gcp-2026-08-20',
1,
'asof-a-08',
'OTHER_UNKNOWN',
'NOT_ESTABLISHED',
'[]'::jsonb
);
INSERT INTO portfolio_v3_atlas.incidents (tenant_id,incident_id,version,title,source_kind,source_url,manifest_sha256,public_demo) VALUES (
'public-study',
'masked-chain',
1,
'Twenty-service masked-failure replay',
'owned_local_otel_fixture',
NULL,
'709625a1d05fbad19407342fa72aba8f8f09de0d5a3d8b74487759238ec93f45',
true
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'baseline-0bb9bda5ff29ca1e',
'2026-12-30T06:16:16.349844+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "d6cadcadedc714ac50e63379318a7670",
  "span_id": "0bb9bda5ff29ca1e",
  "parent_id": null,
  "service": "s00",
  "operation": "fixture_request",
  "start_ns": 1798611376345630804,
  "end_ns": 1798611376349843464,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "d1e0ae41e36a4489a77b48b834955977",
    "atlas.route": 0,
    "atlas.error_kind": "dependency",
    "http.response.status_code": 503
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'baseline-c7b5b5283d6343f2',
'2026-12-30T06:16:16.349189+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "d6cadcadedc714ac50e63379318a7670",
  "span_id": "c7b5b5283d6343f2",
  "parent_id": "0bb9bda5ff29ca1e",
  "service": "s01",
  "operation": "fixture_request",
  "start_ns": 1798611376347163468,
  "end_ns": 1798611376349189306,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "d1e0ae41e36a4489a77b48b834955977",
    "atlas.route": 0,
    "atlas.error_kind": "dependency",
    "http.response.status_code": 503
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'baseline-56a7ec035deda42f',
'2026-12-30T06:16:16.348486+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "d6cadcadedc714ac50e63379318a7670",
  "span_id": "56a7ec035deda42f",
  "parent_id": "c7b5b5283d6343f2",
  "service": "s02",
  "operation": "fixture_request",
  "start_ns": 1798611376348427427,
  "end_ns": 1798611376348485907,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "d1e0ae41e36a4489a77b48b834955977",
    "atlas.route": 0,
    "atlas.error_kind": "local_validation",
    "http.response.status_code": 500
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'baseline-2c583a4e93eb2477',
'2026-12-30T06:16:16.363332+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "8d47841f9f698d4180b089672c53b41a",
  "span_id": "2c583a4e93eb2477",
  "parent_id": null,
  "service": "s05",
  "operation": "fixture_request",
  "start_ns": 1798611376353797879,
  "end_ns": 1798611376363332298,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "d1e0ae41e36a4489a77b48b834955977",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'baseline-36ff63e0c74691ca',
'2026-12-30T06:16:16.362036+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "8d47841f9f698d4180b089672c53b41a",
  "span_id": "36ff63e0c74691ca",
  "parent_id": "2c583a4e93eb2477",
  "service": "s06",
  "operation": "fixture_request",
  "start_ns": 1798611376355364537,
  "end_ns": 1798611376362035990,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "d1e0ae41e36a4489a77b48b834955977",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'baseline-57c3ab5e9e36229b',
'2026-12-30T06:16:16.361526+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "8d47841f9f698d4180b089672c53b41a",
  "span_id": "57c3ab5e9e36229b",
  "parent_id": "36ff63e0c74691ca",
  "service": "s07",
  "operation": "fixture_request",
  "start_ns": 1798611376356498389,
  "end_ns": 1798611376361526334,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "d1e0ae41e36a4489a77b48b834955977",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'baseline-704184462dac2b46',
'2026-12-30T06:16:16.360530+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "8d47841f9f698d4180b089672c53b41a",
  "span_id": "704184462dac2b46",
  "parent_id": "57c3ab5e9e36229b",
  "service": "s08",
  "operation": "fixture_request",
  "start_ns": 1798611376357668802,
  "end_ns": 1798611376360530435,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "d1e0ae41e36a4489a77b48b834955977",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'baseline-5a569f489f98edae',
'2026-12-30T06:16:16.359108+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "8d47841f9f698d4180b089672c53b41a",
  "span_id": "5a569f489f98edae",
  "parent_id": "704184462dac2b46",
  "service": "s09",
  "operation": "fixture_request",
  "start_ns": 1798611376359056665,
  "end_ns": 1798611376359107951,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "d1e0ae41e36a4489a77b48b834955977",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'baseline-d8bdad59ccda3926',
'2026-12-30T06:16:16.373862+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "1e4ee852054c50cbc2134684b000a15b",
  "span_id": "d8bdad59ccda3926",
  "parent_id": null,
  "service": "s10",
  "operation": "fixture_request",
  "start_ns": 1798611376364972229,
  "end_ns": 1798611376373862153,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "d1e0ae41e36a4489a77b48b834955977",
    "atlas.route": 2,
    "atlas.error_kind": "dependency",
    "http.response.status_code": 503
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'baseline-8b0981dda96d55c8',
'2026-12-30T06:16:16.373217+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "1e4ee852054c50cbc2134684b000a15b",
  "span_id": "8b0981dda96d55c8",
  "parent_id": "d8bdad59ccda3926",
  "service": "s11",
  "operation": "fixture_request",
  "start_ns": 1798611376366167090,
  "end_ns": 1798611376373216627,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "d1e0ae41e36a4489a77b48b834955977",
    "atlas.route": 2,
    "atlas.error_kind": "dependency",
    "http.response.status_code": 503
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'baseline-0429ebdd67f3c63b',
'2026-12-30T06:16:16.372379+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "1e4ee852054c50cbc2134684b000a15b",
  "span_id": "0429ebdd67f3c63b",
  "parent_id": "8b0981dda96d55c8",
  "service": "s12",
  "operation": "fixture_request",
  "start_ns": 1798611376367553088,
  "end_ns": 1798611376372379324,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "d1e0ae41e36a4489a77b48b834955977",
    "atlas.route": 2,
    "atlas.error_kind": "dependency",
    "http.response.status_code": 503
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'baseline-d658ae4bafb133ff',
'2026-12-30T06:16:16.371469+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "1e4ee852054c50cbc2134684b000a15b",
  "span_id": "d658ae4bafb133ff",
  "parent_id": "0429ebdd67f3c63b",
  "service": "s13",
  "operation": "fixture_request",
  "start_ns": 1798611376368956432,
  "end_ns": 1798611376371469589,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "d1e0ae41e36a4489a77b48b834955977",
    "atlas.route": 2,
    "atlas.error_kind": "dependency",
    "http.response.status_code": 503
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'baseline-3808edfc9dd9d6f3',
'2026-12-30T06:16:16.370837+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "1e4ee852054c50cbc2134684b000a15b",
  "span_id": "3808edfc9dd9d6f3",
  "parent_id": "d658ae4bafb133ff",
  "service": "s14",
  "operation": "fixture_request",
  "start_ns": 1798611376370773888,
  "end_ns": 1798611376370836937,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "d1e0ae41e36a4489a77b48b834955977",
    "atlas.route": 2,
    "atlas.error_kind": "local_validation",
    "http.response.status_code": 500
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'baseline-52de921ecd51d21f',
'2026-12-30T06:16:16.384314+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "e85a23132f653c24791a58c5b2bdf35c",
  "span_id": "52de921ecd51d21f",
  "parent_id": null,
  "service": "s15",
  "operation": "fixture_request",
  "start_ns": 1798611376375627018,
  "end_ns": 1798611376384314181,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "d1e0ae41e36a4489a77b48b834955977",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'baseline-9ff29939fee1f93c',
'2026-12-30T06:16:16.383723+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "e85a23132f653c24791a58c5b2bdf35c",
  "span_id": "9ff29939fee1f93c",
  "parent_id": "52de921ecd51d21f",
  "service": "s16",
  "operation": "fixture_request",
  "start_ns": 1798611376377004934,
  "end_ns": 1798611376383722404,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "d1e0ae41e36a4489a77b48b834955977",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'baseline-b81c98a943144f69',
'2026-12-30T06:16:16.383040+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "e85a23132f653c24791a58c5b2bdf35c",
  "span_id": "b81c98a943144f69",
  "parent_id": "9ff29939fee1f93c",
  "service": "s17",
  "operation": "fixture_request",
  "start_ns": 1798611376379190482,
  "end_ns": 1798611376383039987,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "d1e0ae41e36a4489a77b48b834955977",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'baseline-16b0cad25f97560c',
'2026-12-30T06:16:16.382427+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "e85a23132f653c24791a58c5b2bdf35c",
  "span_id": "16b0cad25f97560c",
  "parent_id": "b81c98a943144f69",
  "service": "s18",
  "operation": "fixture_request",
  "start_ns": 1798611376380488984,
  "end_ns": 1798611376382427468,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "d1e0ae41e36a4489a77b48b834955977",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'baseline-c6b00482f361270c',
'2026-12-30T06:16:16.381780+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "e85a23132f653c24791a58c5b2bdf35c",
  "span_id": "c6b00482f361270c",
  "parent_id": "16b0cad25f97560c",
  "service": "s19",
  "operation": "fixture_request",
  "start_ns": 1798611376381728758,
  "end_ns": 1798611376381780275,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "d1e0ae41e36a4489a77b48b834955977",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'verification-c77e8c003f4967e0',
'2026-12-30T06:16:18.585941+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "eb55765e93490d8256d1fcd2e20c8d54",
  "span_id": "c77e8c003f4967e0",
  "parent_id": null,
  "service": "s00",
  "operation": "fixture_request",
  "start_ns": 1798611378574903481,
  "end_ns": 1798611378585941095,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "fe8d37b8d24643d6b810b2d54bfa3679",
    "atlas.route": 0,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'verification-93b673ce486b98d4',
'2026-12-30T06:16:18.585556+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "eb55765e93490d8256d1fcd2e20c8d54",
  "span_id": "93b673ce486b98d4",
  "parent_id": "c77e8c003f4967e0",
  "service": "s01",
  "operation": "fixture_request",
  "start_ns": 1798611378579728934,
  "end_ns": 1798611378585556107,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "fe8d37b8d24643d6b810b2d54bfa3679",
    "atlas.route": 0,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'verification-e2e917bf863fd32c',
'2026-12-30T06:16:18.585066+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "eb55765e93490d8256d1fcd2e20c8d54",
  "span_id": "e2e917bf863fd32c",
  "parent_id": "93b673ce486b98d4",
  "service": "s02",
  "operation": "fixture_request",
  "start_ns": 1798611378580473869,
  "end_ns": 1798611378585065776,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "fe8d37b8d24643d6b810b2d54bfa3679",
    "atlas.route": 0,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'verification-62156eb8c774e2b3',
'2026-12-30T06:16:18.584502+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "eb55765e93490d8256d1fcd2e20c8d54",
  "span_id": "62156eb8c774e2b3",
  "parent_id": "e2e917bf863fd32c",
  "service": "s03",
  "operation": "fixture_request",
  "start_ns": 1798611378583163590,
  "end_ns": 1798611378584502324,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "fe8d37b8d24643d6b810b2d54bfa3679",
    "atlas.route": 0,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'verification-542b1979e593312d',
'2026-12-30T06:16:18.584041+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "eb55765e93490d8256d1fcd2e20c8d54",
  "span_id": "542b1979e593312d",
  "parent_id": "62156eb8c774e2b3",
  "service": "s04",
  "operation": "fixture_request",
  "start_ns": 1798611378584003910,
  "end_ns": 1798611378584041030,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "fe8d37b8d24643d6b810b2d54bfa3679",
    "atlas.route": 0,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'verification-8af630c4bca1f1f2',
'2026-12-30T06:16:18.592786+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "043c4912c69d3d0c63baf1f666d949e2",
  "span_id": "8af630c4bca1f1f2",
  "parent_id": null,
  "service": "s05",
  "operation": "fixture_request",
  "start_ns": 1798611378587283618,
  "end_ns": 1798611378592785950,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "fe8d37b8d24643d6b810b2d54bfa3679",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'verification-3076fd1b20d4c2a5',
'2026-12-30T06:16:18.592289+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "043c4912c69d3d0c63baf1f666d949e2",
  "span_id": "3076fd1b20d4c2a5",
  "parent_id": "8af630c4bca1f1f2",
  "service": "s06",
  "operation": "fixture_request",
  "start_ns": 1798611378587938141,
  "end_ns": 1798611378592288891,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "fe8d37b8d24643d6b810b2d54bfa3679",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'verification-6f6d0fa8a45367ad',
'2026-12-30T06:16:18.591759+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "043c4912c69d3d0c63baf1f666d949e2",
  "span_id": "6f6d0fa8a45367ad",
  "parent_id": "3076fd1b20d4c2a5",
  "service": "s07",
  "operation": "fixture_request",
  "start_ns": 1798611378589047483,
  "end_ns": 1798611378591758893,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "fe8d37b8d24643d6b810b2d54bfa3679",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'verification-2f0e54ab4016ee1d',
'2026-12-30T06:16:18.591326+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "043c4912c69d3d0c63baf1f666d949e2",
  "span_id": "2f0e54ab4016ee1d",
  "parent_id": "6f6d0fa8a45367ad",
  "service": "s08",
  "operation": "fixture_request",
  "start_ns": 1798611378589979769,
  "end_ns": 1798611378591325738,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "fe8d37b8d24643d6b810b2d54bfa3679",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'verification-f9827862fff90588',
'2026-12-30T06:16:18.590865+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "043c4912c69d3d0c63baf1f666d949e2",
  "span_id": "f9827862fff90588",
  "parent_id": "2f0e54ab4016ee1d",
  "service": "s09",
  "operation": "fixture_request",
  "start_ns": 1798611378590832945,
  "end_ns": 1798611378590864614,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "fe8d37b8d24643d6b810b2d54bfa3679",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'verification-b28b8a17b8dba28c',
'2026-12-30T06:16:18.604612+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "7258c01a763b092c82c8913e139d77c3",
  "span_id": "b28b8a17b8dba28c",
  "parent_id": null,
  "service": "s10",
  "operation": "fixture_request",
  "start_ns": 1798611378593909365,
  "end_ns": 1798611378604612130,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "fe8d37b8d24643d6b810b2d54bfa3679",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'verification-1d91256696ecd765',
'2026-12-30T06:16:18.602135+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "7258c01a763b092c82c8913e139d77c3",
  "span_id": "1d91256696ecd765",
  "parent_id": "b28b8a17b8dba28c",
  "service": "s11",
  "operation": "fixture_request",
  "start_ns": 1798611378594699527,
  "end_ns": 1798611378602135299,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "fe8d37b8d24643d6b810b2d54bfa3679",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'verification-0fdb24c777da4984',
'2026-12-30T06:16:18.601703+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "7258c01a763b092c82c8913e139d77c3",
  "span_id": "0fdb24c777da4984",
  "parent_id": "1d91256696ecd765",
  "service": "s12",
  "operation": "fixture_request",
  "start_ns": 1798611378595373474,
  "end_ns": 1798611378601702614,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "fe8d37b8d24643d6b810b2d54bfa3679",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'verification-768c34335db39bb9',
'2026-12-30T06:16:18.599137+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "7258c01a763b092c82c8913e139d77c3",
  "span_id": "768c34335db39bb9",
  "parent_id": "0fdb24c777da4984",
  "service": "s13",
  "operation": "fixture_request",
  "start_ns": 1798611378596069837,
  "end_ns": 1798611378599136591,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "fe8d37b8d24643d6b810b2d54bfa3679",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'verification-03c061c4c72142e1',
'2026-12-30T06:16:18.598714+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "7258c01a763b092c82c8913e139d77c3",
  "span_id": "03c061c4c72142e1",
  "parent_id": "768c34335db39bb9",
  "service": "s14",
  "operation": "fixture_request",
  "start_ns": 1798611378598681066,
  "end_ns": 1798611378598713657,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "fe8d37b8d24643d6b810b2d54bfa3679",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'verification-9790be1143a6bbc6',
'2026-12-30T06:16:18.611678+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "1eeb20e5f766b4c58bf5521f3d650263",
  "span_id": "9790be1143a6bbc6",
  "parent_id": null,
  "service": "s15",
  "operation": "fixture_request",
  "start_ns": 1798611378606069450,
  "end_ns": 1798611378611677941,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "fe8d37b8d24643d6b810b2d54bfa3679",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'verification-f74f26cc930f1824',
'2026-12-30T06:16:18.611297+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "1eeb20e5f766b4c58bf5521f3d650263",
  "span_id": "f74f26cc930f1824",
  "parent_id": "9790be1143a6bbc6",
  "service": "s16",
  "operation": "fixture_request",
  "start_ns": 1798611378607049233,
  "end_ns": 1798611378611296712,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "fe8d37b8d24643d6b810b2d54bfa3679",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'verification-a5702a4b88a45f4b',
'2026-12-30T06:16:18.610850+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "1eeb20e5f766b4c58bf5521f3d650263",
  "span_id": "a5702a4b88a45f4b",
  "parent_id": "f74f26cc930f1824",
  "service": "s17",
  "operation": "fixture_request",
  "start_ns": 1798611378607710373,
  "end_ns": 1798611378610850399,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "fe8d37b8d24643d6b810b2d54bfa3679",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'verification-91acfe4c4d019e75',
'2026-12-30T06:16:18.610496+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "1eeb20e5f766b4c58bf5521f3d650263",
  "span_id": "91acfe4c4d019e75",
  "parent_id": "a5702a4b88a45f4b",
  "service": "s18",
  "operation": "fixture_request",
  "start_ns": 1798611378608413053,
  "end_ns": 1798611378610496311,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "fe8d37b8d24643d6b810b2d54bfa3679",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'masked-chain',
1,
'verification-f9087c1d21d52596',
'2026-12-30T06:16:18.609354+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "1eeb20e5f766b4c58bf5521f3d650263",
  "span_id": "f9087c1d21d52596",
  "parent_id": "91acfe4c4d019e75",
  "service": "s19",
  "operation": "fixture_request",
  "start_ns": 1798611378609319395,
  "end_ns": 1798611378609353750,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "fe8d37b8d24643d6b810b2d54bfa3679",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.audit_outcomes (tenant_id,incident_id,version,run_id,as_of,engine_version,status,result,result_sha256) VALUES (
'public-study',
'masked-chain',
1,
'local-observed',
'2026-12-30T06:16:18.611678+00:00',
'atlas-v3-local-1',
'REPEATED_ONE_MINIMAL_LOCAL_FIXTURE',
'{
  "scope": "Actual isolated local service processes, synthetic injected faults, no external action. One-minimal among available owned substitutes; not causal proof.",
  "repeats": 3,
  "max_executions": 180,
  "baseline": {
    "repairs": [],
    "successes": 0,
    "repeats": 3,
    "success_rate": 0.0,
    "wilson95_descriptive": [
      0,
      0.561497
    ],
    "trials": [
      {
        "complete": true,
        "issues": [],
        "failed_routes": 2,
        "leaf_baseline": [
          "s02",
          "s14"
        ],
        "span_count": 18,
        "elapsed_ms": 43.271,
        "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
        "transition_count": 0,
        "trace_sha256": "08837475ddb87c0f14e8e8fa99d6d41309e2a61858b2f166fd55cacf7fb5b717"
      },
      {
        "complete": true,
        "issues": [],
        "failed_routes": 2,
        "leaf_baseline": [
          "s02",
          "s14"
        ],
        "span_count": 18,
        "elapsed_ms": 28.49,
        "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
        "transition_count": 0,
        "trace_sha256": "51530d4f6d6d87bdd2be7884737ea1711160686715149903b65fe6f607155b7a"
      },
      {
        "complete": true,
        "issues": [],
        "failed_routes": 2,
        "leaf_baseline": [
          "s02",
          "s14"
        ],
        "span_count": 18,
        "elapsed_ms": 49.514,
        "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
        "transition_count": 0,
        "trace_sha256": "5eb3779b73b55a81bde1982e06d8352bd9f32fbf5a4fac99243005d2aba020fd"
      }
    ],
    "state": "FAILURE"
  },
  "one_minimal": [
    "s02",
    "s04",
    "s14"
  ],
  "leaf_substitution_comparison": {
    "substitutions": [
      "s02",
      "s14"
    ],
    "state": "FAILURE",
    "executions": 3,
    "substitution_count": 2,
    "note": "Observed failing leaves substituted once per repeat; count is not a production risk metric."
  },
  "status": "REPEATED_ONE_MINIMAL_LOCAL_FIXTURE",
  "executions": 84,
  "trial_groups": [
    {
      "repairs": [],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 43.271,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "08837475ddb87c0f14e8e8fa99d6d41309e2a61858b2f166fd55cacf7fb5b717"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 28.49,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "51530d4f6d6d87bdd2be7884737ea1711160686715149903b65fe6f607155b7a"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 49.514,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "5eb3779b73b55a81bde1982e06d8352bd9f32fbf5a4fac99243005d2aba020fd"
        }
      ],
      "state": "FAILURE"
    },
    {
      "repairs": [
        "s02",
        "s14"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s04"
          ],
          "span_count": 20,
          "elapsed_ms": 28.186,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "41206cd72fdd94add4c6c6a6d923f1cb49ce41202bc38981d0725d2976beeb25"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s04"
          ],
          "span_count": 20,
          "elapsed_ms": 32.268,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "811eb9e9d290613d9196942cc516226d222e716d2dcedbc84ca1db3b3d1a4cf1"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s04"
          ],
          "span_count": 20,
          "elapsed_ms": 27.763,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "2d4860cae884f2e08a893f55bdd57b8eea1cf0be086d615068e6a62eb5c4cdb2"
        }
      ],
      "state": "FAILURE"
    },
    {
      "repairs": [
        "s00",
        "s01",
        "s02",
        "s03",
        "s04",
        "s05",
        "s06",
        "s07",
        "s08",
        "s09",
        "s10",
        "s11",
        "s12",
        "s13",
        "s14",
        "s15",
        "s16",
        "s17",
        "s18",
        "s19"
      ],
      "successes": 3,
      "repeats": 3,
      "success_rate": 1.0,
      "wilson95_descriptive": [
        0.438503,
        1
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 29.412,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "2f5ee41d7197f1d269a812754229d61c4510c52712ed6465826871cabaff3cb4"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 50.292,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "a32a5cae185b00d0be3b9bab980cb46f3c82276e7976369353245c74bd7d1f4d"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 54.274,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "edc9ab1ecdbe81fc1b2d96b2a18e4cd54076f0672ee22cd5c305b91b24a3183c"
        }
      ],
      "state": "SUCCESS"
    },
    {
      "repairs": [
        "s10",
        "s11",
        "s12",
        "s13",
        "s14",
        "s15",
        "s16",
        "s17",
        "s18",
        "s19"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s02"
          ],
          "span_count": 18,
          "elapsed_ms": 22.328,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "c8823294599f251e06e6a998164bb29c2e94083d3ed8fc06f021ba41aee4b81d"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s02"
          ],
          "span_count": 18,
          "elapsed_ms": 47.637,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "09942aeceb0b1eadb13b66da8b7861dde44b999a48b5e4f8371a5d3f19345730"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s02"
          ],
          "span_count": 18,
          "elapsed_ms": 22.554,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "8dd978cd9439157049eac426160fbb7445ab10fb803ed8acb0446e63f264aa6c"
        }
      ],
      "state": "FAILURE"
    },
    {
      "repairs": [
        "s00",
        "s01",
        "s02",
        "s03",
        "s04",
        "s05",
        "s06",
        "s07",
        "s08",
        "s09"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 27.807,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "3d708d211c249d4a735f6638f05882e0ad2b4bec8a5d0e15c775e466f0be1f39"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 29.027,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "9a9d562dbcdd6070418c211cafdb6a33d55b59946960a6f9d9506f7ae6e9c305"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 29.19,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "91ceb22ebea2ed62f6257f8a797c0f3e0a58799ad4e09d12656d7df0a93d88b4"
        }
      ],
      "state": "FAILURE"
    },
    {
      "repairs": [
        "s05",
        "s06",
        "s07",
        "s08",
        "s09",
        "s10",
        "s11",
        "s12",
        "s13",
        "s14",
        "s15",
        "s16",
        "s17",
        "s18",
        "s19"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s02"
          ],
          "span_count": 18,
          "elapsed_ms": 21.52,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "8fd5194bad5da2bfd9b48ea3f2419d596ca01f5f3a39bb70d68df1441645dbb7"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s02"
          ],
          "span_count": 18,
          "elapsed_ms": 23.46,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "86326778d07e974d6cd590eb2bf2b1297ef38a595a21702a6197d1a2552a35c6"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s02"
          ],
          "span_count": 18,
          "elapsed_ms": 23.715,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "3a2c46844525f05b3401feaa2fafe449ebbea03bdb71509a32212dcd3be1d00f"
        }
      ],
      "state": "FAILURE"
    },
    {
      "repairs": [
        "s00",
        "s01",
        "s02",
        "s03",
        "s04",
        "s10",
        "s11",
        "s12",
        "s13",
        "s14",
        "s15",
        "s16",
        "s17",
        "s18",
        "s19"
      ],
      "successes": 3,
      "repeats": 3,
      "success_rate": 1.0,
      "wilson95_descriptive": [
        0.438503,
        1
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 26.221,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "37a159788f20b2c960406d6f19e5945e66ee224ce19b0339bfff0925ebb65eb4"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 23.766,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "2900fe7f01aae9511d37c47e5be2f9172a2be104d3a750a4ac3abb0300b5511f"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 34.406,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "4a152752541a4a78825336adfb86aef8e5da33d8e38dc31cdcec641f58b8e11a"
        }
      ],
      "state": "SUCCESS"
    },
    {
      "repairs": [
        "s00",
        "s01",
        "s02",
        "s03",
        "s04",
        "s15",
        "s16",
        "s17",
        "s18",
        "s19"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 23.823,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "9d3ebbeb7b6367e3a78503518616964afeaf85b4baf1f4d2fdc2c24f5641bff2"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 25.407,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "2e6ef0ed3c96ef5bdd48235a19628b7a5b76ae789c46e887a25f0d24ec3be7ab"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 23.771,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "e294832b851784ffade40c2512c069d2f2021a0c95ad48e2fa4fc7d197aea73b"
        }
      ],
      "state": "FAILURE"
    },
    {
      "repairs": [
        "s00",
        "s01",
        "s02",
        "s03",
        "s04",
        "s10",
        "s11",
        "s12",
        "s13",
        "s14"
      ],
      "successes": 3,
      "repeats": 3,
      "success_rate": 1.0,
      "wilson95_descriptive": [
        0.438503,
        1
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 26.519,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "9cb0c983db79a9782b9081610ced087fd5cf8f737acbd3d7d7728caf4decf902"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 27.435,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "72bc5d8376959620a18d7aab2c6c3b510f2cc9a164e384e7e7d906bf2c59fcb1"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 32.518,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "0783cde395fed89da85d971d1b457e9c853da46518d86b7da56f4e6d3f8b6e85"
        }
      ],
      "state": "SUCCESS"
    },
    {
      "repairs": [
        "s10",
        "s11",
        "s12",
        "s13",
        "s14"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s02"
          ],
          "span_count": 18,
          "elapsed_ms": 22.527,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "84346a584050250a025191843ddeea5eff56e1d107672a4a991e5caac4a3bb75"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s02"
          ],
          "span_count": 18,
          "elapsed_ms": 31.795,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "ff1bd4394afc9c458e2863e5b17e7bd36ba3c60ce28a6678c384fdddf337111c"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s02"
          ],
          "span_count": 18,
          "elapsed_ms": 24.128,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "ca19005a810504198500f91292ccdbc34b09877323ccb0921be1f03f604f67c0"
        }
      ],
      "state": "FAILURE"
    },
    {
      "repairs": [
        "s00",
        "s01",
        "s02",
        "s03",
        "s04"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 30.083,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "8eacf5cd87f7dea6b7703ccb0577c5d97cfda024bfd2b195d6a8b288da3bf257"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 35.372,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "979397bcc022e667bc09569ffd799fc3f248b54c1ef90735b7d43db02b5c98c5"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 30.724,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "a7d467aab6e12bb4ebba4baa8c032b409570c41539ae96b84fb854bf9cd4ad9b"
        }
      ],
      "state": "FAILURE"
    },
    {
      "repairs": [
        "s03",
        "s04",
        "s10",
        "s11",
        "s12",
        "s13",
        "s14"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s02"
          ],
          "span_count": 18,
          "elapsed_ms": 22.502,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "89110e2a92f22330f24260f4f4868e192232db48b834dcd4e228fa095e094d5d"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s02"
          ],
          "span_count": 18,
          "elapsed_ms": 23.599,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "f282e4e75467acedc94329731faee06c17c01aacb79fd0cf7885377f95b52c19"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s02"
          ],
          "span_count": 18,
          "elapsed_ms": 31.457,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "ebae2502a74aef4680721aa4ac68d431673048ae211ac77bf5e4774c03c9c151"
        }
      ],
      "state": "FAILURE"
    },
    {
      "repairs": [
        "s00",
        "s01",
        "s02",
        "s11",
        "s12",
        "s13",
        "s14"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s04"
          ],
          "span_count": 20,
          "elapsed_ms": 30.827,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "2f86a2ad975d9ef11ca16f932a15dd02a955342101f6d01344ec467bb6bf29f9"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s04"
          ],
          "span_count": 20,
          "elapsed_ms": 27.682,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "db7f5cd3530a9449eb3cc8be4b189d2f0fb79683af9a45ab8629d63b4a0dac3f"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s04"
          ],
          "span_count": 20,
          "elapsed_ms": 35.423,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "b997f969cc7fce955bc4e2008d648b7963ac0f38a0f9288feb868f1ee5191b09"
        }
      ],
      "state": "FAILURE"
    },
    {
      "repairs": [
        "s00",
        "s01",
        "s02",
        "s03",
        "s04",
        "s10",
        "s14"
      ],
      "successes": 3,
      "repeats": 3,
      "success_rate": 1.0,
      "wilson95_descriptive": [
        0.438503,
        1
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 40.156,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "9ce09f8dea8483efe45571cbb2ab84376dd92bd463647ed58eb6d83140cdcafc"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 30.693,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "30aef29b82deab4180074464f6ea43e491f2f789511c9569c38bd26efcece539"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 38.715,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "69402f81ee58f16cba92bd78a378084dc342b7b74045314feffe82a2e69bf994"
        }
      ],
      "state": "SUCCESS"
    },
    {
      "repairs": [
        "s03",
        "s04",
        "s10",
        "s14"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s02"
          ],
          "span_count": 18,
          "elapsed_ms": 22.513,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "6ed0142dbeb4fdedecd32b7bcbd7f65c294ed6cbee6556800315b28273ce0722"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s02"
          ],
          "span_count": 18,
          "elapsed_ms": 21.727,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "57ddaa82c61004d57706db19e4c7a8d3afb5427223ad77b9eed29d8eceb5bc48"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s02"
          ],
          "span_count": 18,
          "elapsed_ms": 28.961,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "dddd3c8acaacdc48f8be6d63e4f461db5bcbcbe6a9102e48f2a06fc19363d48a"
        }
      ],
      "state": "FAILURE"
    },
    {
      "repairs": [
        "s00",
        "s01",
        "s02",
        "s14"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s04"
          ],
          "span_count": 20,
          "elapsed_ms": 26.584,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "7ee22b426c1fb2da1471b32092f4447ff471772900106878f09193a4644a9e6b"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s04"
          ],
          "span_count": 20,
          "elapsed_ms": 33.839,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "0f0903ac6e784d87e37deb41956ccc05aba216f36d9d002b2dbfb39c64acb5c9"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s04"
          ],
          "span_count": 20,
          "elapsed_ms": 23.842,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "0b1a9df732063eca442fb66d614f7cab6c84c1c0bedf978b0a5ce4e96fd28c14"
        }
      ],
      "state": "FAILURE"
    },
    {
      "repairs": [
        "s00",
        "s01",
        "s02",
        "s03",
        "s04",
        "s10"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 22.455,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "87953b95b1f9458f0b1ac296752315f4e41bdf594ba8a344ff075826787ba487"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 37.014,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "069601cdea9382bdb9b15a557d8af98f887d8bb9718f8d24d3a07cfb523e2ba2"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 31.152,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "c1947ad9cb0aa1988b96ca2f02c983b7a30a2a71eae71827d40f606ab8de41d9"
        }
      ],
      "state": "FAILURE"
    },
    {
      "repairs": [
        "s02",
        "s03",
        "s04",
        "s10",
        "s14"
      ],
      "successes": 3,
      "repeats": 3,
      "success_rate": 1.0,
      "wilson95_descriptive": [
        0.438503,
        1
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 27.195,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "2144346a48e80a9d1eb3e329f8a2e0f49bda256c02d222ba36107f044977f8c1"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 37.587,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "3a1737e1525ea1382fa82151c92f698548c74a1072718dd695de0dd250160a7a"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 26.781,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "0dd22bf32811fa72ebbc9cc34b72ea5e1fdcbed254391d9114ac94b2c7cf2510"
        }
      ],
      "state": "SUCCESS"
    },
    {
      "repairs": [
        "s02",
        "s04",
        "s10",
        "s14"
      ],
      "successes": 3,
      "repeats": 3,
      "success_rate": 1.0,
      "wilson95_descriptive": [
        0.438503,
        1
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 26.061,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "35ca0391f8479217585127da45e890c93d605e7824c740df99b325423224f009"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 58.333,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "1642bd1b087a1df68629bdf1ad40047af04233bbb9a01ae8a458d49796ce344a"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 24.996,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "05462cb6945839f792905cb4c116ddf7e7ad3bab8adfabd818109aefbc428b3b"
        }
      ],
      "state": "SUCCESS"
    },
    {
      "repairs": [
        "s04",
        "s10",
        "s14"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s02"
          ],
          "span_count": 18,
          "elapsed_ms": 24.042,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "4cb8f9c2f18c30f632a52d4f372a687bd07f4abafb525797b25c478fa6bbb50b"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s02"
          ],
          "span_count": 18,
          "elapsed_ms": 22.753,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "44f9e79b4f270af88b666edf52ee221772fc814ba938906062c3df8310b814ef"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s02"
          ],
          "span_count": 18,
          "elapsed_ms": 21.157,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "9284573fde20c2339198abb5ab67560aee9df760bb496a1c7e16995ef60ce379"
        }
      ],
      "state": "FAILURE"
    },
    {
      "repairs": [
        "s02",
        "s10",
        "s14"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s04"
          ],
          "span_count": 20,
          "elapsed_ms": 33.491,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "02642803d0f3abb01f5eb662000cec2735bfe2fa4635e111f4510f262cb5b6cb"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s04"
          ],
          "span_count": 20,
          "elapsed_ms": 25.404,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "7ce5aa12bb32af80221df34c7cb4dc8c20dd10e8330a25b09233d08ebc346a4f"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s04"
          ],
          "span_count": 20,
          "elapsed_ms": 23.417,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "e87942560a4c0a8e60877bf06d30ac320127b087a9a68053f7305cd00ca50e5a"
        }
      ],
      "state": "FAILURE"
    },
    {
      "repairs": [
        "s02",
        "s04",
        "s14"
      ],
      "successes": 3,
      "repeats": 3,
      "success_rate": 1.0,
      "wilson95_descriptive": [
        0.438503,
        1
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 20.861,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "05c8770b43cfe55e5c408b855093f06ac6578d83cb51a702ab9da8f4499ca4dd"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 22.804,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "37a35a55ec89a32a0353ea4757047508de142b7b22edfe672d7d0e09568db387"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 23.723,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "3c30d1f74401dd2647fd0cebb66602fc3271629acbc64c682d8a92853dc7ead0"
        }
      ],
      "state": "SUCCESS"
    },
    {
      "repairs": [
        "s04",
        "s14"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s02"
          ],
          "span_count": 18,
          "elapsed_ms": 32.632,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "7a33ff2bf96f895591d9256ec534b2bba14e2973bd213dd4b9a952483d9010cc"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s02"
          ],
          "span_count": 18,
          "elapsed_ms": 43.864,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "2226a1cff8a79cdcf8d3f0ab1677cb654b248ed8399396a92a3c8b5a30566760"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s02"
          ],
          "span_count": 18,
          "elapsed_ms": 23.457,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "519ee8e9e7e89ab1274f3a4aeb0027270ce449db1d78ce6794c414e0adfa17ec"
        }
      ],
      "state": "FAILURE"
    },
    {
      "repairs": [
        "s02",
        "s04"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 25.005,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "ec7fae81cb4af8d6d42bb66f922e6503f90295ad9603756fe21670d81a7f0583"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 43.069,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "8d37d2ad4fbca4d5c052959e7996d4a206357d491aaeb27ba5a9412a9798b32e"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 26.822,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "ab94117e186a566621cb8dcd8719c861ed830fa80c910fd3423cd970781043cc"
        }
      ],
      "state": "FAILURE"
    },
    {
      "repairs": [
        "s02",
        "s04",
        "s14"
      ],
      "successes": 3,
      "repeats": 3,
      "success_rate": 1.0,
      "wilson95_descriptive": [
        0.438503,
        1
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 38.709,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "b04ba8ea7990636bd3a1b4fa98649c527b0e1b767d343a32e2790dcb9302cae0"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 30.186,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "373243c0574695ac8ae0184b2e7e03aba2fdd3f5d70604d468a27cd55e7039a1"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 25.673,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "d547547e14cd233a58f4e1f32346f4be470d00abe33d5f1e6a8c10d67e8f22e6"
        }
      ],
      "state": "SUCCESS"
    },
    {
      "repairs": [
        "s04",
        "s14"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s02"
          ],
          "span_count": 18,
          "elapsed_ms": 21.694,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "59c3b16a73173bfff9c8021bb4dba45879160f1a3202ad5bc783258a4f80d86a"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s02"
          ],
          "span_count": 18,
          "elapsed_ms": 19.886,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "e91a3e4d12a81325092adc699da57ec0dcfacf3dc6e6412310dc0d8e08381585"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s02"
          ],
          "span_count": 18,
          "elapsed_ms": 21.803,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "716fbfc1b680a8d694e624db91681ca0d127691baf7870eaabf112b7f08304c3"
        }
      ],
      "state": "FAILURE"
    },
    {
      "repairs": [
        "s02",
        "s14"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s04"
          ],
          "span_count": 20,
          "elapsed_ms": 31.699,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "24af839a8578795b6dbaa9a235c69a91adaea6b72fe363a0f62f4b530077c8a6"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s04"
          ],
          "span_count": 20,
          "elapsed_ms": 37.203,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "94351fd56457c26d33f9c3096f4178b911205f28455f0d594f772266177bd9cd"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s04"
          ],
          "span_count": 20,
          "elapsed_ms": 25.163,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "5417075fc84930036ebdf500bbf1f8164bc470a0dac97f62ffa1fc2c876abdca"
        }
      ],
      "state": "FAILURE"
    },
    {
      "repairs": [
        "s02",
        "s04"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 23.031,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "ea5ead51f2a79ad63d98ab49fcfa0747396a9318ea79d88014a73b316772a546"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 29.508,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "6de17795045d84487cb7260fa8e9b5efdef0807f71808f876ccad90e82d4bc33"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 30.531,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "0236829a163d94c333432faffcd094baa5c8c1ac6a8208e34c352d9501fa8e22"
        }
      ],
      "state": "FAILURE"
    }
  ],
  "representative_packet_manifest": {
    "baseline": {
      "emitted_count": 18,
      "visible_count": 18,
      "outcomes": [
        {
          "route": "s00",
          "status": 503,
          "visited": [
            "s00",
            "s01",
            "s02"
          ]
        },
        {
          "route": "s05",
          "status": 200,
          "visited": [
            "s05",
            "s06",
            "s07",
            "s08",
            "s09"
          ]
        },
        {
          "route": "s10",
          "status": 503,
          "visited": [
            "s10",
            "s11",
            "s12",
            "s13",
            "s14"
          ]
        },
        {
          "route": "s15",
          "status": 200,
          "visited": [
            "s15",
            "s16",
            "s17",
            "s18",
            "s19"
          ]
        }
      ],
      "trial": "d1e0ae41e36a4489a77b48b834955977",
      "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
      "final_state_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
      "transitions": []
    },
    "verification": {
      "emitted_count": 20,
      "visible_count": 20,
      "outcomes": [
        {
          "route": "s00",
          "status": 200,
          "visited": [
            "s00",
            "s01",
            "s02",
            "s03",
            "s04"
          ]
        },
        {
          "route": "s05",
          "status": 200,
          "visited": [
            "s05",
            "s06",
            "s07",
            "s08",
            "s09"
          ]
        },
        {
          "route": "s10",
          "status": 200,
          "visited": [
            "s10",
            "s11",
            "s12",
            "s13",
            "s14"
          ]
        },
        {
          "route": "s15",
          "status": 200,
          "visited": [
            "s15",
            "s16",
            "s17",
            "s18",
            "s19"
          ]
        }
      ],
      "trial": "fe8d37b8d24643d6b810b2d54bfa3679",
      "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
      "final_state_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
      "transitions": []
    }
  }
}'::jsonb,
'95e5c4ed58ea711c341eb805e15c4c2fb5d74533a1fd39ec01c6eca866c5629b'
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'masked-chain',
1,
'local-observed',
's02',
'OBSERVED_LEAF',
'[
  "baseline repeated traces"
]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'masked-chain',
1,
'local-observed',
's14',
'OBSERVED_LEAF',
'[
  "baseline repeated traces"
]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'masked-chain',
1,
'local-observed',
's02',
'REPEATED_INTERVENTION_MEMBER',
'[
  "fresh full replay and each member removal"
]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'masked-chain',
1,
'local-observed',
's04',
'REPEATED_INTERVENTION_MEMBER',
'[
  "fresh full replay and each member removal"
]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'masked-chain',
1,
'local-observed',
's14',
'REPEATED_INTERVENTION_MEMBER',
'[
  "fresh full replay and each member removal"
]'::jsonb
);
INSERT INTO portfolio_v3_atlas.incidents (tenant_id,incident_id,version,title,source_kind,source_url,manifest_sha256,public_demo) VALUES (
'public-study',
'missing-span',
1,
'Missing exported span — fail closed',
'owned_local_otel_fixture',
NULL,
'01902c7091ad4877e143a84453b99a66f992e4d6e9414dba97d166cc2240b62c',
true
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'missing-span',
1,
'baseline-33c655c75aedfa04',
'2026-12-30T06:16:18.928330+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "630a745903101bfee5126bc68fd6a0f8",
  "span_id": "33c655c75aedfa04",
  "parent_id": null,
  "service": "s00",
  "operation": "fixture_request",
  "start_ns": 1798611378922499020,
  "end_ns": 1798611378928330014,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "0e009c89d7ad4d9fb27f71542666c1a2",
    "atlas.route": 0,
    "atlas.error_kind": "dependency",
    "http.response.status_code": 503
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'missing-span',
1,
'baseline-93a76beda72e3122',
'2026-12-30T06:16:18.927608+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "630a745903101bfee5126bc68fd6a0f8",
  "span_id": "93a76beda72e3122",
  "parent_id": "33c655c75aedfa04",
  "service": "s01",
  "operation": "fixture_request",
  "start_ns": 1798611378923358609,
  "end_ns": 1798611378927607608,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "0e009c89d7ad4d9fb27f71542666c1a2",
    "atlas.route": 0,
    "atlas.error_kind": "dependency",
    "http.response.status_code": 503
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'missing-span',
1,
'baseline-ca3c1952790930a5',
'2026-12-30T06:16:18.926933+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "630a745903101bfee5126bc68fd6a0f8",
  "span_id": "ca3c1952790930a5",
  "parent_id": "93a76beda72e3122",
  "service": "s02",
  "operation": "fixture_request",
  "start_ns": 1798611378924079751,
  "end_ns": 1798611378926933135,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "0e009c89d7ad4d9fb27f71542666c1a2",
    "atlas.route": 0,
    "atlas.error_kind": "dependency",
    "http.response.status_code": 503
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'missing-span',
1,
'baseline-9b7bc27d62b1b86d',
'2026-12-30T06:16:18.926517+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "630a745903101bfee5126bc68fd6a0f8",
  "span_id": "9b7bc27d62b1b86d",
  "parent_id": "ca3c1952790930a5",
  "service": "s03",
  "operation": "fixture_request",
  "start_ns": 1798611378925072252,
  "end_ns": 1798611378926517449,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "0e009c89d7ad4d9fb27f71542666c1a2",
    "atlas.route": 0,
    "atlas.error_kind": "dependency",
    "http.response.status_code": 503
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'missing-span',
1,
'baseline-a5308595188b4214',
'2026-12-30T06:16:18.926068+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "630a745903101bfee5126bc68fd6a0f8",
  "span_id": "a5308595188b4214",
  "parent_id": "9b7bc27d62b1b86d",
  "service": "s04",
  "operation": "fixture_request",
  "start_ns": 1798611378926021075,
  "end_ns": 1798611378926068203,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "0e009c89d7ad4d9fb27f71542666c1a2",
    "atlas.route": 0,
    "atlas.error_kind": "local_validation",
    "http.response.status_code": 500
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'missing-span',
1,
'baseline-c23acb18a22573cb',
'2026-12-30T06:16:18.935811+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "00b5a34c706785453fbb998d58d3e816",
  "span_id": "c23acb18a22573cb",
  "parent_id": null,
  "service": "s05",
  "operation": "fixture_request",
  "start_ns": 1798611378929612875,
  "end_ns": 1798611378935811419,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "0e009c89d7ad4d9fb27f71542666c1a2",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'missing-span',
1,
'baseline-b42c7655c37f1f73',
'2026-12-30T06:16:18.934843+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "00b5a34c706785453fbb998d58d3e816",
  "span_id": "b42c7655c37f1f73",
  "parent_id": "6ceeec437c4b9f8d",
  "service": "s07",
  "operation": "fixture_request",
  "start_ns": 1798611378931689960,
  "end_ns": 1798611378934842577,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "0e009c89d7ad4d9fb27f71542666c1a2",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'missing-span',
1,
'baseline-1db4fa6f0f6c9985',
'2026-12-30T06:16:18.934362+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "00b5a34c706785453fbb998d58d3e816",
  "span_id": "1db4fa6f0f6c9985",
  "parent_id": "b42c7655c37f1f73",
  "service": "s08",
  "operation": "fixture_request",
  "start_ns": 1798611378932930946,
  "end_ns": 1798611378934361769,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "0e009c89d7ad4d9fb27f71542666c1a2",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'missing-span',
1,
'baseline-4d7a2ce7462cf28b',
'2026-12-30T06:16:18.933904+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "00b5a34c706785453fbb998d58d3e816",
  "span_id": "4d7a2ce7462cf28b",
  "parent_id": "1db4fa6f0f6c9985",
  "service": "s09",
  "operation": "fixture_request",
  "start_ns": 1798611378933869161,
  "end_ns": 1798611378933904257,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "0e009c89d7ad4d9fb27f71542666c1a2",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'missing-span',
1,
'baseline-c1a498f8ff27937b',
'2026-12-30T06:16:18.942000+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "09d856baa2391403209803f7e550faef",
  "span_id": "c1a498f8ff27937b",
  "parent_id": null,
  "service": "s10",
  "operation": "fixture_request",
  "start_ns": 1798611378937326150,
  "end_ns": 1798611378942000478,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "0e009c89d7ad4d9fb27f71542666c1a2",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'missing-span',
1,
'baseline-23f8813bb4f5837b',
'2026-12-30T06:16:18.941638+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "09d856baa2391403209803f7e550faef",
  "span_id": "23f8813bb4f5837b",
  "parent_id": "c1a498f8ff27937b",
  "service": "s11",
  "operation": "fixture_request",
  "start_ns": 1798611378937980457,
  "end_ns": 1798611378941637572,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "0e009c89d7ad4d9fb27f71542666c1a2",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'missing-span',
1,
'baseline-01d987abb72d7c0f',
'2026-12-30T06:16:18.941093+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "09d856baa2391403209803f7e550faef",
  "span_id": "01d987abb72d7c0f",
  "parent_id": "23f8813bb4f5837b",
  "service": "s12",
  "operation": "fixture_request",
  "start_ns": 1798611378938820295,
  "end_ns": 1798611378941092797,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "0e009c89d7ad4d9fb27f71542666c1a2",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'missing-span',
1,
'baseline-2cd9813d31ee9b05',
'2026-12-30T06:16:18.940742+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "09d856baa2391403209803f7e550faef",
  "span_id": "2cd9813d31ee9b05",
  "parent_id": "01d987abb72d7c0f",
  "service": "s13",
  "operation": "fixture_request",
  "start_ns": 1798611378939590590,
  "end_ns": 1798611378940742435,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "0e009c89d7ad4d9fb27f71542666c1a2",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'missing-span',
1,
'baseline-52019bb305380c7f',
'2026-12-30T06:16:18.940351+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "09d856baa2391403209803f7e550faef",
  "span_id": "52019bb305380c7f",
  "parent_id": "2cd9813d31ee9b05",
  "service": "s14",
  "operation": "fixture_request",
  "start_ns": 1798611378940314149,
  "end_ns": 1798611378940350868,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "0e009c89d7ad4d9fb27f71542666c1a2",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'missing-span',
1,
'baseline-a2d13a14225f2c32',
'2026-12-30T06:16:18.948165+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "25ecf6d21a25c7d0b9bb00f24442f51a",
  "span_id": "a2d13a14225f2c32",
  "parent_id": null,
  "service": "s15",
  "operation": "fixture_request",
  "start_ns": 1798611378942978111,
  "end_ns": 1798611378948165063,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "0e009c89d7ad4d9fb27f71542666c1a2",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'missing-span',
1,
'baseline-0b13e549b5327938',
'2026-12-30T06:16:18.947608+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "25ecf6d21a25c7d0b9bb00f24442f51a",
  "span_id": "0b13e549b5327938",
  "parent_id": "a2d13a14225f2c32",
  "service": "s16",
  "operation": "fixture_request",
  "start_ns": 1798611378943854601,
  "end_ns": 1798611378947608387,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "0e009c89d7ad4d9fb27f71542666c1a2",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'missing-span',
1,
'baseline-0b9991d267d27010',
'2026-12-30T06:16:18.947064+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "25ecf6d21a25c7d0b9bb00f24442f51a",
  "span_id": "0b9991d267d27010",
  "parent_id": "0b13e549b5327938",
  "service": "s17",
  "operation": "fixture_request",
  "start_ns": 1798611378944517112,
  "end_ns": 1798611378947064288,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "0e009c89d7ad4d9fb27f71542666c1a2",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'missing-span',
1,
'baseline-0ea946e55f17e4d7',
'2026-12-30T06:16:18.946539+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "25ecf6d21a25c7d0b9bb00f24442f51a",
  "span_id": "0ea946e55f17e4d7",
  "parent_id": "0b9991d267d27010",
  "service": "s18",
  "operation": "fixture_request",
  "start_ns": 1798611378945227633,
  "end_ns": 1798611378946539237,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "0e009c89d7ad4d9fb27f71542666c1a2",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'missing-span',
1,
'baseline-93a0d422a12633ac',
'2026-12-30T06:16:18.946068+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "25ecf6d21a25c7d0b9bb00f24442f51a",
  "span_id": "93a0d422a12633ac",
  "parent_id": "0ea946e55f17e4d7",
  "service": "s19",
  "operation": "fixture_request",
  "start_ns": 1798611378946036531,
  "end_ns": 1798611378946068010,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "0e009c89d7ad4d9fb27f71542666c1a2",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.audit_outcomes (tenant_id,incident_id,version,run_id,as_of,engine_version,status,result,result_sha256) VALUES (
'public-study',
'missing-span',
1,
'local-observed',
'2026-12-30T06:16:18.948165+00:00',
'atlas-v3-local-1',
'REVIEW',
'{
  "scope": "Actual isolated local service processes, synthetic injected faults, no external action. One-minimal among available owned substitutes; not causal proof.",
  "repeats": 3,
  "max_executions": 180,
  "baseline": {
    "repairs": [],
    "successes": 0,
    "repeats": 3,
    "success_rate": 0.0,
    "wilson95_descriptive": [
      0,
      0.561497
    ],
    "trials": [
      {
        "complete": false,
        "issues": [
          "coverage_manifest_mismatch",
          "trace_route_mismatch",
          "unexpected_spans"
        ],
        "failed_routes": 1,
        "leaf_baseline": [
          "s04"
        ],
        "span_count": 19,
        "elapsed_ms": 28.34,
        "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
        "transition_count": 0,
        "trace_sha256": "4c18d6ecffac4b037789858e32e3e6b1385796904266ebc0a369ae48ca30356b"
      },
      {
        "complete": false,
        "issues": [
          "coverage_manifest_mismatch",
          "trace_route_mismatch",
          "unexpected_spans"
        ],
        "failed_routes": 1,
        "leaf_baseline": [
          "s04"
        ],
        "span_count": 19,
        "elapsed_ms": 29.888,
        "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
        "transition_count": 0,
        "trace_sha256": "f25560e67508c3b5ed77eda09702be7cce66d726f8ecf47e6e0818664adc995f"
      },
      {
        "complete": false,
        "issues": [
          "coverage_manifest_mismatch",
          "trace_route_mismatch",
          "unexpected_spans"
        ],
        "failed_routes": 1,
        "leaf_baseline": [
          "s04"
        ],
        "span_count": 19,
        "elapsed_ms": 29.41,
        "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
        "transition_count": 0,
        "trace_sha256": "ba9b9a4d70e8d39a11dbdc230c684e2397bc267681a639fbd6bf1a86e978c16c"
      }
    ],
    "state": "FAILURE"
  },
  "one_minimal": [],
  "status": "REVIEW",
  "reason": "collector visibility failure",
  "executions": 3,
  "trial_groups": [
    {
      "repairs": [],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "trials": [
        {
          "complete": false,
          "issues": [
            "coverage_manifest_mismatch",
            "trace_route_mismatch",
            "unexpected_spans"
          ],
          "failed_routes": 1,
          "leaf_baseline": [
            "s04"
          ],
          "span_count": 19,
          "elapsed_ms": 28.34,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "4c18d6ecffac4b037789858e32e3e6b1385796904266ebc0a369ae48ca30356b"
        },
        {
          "complete": false,
          "issues": [
            "coverage_manifest_mismatch",
            "trace_route_mismatch",
            "unexpected_spans"
          ],
          "failed_routes": 1,
          "leaf_baseline": [
            "s04"
          ],
          "span_count": 19,
          "elapsed_ms": 29.888,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "f25560e67508c3b5ed77eda09702be7cce66d726f8ecf47e6e0818664adc995f"
        },
        {
          "complete": false,
          "issues": [
            "coverage_manifest_mismatch",
            "trace_route_mismatch",
            "unexpected_spans"
          ],
          "failed_routes": 1,
          "leaf_baseline": [
            "s04"
          ],
          "span_count": 19,
          "elapsed_ms": 29.41,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "ba9b9a4d70e8d39a11dbdc230c684e2397bc267681a639fbd6bf1a86e978c16c"
        }
      ],
      "state": "FAILURE"
    }
  ],
  "representative_packet_manifest": {
    "baseline": {
      "emitted_count": 20,
      "visible_count": 19,
      "outcomes": [
        {
          "route": "s00",
          "status": 503,
          "visited": [
            "s00",
            "s01",
            "s02",
            "s03",
            "s04"
          ]
        },
        {
          "route": "s05",
          "status": 200,
          "visited": [
            "s05",
            "s06",
            "s07",
            "s08",
            "s09"
          ]
        },
        {
          "route": "s10",
          "status": 200,
          "visited": [
            "s10",
            "s11",
            "s12",
            "s13",
            "s14"
          ]
        },
        {
          "route": "s15",
          "status": 200,
          "visited": [
            "s15",
            "s16",
            "s17",
            "s18",
            "s19"
          ]
        }
      ],
      "trial": "0e009c89d7ad4d9fb27f71542666c1a2",
      "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
      "final_state_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
      "transitions": []
    }
  }
}'::jsonb,
'2286bfa73aee852706b1a5ad2c5d8c979381df726b48844609b9cd3b9ccdffb0'
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'missing-span',
1,
'local-observed',
's04',
'OBSERVED_LEAF',
'[
  "baseline repeated traces"
]'::jsonb
);
INSERT INTO portfolio_v3_atlas.incidents (tenant_id,incident_id,version,title,source_kind,source_url,manifest_sha256,public_demo) VALUES (
'public-study',
'unstable-repeat',
1,
'Inconsistent repeated behavior — human review',
'owned_local_otel_fixture',
NULL,
'10cac8b11ee407a568fb113c393ddad056874611bfc430c18e20aad43761d7ca',
true
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'unstable-repeat',
1,
'baseline-3be170a33b19928e',
'2026-12-30T06:16:19.017112+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "9a028dd537d66d35a85c2f4e1da90aa2",
  "span_id": "3be170a33b19928e",
  "parent_id": null,
  "service": "s00",
  "operation": "fixture_request",
  "start_ns": 1798611379014274967,
  "end_ns": 1798611379017112091,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "bf7b2373b0094677a5bc0a291dfd11c9",
    "atlas.route": 0,
    "atlas.error_kind": "dependency",
    "http.response.status_code": 503
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'unstable-repeat',
1,
'baseline-ebd069e1b9ce8e5e',
'2026-12-30T06:16:19.016680+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "9a028dd537d66d35a85c2f4e1da90aa2",
  "span_id": "ebd069e1b9ce8e5e",
  "parent_id": "3be170a33b19928e",
  "service": "s01",
  "operation": "fixture_request",
  "start_ns": 1798611379015095923,
  "end_ns": 1798611379016680442,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "bf7b2373b0094677a5bc0a291dfd11c9",
    "atlas.route": 0,
    "atlas.error_kind": "dependency",
    "http.response.status_code": 503
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'unstable-repeat',
1,
'baseline-9f91499a142f0afb',
'2026-12-30T06:16:19.015840+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "9a028dd537d66d35a85c2f4e1da90aa2",
  "span_id": "9f91499a142f0afb",
  "parent_id": "ebd069e1b9ce8e5e",
  "service": "s02",
  "operation": "fixture_request",
  "start_ns": 1798611379015799240,
  "end_ns": 1798611379015839686,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "bf7b2373b0094677a5bc0a291dfd11c9",
    "atlas.route": 0,
    "atlas.error_kind": "local_validation",
    "http.response.status_code": 500
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'unstable-repeat',
1,
'baseline-0d33edb00de3e5f5',
'2026-12-30T06:16:19.028270+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "882f8d559d8571b5dd4c27953fb7ca19",
  "span_id": "0d33edb00de3e5f5",
  "parent_id": null,
  "service": "s05",
  "operation": "fixture_request",
  "start_ns": 1798611379020810384,
  "end_ns": 1798611379028269648,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "bf7b2373b0094677a5bc0a291dfd11c9",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'unstable-repeat',
1,
'baseline-b2f1561a7831e692',
'2026-12-30T06:16:19.027651+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "882f8d559d8571b5dd4c27953fb7ca19",
  "span_id": "b2f1561a7831e692",
  "parent_id": "0d33edb00de3e5f5",
  "service": "s06",
  "operation": "fixture_request",
  "start_ns": 1798611379021689738,
  "end_ns": 1798611379027650865,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "bf7b2373b0094677a5bc0a291dfd11c9",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'unstable-repeat',
1,
'baseline-06830d9eec8cdf6a',
'2026-12-30T06:16:19.026279+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "882f8d559d8571b5dd4c27953fb7ca19",
  "span_id": "06830d9eec8cdf6a",
  "parent_id": "b2f1561a7831e692",
  "service": "s07",
  "operation": "fixture_request",
  "start_ns": 1798611379022512424,
  "end_ns": 1798611379026279436,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "bf7b2373b0094677a5bc0a291dfd11c9",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'unstable-repeat',
1,
'baseline-8785897e50e38044',
'2026-12-30T06:16:19.025853+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "882f8d559d8571b5dd4c27953fb7ca19",
  "span_id": "8785897e50e38044",
  "parent_id": "06830d9eec8cdf6a",
  "service": "s08",
  "operation": "fixture_request",
  "start_ns": 1798611379024601677,
  "end_ns": 1798611379025853040,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "bf7b2373b0094677a5bc0a291dfd11c9",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'unstable-repeat',
1,
'baseline-eefc8b969d3a1d8e',
'2026-12-30T06:16:19.025436+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "882f8d559d8571b5dd4c27953fb7ca19",
  "span_id": "eefc8b969d3a1d8e",
  "parent_id": "8785897e50e38044",
  "service": "s09",
  "operation": "fixture_request",
  "start_ns": 1798611379025401698,
  "end_ns": 1798611379025436474,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "bf7b2373b0094677a5bc0a291dfd11c9",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'unstable-repeat',
1,
'baseline-0d8edf45012e6a0f',
'2026-12-30T06:16:19.034203+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "4a30d05352a0bfe99ad2a3a8cac35162",
  "span_id": "0d8edf45012e6a0f",
  "parent_id": null,
  "service": "s10",
  "operation": "fixture_request",
  "start_ns": 1798611379029505189,
  "end_ns": 1798611379034202565,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "bf7b2373b0094677a5bc0a291dfd11c9",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'unstable-repeat',
1,
'baseline-10e5424e2d396ed7',
'2026-12-30T06:16:19.033804+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "4a30d05352a0bfe99ad2a3a8cac35162",
  "span_id": "10e5424e2d396ed7",
  "parent_id": "0d8edf45012e6a0f",
  "service": "s11",
  "operation": "fixture_request",
  "start_ns": 1798611379030172605,
  "end_ns": 1798611379033803942,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "bf7b2373b0094677a5bc0a291dfd11c9",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'unstable-repeat',
1,
'baseline-349a33ae2812fba0',
'2026-12-30T06:16:19.033390+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "4a30d05352a0bfe99ad2a3a8cac35162",
  "span_id": "349a33ae2812fba0",
  "parent_id": "10e5424e2d396ed7",
  "service": "s12",
  "operation": "fixture_request",
  "start_ns": 1798611379031052801,
  "end_ns": 1798611379033389494,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "bf7b2373b0094677a5bc0a291dfd11c9",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'unstable-repeat',
1,
'baseline-14fff48614c091fd',
'2026-12-30T06:16:19.032872+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "4a30d05352a0bfe99ad2a3a8cac35162",
  "span_id": "14fff48614c091fd",
  "parent_id": "349a33ae2812fba0",
  "service": "s13",
  "operation": "fixture_request",
  "start_ns": 1798611379031718080,
  "end_ns": 1798611379032871578,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "bf7b2373b0094677a5bc0a291dfd11c9",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'unstable-repeat',
1,
'baseline-7509de66236e399d',
'2026-12-30T06:16:19.032470+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "4a30d05352a0bfe99ad2a3a8cac35162",
  "span_id": "7509de66236e399d",
  "parent_id": "14fff48614c091fd",
  "service": "s14",
  "operation": "fixture_request",
  "start_ns": 1798611379032437115,
  "end_ns": 1798611379032469637,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "bf7b2373b0094677a5bc0a291dfd11c9",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'unstable-repeat',
1,
'baseline-0f4faac5e77be82d',
'2026-12-30T06:16:19.040583+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "a61cd8a6adbe8b2fd4e38d7d8f68ceef",
  "span_id": "0f4faac5e77be82d",
  "parent_id": null,
  "service": "s15",
  "operation": "fixture_request",
  "start_ns": 1798611379035541522,
  "end_ns": 1798611379040583121,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "bf7b2373b0094677a5bc0a291dfd11c9",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'unstable-repeat',
1,
'baseline-6e0ed6778ddfb5b8',
'2026-12-30T06:16:19.040024+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "a61cd8a6adbe8b2fd4e38d7d8f68ceef",
  "span_id": "6e0ed6778ddfb5b8",
  "parent_id": "0f4faac5e77be82d",
  "service": "s16",
  "operation": "fixture_request",
  "start_ns": 1798611379036311848,
  "end_ns": 1798611379040023456,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "bf7b2373b0094677a5bc0a291dfd11c9",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'unstable-repeat',
1,
'baseline-4cb0629ccadd66b0',
'2026-12-30T06:16:19.039662+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "a61cd8a6adbe8b2fd4e38d7d8f68ceef",
  "span_id": "4cb0629ccadd66b0",
  "parent_id": "6e0ed6778ddfb5b8",
  "service": "s17",
  "operation": "fixture_request",
  "start_ns": 1798611379036966875,
  "end_ns": 1798611379039661892,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "bf7b2373b0094677a5bc0a291dfd11c9",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'unstable-repeat',
1,
'baseline-bdc90326cc06d210',
'2026-12-30T06:16:19.038983+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "a61cd8a6adbe8b2fd4e38d7d8f68ceef",
  "span_id": "bdc90326cc06d210",
  "parent_id": "4cb0629ccadd66b0",
  "service": "s18",
  "operation": "fixture_request",
  "start_ns": 1798611379037755523,
  "end_ns": 1798611379038982570,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "bf7b2373b0094677a5bc0a291dfd11c9",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'unstable-repeat',
1,
'baseline-2bfef767c240bd2c',
'2026-12-30T06:16:19.038630+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "a61cd8a6adbe8b2fd4e38d7d8f68ceef",
  "span_id": "2bfef767c240bd2c",
  "parent_id": "bdc90326cc06d210",
  "service": "s19",
  "operation": "fixture_request",
  "start_ns": 1798611379038597788,
  "end_ns": 1798611379038629989,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "bf7b2373b0094677a5bc0a291dfd11c9",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.audit_outcomes (tenant_id,incident_id,version,run_id,as_of,engine_version,status,result,result_sha256) VALUES (
'public-study',
'unstable-repeat',
1,
'local-observed',
'2026-12-30T06:16:19.040583+00:00',
'atlas-v3-local-1',
'REVIEW',
'{
  "scope": "Actual isolated local service processes, synthetic injected faults, no external action. One-minimal among available owned substitutes; not causal proof.",
  "repeats": 3,
  "max_executions": 180,
  "baseline": {
    "repairs": [],
    "successes": 1,
    "repeats": 3,
    "success_rate": 0.3333333333333333,
    "wilson95_descriptive": [
      0.061492,
      0.79234
    ],
    "trials": [
      {
        "complete": true,
        "issues": [],
        "failed_routes": 1,
        "leaf_baseline": [
          "s02"
        ],
        "span_count": 18,
        "elapsed_ms": 28.263,
        "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
        "transition_count": 0,
        "trace_sha256": "a6f1f51dd22230f7277f91df92edd744d30983d85529dd70e4fcdba5482cc776"
      },
      {
        "complete": true,
        "issues": [],
        "failed_routes": 0,
        "leaf_baseline": [],
        "span_count": 20,
        "elapsed_ms": 29.185,
        "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
        "transition_count": 0,
        "trace_sha256": "488891abb844b299643ab74d1ae1a0eca3804a1e5e2fd818195ff6f92f574d61"
      },
      {
        "complete": true,
        "issues": [],
        "failed_routes": 1,
        "leaf_baseline": [
          "s02"
        ],
        "span_count": 18,
        "elapsed_ms": 22.401,
        "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
        "transition_count": 0,
        "trace_sha256": "e7fb4bca047916df467d2a0d158dae014c36d79d1483d484094f14a0fb2869e3"
      }
    ],
    "state": "UNCERTAIN"
  },
  "one_minimal": [],
  "status": "REVIEW",
  "reason": "mixed repeated outcomes; human review required",
  "executions": 3,
  "trial_groups": [
    {
      "repairs": [],
      "successes": 1,
      "repeats": 3,
      "success_rate": 0.3333333333333333,
      "wilson95_descriptive": [
        0.061492,
        0.79234
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s02"
          ],
          "span_count": 18,
          "elapsed_ms": 28.263,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "a6f1f51dd22230f7277f91df92edd744d30983d85529dd70e4fcdba5482cc776"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 29.185,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "488891abb844b299643ab74d1ae1a0eca3804a1e5e2fd818195ff6f92f574d61"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s02"
          ],
          "span_count": 18,
          "elapsed_ms": 22.401,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "e7fb4bca047916df467d2a0d158dae014c36d79d1483d484094f14a0fb2869e3"
        }
      ],
      "state": "UNCERTAIN"
    }
  ],
  "representative_packet_manifest": {
    "baseline": {
      "emitted_count": 18,
      "visible_count": 18,
      "outcomes": [
        {
          "route": "s00",
          "status": 503,
          "visited": [
            "s00",
            "s01",
            "s02"
          ]
        },
        {
          "route": "s05",
          "status": 200,
          "visited": [
            "s05",
            "s06",
            "s07",
            "s08",
            "s09"
          ]
        },
        {
          "route": "s10",
          "status": 200,
          "visited": [
            "s10",
            "s11",
            "s12",
            "s13",
            "s14"
          ]
        },
        {
          "route": "s15",
          "status": 200,
          "visited": [
            "s15",
            "s16",
            "s17",
            "s18",
            "s19"
          ]
        }
      ],
      "trial": "bf7b2373b0094677a5bc0a291dfd11c9",
      "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
      "final_state_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
      "transitions": []
    }
  }
}'::jsonb,
'5def4f7fdbb3c2d912fd271fc6d0f877100373139255a0bbf058f152432180ea'
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'unstable-repeat',
1,
'local-observed',
's02',
'OBSERVED_LEAF',
'[
  "baseline repeated traces"
]'::jsonb
);
INSERT INTO portfolio_v3_atlas.incidents (tenant_id,incident_id,version,title,source_kind,source_url,manifest_sha256,public_demo) VALUES (
'public-study',
'healthy-complete',
1,
'Complete healthy control',
'owned_local_otel_fixture',
NULL,
'cee0d44bdc06a20d8f404d19119b509f8f0c2b9245da3c440636d0afeb3be323',
true
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'healthy-complete',
1,
'baseline-41977a55fea16981',
'2026-12-30T06:16:19.101728+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "2e2a8eed021d5770a687a8a52bfd530d",
  "span_id": "41977a55fea16981",
  "parent_id": null,
  "service": "s00",
  "operation": "fixture_request",
  "start_ns": 1798611379096871407,
  "end_ns": 1798611379101727998,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "f7203b7c1c4641d3ae70f7880a1ebfb3",
    "atlas.route": 0,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'healthy-complete',
1,
'baseline-f318fdafc2ded21c',
'2026-12-30T06:16:19.101125+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "2e2a8eed021d5770a687a8a52bfd530d",
  "span_id": "f318fdafc2ded21c",
  "parent_id": "41977a55fea16981",
  "service": "s01",
  "operation": "fixture_request",
  "start_ns": 1798611379097635141,
  "end_ns": 1798611379101124774,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "f7203b7c1c4641d3ae70f7880a1ebfb3",
    "atlas.route": 0,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'healthy-complete',
1,
'baseline-1e4ff3e8adb5c816',
'2026-12-30T06:16:19.100735+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "2e2a8eed021d5770a687a8a52bfd530d",
  "span_id": "1e4ff3e8adb5c816",
  "parent_id": "f318fdafc2ded21c",
  "service": "s02",
  "operation": "fixture_request",
  "start_ns": 1798611379098372114,
  "end_ns": 1798611379100734625,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "f7203b7c1c4641d3ae70f7880a1ebfb3",
    "atlas.route": 0,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'healthy-complete',
1,
'baseline-daefc6abf69a4cd5',
'2026-12-30T06:16:19.100164+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "2e2a8eed021d5770a687a8a52bfd530d",
  "span_id": "daefc6abf69a4cd5",
  "parent_id": "1e4ff3e8adb5c816",
  "service": "s03",
  "operation": "fixture_request",
  "start_ns": 1798611379099023833,
  "end_ns": 1798611379100163927,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "f7203b7c1c4641d3ae70f7880a1ebfb3",
    "atlas.route": 0,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'healthy-complete',
1,
'baseline-c178e3916fa929d0',
'2026-12-30T06:16:19.099789+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "2e2a8eed021d5770a687a8a52bfd530d",
  "span_id": "c178e3916fa929d0",
  "parent_id": "daefc6abf69a4cd5",
  "service": "s04",
  "operation": "fixture_request",
  "start_ns": 1798611379099756178,
  "end_ns": 1798611379099789311,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "f7203b7c1c4641d3ae70f7880a1ebfb3",
    "atlas.route": 0,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'healthy-complete',
1,
'baseline-93a6c4fed34fb57b',
'2026-12-30T06:16:19.108046+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "e52fb40429fc1d702c52fffc0c542517",
  "span_id": "93a6c4fed34fb57b",
  "parent_id": null,
  "service": "s05",
  "operation": "fixture_request",
  "start_ns": 1798611379102712241,
  "end_ns": 1798611379108045618,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "f7203b7c1c4641d3ae70f7880a1ebfb3",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'healthy-complete',
1,
'baseline-ae4b98fc9a6d7d99',
'2026-12-30T06:16:19.107374+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "e52fb40429fc1d702c52fffc0c542517",
  "span_id": "ae4b98fc9a6d7d99",
  "parent_id": "93a6c4fed34fb57b",
  "service": "s06",
  "operation": "fixture_request",
  "start_ns": 1798611379103800788,
  "end_ns": 1798611379107374284,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "f7203b7c1c4641d3ae70f7880a1ebfb3",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'healthy-complete',
1,
'baseline-ba38f4bf3df3c63f',
'2026-12-30T06:16:19.106972+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "e52fb40429fc1d702c52fffc0c542517",
  "span_id": "ba38f4bf3df3c63f",
  "parent_id": "ae4b98fc9a6d7d99",
  "service": "s07",
  "operation": "fixture_request",
  "start_ns": 1798611379104520851,
  "end_ns": 1798611379106971548,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "f7203b7c1c4641d3ae70f7880a1ebfb3",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'healthy-complete',
1,
'baseline-dcb8b9dc99499ab9',
'2026-12-30T06:16:19.106560+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "e52fb40429fc1d702c52fffc0c542517",
  "span_id": "dcb8b9dc99499ab9",
  "parent_id": "ba38f4bf3df3c63f",
  "service": "s08",
  "operation": "fixture_request",
  "start_ns": 1798611379105222005,
  "end_ns": 1798611379106559790,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "f7203b7c1c4641d3ae70f7880a1ebfb3",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'healthy-complete',
1,
'baseline-da02dfed9d621332',
'2026-12-30T06:16:19.106087+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "e52fb40429fc1d702c52fffc0c542517",
  "span_id": "da02dfed9d621332",
  "parent_id": "dcb8b9dc99499ab9",
  "service": "s09",
  "operation": "fixture_request",
  "start_ns": 1798611379106056135,
  "end_ns": 1798611379106087194,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "f7203b7c1c4641d3ae70f7880a1ebfb3",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'healthy-complete',
1,
'baseline-9ca1c4db3bf7e782',
'2026-12-30T06:16:19.113425+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "f280d55c3ef7863e11c312f542a318a0",
  "span_id": "9ca1c4db3bf7e782",
  "parent_id": null,
  "service": "s10",
  "operation": "fixture_request",
  "start_ns": 1798611379109141554,
  "end_ns": 1798611379113425388,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "f7203b7c1c4641d3ae70f7880a1ebfb3",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'healthy-complete',
1,
'baseline-7eb9090e9d385212',
'2026-12-30T06:16:19.113029+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "f280d55c3ef7863e11c312f542a318a0",
  "span_id": "7eb9090e9d385212",
  "parent_id": "9ca1c4db3bf7e782",
  "service": "s11",
  "operation": "fixture_request",
  "start_ns": 1798611379109808191,
  "end_ns": 1798611379113029281,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "f7203b7c1c4641d3ae70f7880a1ebfb3",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'healthy-complete',
1,
'baseline-d7c79587bb0c4451',
'2026-12-30T06:16:19.112537+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "f280d55c3ef7863e11c312f542a318a0",
  "span_id": "d7c79587bb0c4451",
  "parent_id": "7eb9090e9d385212",
  "service": "s12",
  "operation": "fixture_request",
  "start_ns": 1798611379110464133,
  "end_ns": 1798611379112536729,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "f7203b7c1c4641d3ae70f7880a1ebfb3",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'healthy-complete',
1,
'baseline-e5679e2607a6de42',
'2026-12-30T06:16:19.112072+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "f280d55c3ef7863e11c312f542a318a0",
  "span_id": "e5679e2607a6de42",
  "parent_id": "d7c79587bb0c4451",
  "service": "s13",
  "operation": "fixture_request",
  "start_ns": 1798611379111039721,
  "end_ns": 1798611379112072472,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "f7203b7c1c4641d3ae70f7880a1ebfb3",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'healthy-complete',
1,
'baseline-f4a3256797793b00',
'2026-12-30T06:16:19.111689+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "f280d55c3ef7863e11c312f542a318a0",
  "span_id": "f4a3256797793b00",
  "parent_id": "e5679e2607a6de42",
  "service": "s14",
  "operation": "fixture_request",
  "start_ns": 1798611379111658030,
  "end_ns": 1798611379111689269,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "f7203b7c1c4641d3ae70f7880a1ebfb3",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'healthy-complete',
1,
'baseline-367f228950f4b9cd',
'2026-12-30T06:16:19.119082+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "380dd6e03c6cb1ba34e7371a187cf662",
  "span_id": "367f228950f4b9cd",
  "parent_id": null,
  "service": "s15",
  "operation": "fixture_request",
  "start_ns": 1798611379114312934,
  "end_ns": 1798611379119082471,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "f7203b7c1c4641d3ae70f7880a1ebfb3",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'healthy-complete',
1,
'baseline-0faefdbb1e33a05d',
'2026-12-30T06:16:19.118714+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "380dd6e03c6cb1ba34e7371a187cf662",
  "span_id": "0faefdbb1e33a05d",
  "parent_id": "367f228950f4b9cd",
  "service": "s16",
  "operation": "fixture_request",
  "start_ns": 1798611379115509316,
  "end_ns": 1798611379118714211,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "f7203b7c1c4641d3ae70f7880a1ebfb3",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'healthy-complete',
1,
'baseline-b1e1592dab4902aa',
'2026-12-30T06:16:19.118348+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "380dd6e03c6cb1ba34e7371a187cf662",
  "span_id": "b1e1592dab4902aa",
  "parent_id": "0faefdbb1e33a05d",
  "service": "s17",
  "operation": "fixture_request",
  "start_ns": 1798611379116323747,
  "end_ns": 1798611379118347832,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "f7203b7c1c4641d3ae70f7880a1ebfb3",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'healthy-complete',
1,
'baseline-5435e4ea70dae051',
'2026-12-30T06:16:19.117950+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "380dd6e03c6cb1ba34e7371a187cf662",
  "span_id": "5435e4ea70dae051",
  "parent_id": "b1e1592dab4902aa",
  "service": "s18",
  "operation": "fixture_request",
  "start_ns": 1798611379116956667,
  "end_ns": 1798611379117949674,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "f7203b7c1c4641d3ae70f7880a1ebfb3",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'healthy-complete',
1,
'baseline-bef45d0eaa68e72b',
'2026-12-30T06:16:19.117633+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "380dd6e03c6cb1ba34e7371a187cf662",
  "span_id": "bef45d0eaa68e72b",
  "parent_id": "5435e4ea70dae051",
  "service": "s19",
  "operation": "fixture_request",
  "start_ns": 1798611379117601226,
  "end_ns": 1798611379117632535,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "f7203b7c1c4641d3ae70f7880a1ebfb3",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.audit_outcomes (tenant_id,incident_id,version,run_id,as_of,engine_version,status,result,result_sha256) VALUES (
'public-study',
'healthy-complete',
1,
'local-observed',
'2026-12-30T06:16:19.119082+00:00',
'atlas-v3-local-1',
'NO_FAILURE_OBSERVED',
'{
  "scope": "Actual isolated local service processes, synthetic injected faults, no external action. One-minimal among available owned substitutes; not causal proof.",
  "repeats": 3,
  "max_executions": 180,
  "baseline": {
    "repairs": [],
    "successes": 3,
    "repeats": 3,
    "success_rate": 1.0,
    "wilson95_descriptive": [
      0.438503,
      1
    ],
    "trials": [
      {
        "complete": true,
        "issues": [],
        "failed_routes": 0,
        "leaf_baseline": [],
        "span_count": 20,
        "elapsed_ms": 24.34,
        "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
        "transition_count": 0,
        "trace_sha256": "1eaf1d9a05b856f254d07573b4827e005ddf2976a62db24fdfbc1d9bb5d6acb3"
      },
      {
        "complete": true,
        "issues": [],
        "failed_routes": 0,
        "leaf_baseline": [],
        "span_count": 20,
        "elapsed_ms": 29.252,
        "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
        "transition_count": 0,
        "trace_sha256": "6b59b5906bcd0371cac95ef273ac3cb752b680e46080912178c029ff10ee1823"
      },
      {
        "complete": true,
        "issues": [],
        "failed_routes": 0,
        "leaf_baseline": [],
        "span_count": 20,
        "elapsed_ms": 28.961,
        "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
        "transition_count": 0,
        "trace_sha256": "c912dfbd2eeab8a582894eec9c4c4a4c167cf1b8a6914c940d0f97477ee94ee2"
      }
    ],
    "state": "SUCCESS"
  },
  "one_minimal": [],
  "status": "NO_FAILURE_OBSERVED",
  "executions": 3,
  "trial_groups": [
    {
      "repairs": [],
      "successes": 3,
      "repeats": 3,
      "success_rate": 1.0,
      "wilson95_descriptive": [
        0.438503,
        1
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 24.34,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "1eaf1d9a05b856f254d07573b4827e005ddf2976a62db24fdfbc1d9bb5d6acb3"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 29.252,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "6b59b5906bcd0371cac95ef273ac3cb752b680e46080912178c029ff10ee1823"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 28.961,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "c912dfbd2eeab8a582894eec9c4c4a4c167cf1b8a6914c940d0f97477ee94ee2"
        }
      ],
      "state": "SUCCESS"
    }
  ],
  "representative_packet_manifest": {
    "baseline": {
      "emitted_count": 20,
      "visible_count": 20,
      "outcomes": [
        {
          "route": "s00",
          "status": 200,
          "visited": [
            "s00",
            "s01",
            "s02",
            "s03",
            "s04"
          ]
        },
        {
          "route": "s05",
          "status": 200,
          "visited": [
            "s05",
            "s06",
            "s07",
            "s08",
            "s09"
          ]
        },
        {
          "route": "s10",
          "status": 200,
          "visited": [
            "s10",
            "s11",
            "s12",
            "s13",
            "s14"
          ]
        },
        {
          "route": "s15",
          "status": 200,
          "visited": [
            "s15",
            "s16",
            "s17",
            "s18",
            "s19"
          ]
        }
      ],
      "trial": "f7203b7c1c4641d3ae70f7880a1ebfb3",
      "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
      "final_state_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
      "transitions": []
    }
  }
}'::jsonb,
'a3c0a3610547484d29a5786400b351a0acee23e5e5e9f7d44721126f9d6177e2'
);
INSERT INTO portfolio_v3_atlas.incidents (tenant_id,incident_id,version,title,source_kind,source_url,manifest_sha256,public_demo) VALUES (
'public-study',
'budget-review',
1,
'Exhausted intervention budget — human review',
'owned_local_otel_fixture',
NULL,
'5135b2c4487ae44ef8a02dade67dc17fb36dfc585cc1988b731836c2b0b11787',
true
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'budget-review',
1,
'baseline-1253763e6aa947a5',
'2026-12-30T06:16:19.188961+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "08d5c709cb0534b90cc770fe1a79dfef",
  "span_id": "1253763e6aa947a5",
  "parent_id": null,
  "service": "s00",
  "operation": "fixture_request",
  "start_ns": 1798611379182607941,
  "end_ns": 1798611379188961357,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "da72089f1d2049129aacb1c0e5fbf3c5",
    "atlas.route": 0,
    "atlas.error_kind": "dependency",
    "http.response.status_code": 503
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'budget-review',
1,
'baseline-3cd6ca2c52f818bd',
'2026-12-30T06:16:19.188397+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "08d5c709cb0534b90cc770fe1a79dfef",
  "span_id": "3cd6ca2c52f818bd",
  "parent_id": "1253763e6aa947a5",
  "service": "s01",
  "operation": "fixture_request",
  "start_ns": 1798611379183366129,
  "end_ns": 1798611379188396877,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "da72089f1d2049129aacb1c0e5fbf3c5",
    "atlas.route": 0,
    "atlas.error_kind": "dependency",
    "http.response.status_code": 503
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'budget-review',
1,
'baseline-e55c006fe92b1783',
'2026-12-30T06:16:19.187773+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "08d5c709cb0534b90cc770fe1a79dfef",
  "span_id": "e55c006fe92b1783",
  "parent_id": "3cd6ca2c52f818bd",
  "service": "s02",
  "operation": "fixture_request",
  "start_ns": 1798611379184066302,
  "end_ns": 1798611379187773182,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "da72089f1d2049129aacb1c0e5fbf3c5",
    "atlas.route": 0,
    "atlas.error_kind": "dependency",
    "http.response.status_code": 503
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'budget-review',
1,
'baseline-e0983a5d2ade686b',
'2026-12-30T06:16:19.186634+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "08d5c709cb0534b90cc770fe1a79dfef",
  "span_id": "e0983a5d2ade686b",
  "parent_id": "e55c006fe92b1783",
  "service": "s03",
  "operation": "fixture_request",
  "start_ns": 1798611379184898904,
  "end_ns": 1798611379186633515,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "da72089f1d2049129aacb1c0e5fbf3c5",
    "atlas.route": 0,
    "atlas.error_kind": "dependency",
    "http.response.status_code": 503
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'budget-review',
1,
'baseline-0c453444fb626303',
'2026-12-30T06:16:19.186204+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "08d5c709cb0534b90cc770fe1a79dfef",
  "span_id": "0c453444fb626303",
  "parent_id": "e0983a5d2ade686b",
  "service": "s04",
  "operation": "fixture_request",
  "start_ns": 1798611379186163189,
  "end_ns": 1798611379186203956,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "da72089f1d2049129aacb1c0e5fbf3c5",
    "atlas.route": 0,
    "atlas.error_kind": "local_validation",
    "http.response.status_code": 500
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'budget-review',
1,
'baseline-e4eb53259379da52',
'2026-12-30T06:16:19.195208+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "e75f45bb17388bca1b9b4165fa4bf41d",
  "span_id": "e4eb53259379da52",
  "parent_id": null,
  "service": "s05",
  "operation": "fixture_request",
  "start_ns": 1798611379190456492,
  "end_ns": 1798611379195207868,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "da72089f1d2049129aacb1c0e5fbf3c5",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'budget-review',
1,
'baseline-241c0c52e67d1681',
'2026-12-30T06:16:19.194812+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "e75f45bb17388bca1b9b4165fa4bf41d",
  "span_id": "241c0c52e67d1681",
  "parent_id": "e4eb53259379da52",
  "service": "s06",
  "operation": "fixture_request",
  "start_ns": 1798611379191146011,
  "end_ns": 1798611379194812437,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "da72089f1d2049129aacb1c0e5fbf3c5",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'budget-review',
1,
'baseline-b1a19e104850ac70',
'2026-12-30T06:16:19.194379+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "e75f45bb17388bca1b9b4165fa4bf41d",
  "span_id": "b1a19e104850ac70",
  "parent_id": "241c0c52e67d1681",
  "service": "s07",
  "operation": "fixture_request",
  "start_ns": 1798611379191891195,
  "end_ns": 1798611379194378509,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "da72089f1d2049129aacb1c0e5fbf3c5",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'budget-review',
1,
'baseline-26d9ee9f9c707e83',
'2026-12-30T06:16:19.193879+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "e75f45bb17388bca1b9b4165fa4bf41d",
  "span_id": "26d9ee9f9c707e83",
  "parent_id": "b1a19e104850ac70",
  "service": "s08",
  "operation": "fixture_request",
  "start_ns": 1798611379192612394,
  "end_ns": 1798611379193878715,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "da72089f1d2049129aacb1c0e5fbf3c5",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'budget-review',
1,
'baseline-256c807c489bb624',
'2026-12-30T06:16:19.193461+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "e75f45bb17388bca1b9b4165fa4bf41d",
  "span_id": "256c807c489bb624",
  "parent_id": "26d9ee9f9c707e83",
  "service": "s09",
  "operation": "fixture_request",
  "start_ns": 1798611379193426398,
  "end_ns": 1798611379193461244,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "da72089f1d2049129aacb1c0e5fbf3c5",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'budget-review',
1,
'baseline-717fb6266df17a8a',
'2026-12-30T06:16:19.201307+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "667a66da36d00df1f1bc7b43a01bc2ad",
  "span_id": "717fb6266df17a8a",
  "parent_id": null,
  "service": "s10",
  "operation": "fixture_request",
  "start_ns": 1798611379196507003,
  "end_ns": 1798611379201307408,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "da72089f1d2049129aacb1c0e5fbf3c5",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'budget-review',
1,
'baseline-2bf20efa53ab4611',
'2026-12-30T06:16:19.200872+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "667a66da36d00df1f1bc7b43a01bc2ad",
  "span_id": "2bf20efa53ab4611",
  "parent_id": "717fb6266df17a8a",
  "service": "s11",
  "operation": "fixture_request",
  "start_ns": 1798611379197202733,
  "end_ns": 1798611379200872402,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "da72089f1d2049129aacb1c0e5fbf3c5",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'budget-review',
1,
'baseline-b959e10a71a66e0f',
'2026-12-30T06:16:19.200433+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "667a66da36d00df1f1bc7b43a01bc2ad",
  "span_id": "b959e10a71a66e0f",
  "parent_id": "2bf20efa53ab4611",
  "service": "s12",
  "operation": "fixture_request",
  "start_ns": 1798611379198014594,
  "end_ns": 1798611379200433021,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "da72089f1d2049129aacb1c0e5fbf3c5",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'budget-review',
1,
'baseline-5a2993d02e081b1e',
'2026-12-30T06:16:19.200032+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "667a66da36d00df1f1bc7b43a01bc2ad",
  "span_id": "5a2993d02e081b1e",
  "parent_id": "b959e10a71a66e0f",
  "service": "s13",
  "operation": "fixture_request",
  "start_ns": 1798611379198811518,
  "end_ns": 1798611379200032234,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "da72089f1d2049129aacb1c0e5fbf3c5",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'budget-review',
1,
'baseline-73668ff53f57ece3',
'2026-12-30T06:16:19.199682+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "667a66da36d00df1f1bc7b43a01bc2ad",
  "span_id": "73668ff53f57ece3",
  "parent_id": "5a2993d02e081b1e",
  "service": "s14",
  "operation": "fixture_request",
  "start_ns": 1798611379199649245,
  "end_ns": 1798611379199681907,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "da72089f1d2049129aacb1c0e5fbf3c5",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'budget-review',
1,
'baseline-49f0724282261a53',
'2026-12-30T06:16:19.207016+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "dadecc76948b0f5bad6e678fd8106706",
  "span_id": "49f0724282261a53",
  "parent_id": null,
  "service": "s15",
  "operation": "fixture_request",
  "start_ns": 1798611379202540794,
  "end_ns": 1798611379207016399,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "da72089f1d2049129aacb1c0e5fbf3c5",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'budget-review',
1,
'baseline-832f6ca145b5173c',
'2026-12-30T06:16:19.206606+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "dadecc76948b0f5bad6e678fd8106706",
  "span_id": "832f6ca145b5173c",
  "parent_id": "49f0724282261a53",
  "service": "s16",
  "operation": "fixture_request",
  "start_ns": 1798611379203157937,
  "end_ns": 1798611379206606416,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "da72089f1d2049129aacb1c0e5fbf3c5",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'budget-review',
1,
'baseline-a84b81ffc3df186d',
'2026-12-30T06:16:19.206135+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "dadecc76948b0f5bad6e678fd8106706",
  "span_id": "a84b81ffc3df186d",
  "parent_id": "832f6ca145b5173c",
  "service": "s17",
  "operation": "fixture_request",
  "start_ns": 1798611379203987901,
  "end_ns": 1798611379206134841,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "da72089f1d2049129aacb1c0e5fbf3c5",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'budget-review',
1,
'baseline-271da96cc1a40447',
'2026-12-30T06:16:19.205759+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "dadecc76948b0f5bad6e678fd8106706",
  "span_id": "271da96cc1a40447",
  "parent_id": "a84b81ffc3df186d",
  "service": "s18",
  "operation": "fixture_request",
  "start_ns": 1798611379204622265,
  "end_ns": 1798611379205758922,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "da72089f1d2049129aacb1c0e5fbf3c5",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'budget-review',
1,
'baseline-41d9313fdc9f23d8',
'2026-12-30T06:16:19.205414+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "dadecc76948b0f5bad6e678fd8106706",
  "span_id": "41d9313fdc9f23d8",
  "parent_id": "271da96cc1a40447",
  "service": "s19",
  "operation": "fixture_request",
  "start_ns": 1798611379205380874,
  "end_ns": 1798611379205414266,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "da72089f1d2049129aacb1c0e5fbf3c5",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.audit_outcomes (tenant_id,incident_id,version,run_id,as_of,engine_version,status,result,result_sha256) VALUES (
'public-study',
'budget-review',
1,
'local-observed',
'2026-12-30T06:16:19.207016+00:00',
'atlas-v3-local-1',
'REVIEW',
'{
  "scope": "Actual isolated local service processes, synthetic injected faults, no external action. One-minimal among available owned substitutes; not causal proof.",
  "repeats": 3,
  "max_executions": 3,
  "baseline": {
    "repairs": [],
    "successes": 0,
    "repeats": 3,
    "success_rate": 0.0,
    "wilson95_descriptive": [
      0,
      0.561497
    ],
    "trials": [
      {
        "complete": true,
        "issues": [],
        "failed_routes": 1,
        "leaf_baseline": [
          "s04"
        ],
        "span_count": 20,
        "elapsed_ms": 26.525,
        "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
        "transition_count": 0,
        "trace_sha256": "8a1f8e5f4639b9c50961ee14a3437b44f0f008ca1246ca3069845737213af167"
      },
      {
        "complete": true,
        "issues": [],
        "failed_routes": 1,
        "leaf_baseline": [
          "s04"
        ],
        "span_count": 20,
        "elapsed_ms": 29.241,
        "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
        "transition_count": 0,
        "trace_sha256": "4a6263c28e9f94c30dfd419c5aec5807f171a80678d03c5a6264eda815a175a0"
      },
      {
        "complete": true,
        "issues": [],
        "failed_routes": 1,
        "leaf_baseline": [
          "s04"
        ],
        "span_count": 20,
        "elapsed_ms": 30.967,
        "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
        "transition_count": 0,
        "trace_sha256": "93d9465d8a86c744765325ef61d6ec2ff8ea2f5819c924d3d9a4601162ade70e"
      }
    ],
    "state": "FAILURE"
  },
  "one_minimal": [],
  "status": "REVIEW",
  "reason": "execution budget exhausted including repeat and minimality checks",
  "executions": 3,
  "trial_groups": [
    {
      "repairs": [],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s04"
          ],
          "span_count": 20,
          "elapsed_ms": 26.525,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "8a1f8e5f4639b9c50961ee14a3437b44f0f008ca1246ca3069845737213af167"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s04"
          ],
          "span_count": 20,
          "elapsed_ms": 29.241,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "4a6263c28e9f94c30dfd419c5aec5807f171a80678d03c5a6264eda815a175a0"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s04"
          ],
          "span_count": 20,
          "elapsed_ms": 30.967,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "93d9465d8a86c744765325ef61d6ec2ff8ea2f5819c924d3d9a4601162ade70e"
        }
      ],
      "state": "FAILURE"
    }
  ],
  "representative_packet_manifest": {
    "baseline": {
      "emitted_count": 20,
      "visible_count": 20,
      "outcomes": [
        {
          "route": "s00",
          "status": 503,
          "visited": [
            "s00",
            "s01",
            "s02",
            "s03",
            "s04"
          ]
        },
        {
          "route": "s05",
          "status": 200,
          "visited": [
            "s05",
            "s06",
            "s07",
            "s08",
            "s09"
          ]
        },
        {
          "route": "s10",
          "status": 200,
          "visited": [
            "s10",
            "s11",
            "s12",
            "s13",
            "s14"
          ]
        },
        {
          "route": "s15",
          "status": 200,
          "visited": [
            "s15",
            "s16",
            "s17",
            "s18",
            "s19"
          ]
        }
      ],
      "trial": "da72089f1d2049129aacb1c0e5fbf3c5",
      "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
      "final_state_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
      "transitions": []
    }
  }
}'::jsonb,
'922218c4dd7908e717b66643a882463a2ba5f5bd5b9aaaf9b04ef1ba3b4d6c21'
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'budget-review',
1,
'local-observed',
's04',
'OBSERVED_LEAF',
'[
  "baseline repeated traces"
]'::jsonb
);
INSERT INTO portfolio_v3_atlas.incidents (tenant_id,incident_id,version,title,source_kind,source_url,manifest_sha256,public_demo) VALUES (
'public-study',
'order-sensitive',
1,
'Ordered stateful recovery fixture — non-monotone counterexample',
'owned_local_otel_fixture',
NULL,
'bdce768cdfbb36b45c1b1e1e3e8521cea29873454fb03a3852456d954b21c6d6',
true
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'baseline-09dbfd46ff30fdc2',
'2026-12-30T06:16:19.275378+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "a24f6274f7a72dacf9511ee329275610",
  "span_id": "09dbfd46ff30fdc2",
  "parent_id": null,
  "service": "s00",
  "operation": "fixture_request",
  "start_ns": 1798611379272845001,
  "end_ns": 1798611379275378090,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "866829d968cf4e71a9a039604d3740e0",
    "atlas.route": 0,
    "atlas.error_kind": "dependency",
    "http.response.status_code": 503
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'baseline-e466b9e2e9f10ba0',
'2026-12-30T06:16:19.274899+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "a24f6274f7a72dacf9511ee329275610",
  "span_id": "e466b9e2e9f10ba0",
  "parent_id": "09dbfd46ff30fdc2",
  "service": "s01",
  "operation": "fixture_request",
  "start_ns": 1798611379273659535,
  "end_ns": 1798611379274898855,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "866829d968cf4e71a9a039604d3740e0",
    "atlas.route": 0,
    "atlas.error_kind": "dependency",
    "http.response.status_code": 503
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'baseline-ffa88f33968cdc17',
'2026-12-30T06:16:19.274491+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "a24f6274f7a72dacf9511ee329275610",
  "span_id": "ffa88f33968cdc17",
  "parent_id": "e466b9e2e9f10ba0",
  "service": "s02",
  "operation": "fixture_request",
  "start_ns": 1798611379274388673,
  "end_ns": 1798611379274491175,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "866829d968cf4e71a9a039604d3740e0",
    "atlas.route": 0,
    "atlas.error_kind": "local_validation",
    "http.response.status_code": 500
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'baseline-2c63157e80c281b8',
'2026-12-30T06:16:19.283850+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "23c3d3de3160cb5d3bef41119eab6044",
  "span_id": "2c63157e80c281b8",
  "parent_id": null,
  "service": "s05",
  "operation": "fixture_request",
  "start_ns": 1798611379276520181,
  "end_ns": 1798611379283850151,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "866829d968cf4e71a9a039604d3740e0",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'baseline-b66e468233de9ae5',
'2026-12-30T06:16:19.283375+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "23c3d3de3160cb5d3bef41119eab6044",
  "span_id": "b66e468233de9ae5",
  "parent_id": "2c63157e80c281b8",
  "service": "s06",
  "operation": "fixture_request",
  "start_ns": 1798611379278574360,
  "end_ns": 1798611379283375446,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "866829d968cf4e71a9a039604d3740e0",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'baseline-f0d021818cfe1936',
'2026-12-30T06:16:19.282933+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "23c3d3de3160cb5d3bef41119eab6044",
  "span_id": "f0d021818cfe1936",
  "parent_id": "b66e468233de9ae5",
  "service": "s07",
  "operation": "fixture_request",
  "start_ns": 1798611379279516293,
  "end_ns": 1798611379282933608,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "866829d968cf4e71a9a039604d3740e0",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'baseline-dad3d8c9086d24fa',
'2026-12-30T06:16:19.282503+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "23c3d3de3160cb5d3bef41119eab6044",
  "span_id": "dad3d8c9086d24fa",
  "parent_id": "f0d021818cfe1936",
  "service": "s08",
  "operation": "fixture_request",
  "start_ns": 1798611379280570184,
  "end_ns": 1798611379282503049,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "866829d968cf4e71a9a039604d3740e0",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'baseline-5065c69c3012d4a2',
'2026-12-30T06:16:19.282080+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "23c3d3de3160cb5d3bef41119eab6044",
  "span_id": "5065c69c3012d4a2",
  "parent_id": "dad3d8c9086d24fa",
  "service": "s09",
  "operation": "fixture_request",
  "start_ns": 1798611379281883958,
  "end_ns": 1798611379282080307,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "866829d968cf4e71a9a039604d3740e0",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'baseline-b757b9fe9c75333c',
'2026-12-30T06:16:19.290283+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "6c6627b5de18d88dd2789745aa3f2bb6",
  "span_id": "b757b9fe9c75333c",
  "parent_id": null,
  "service": "s10",
  "operation": "fixture_request",
  "start_ns": 1798611379284971552,
  "end_ns": 1798611379290283467,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "866829d968cf4e71a9a039604d3740e0",
    "atlas.route": 2,
    "atlas.error_kind": "dependency",
    "http.response.status_code": 503
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'baseline-2ab38d5d6696a6f0',
'2026-12-30T06:16:19.289773+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "6c6627b5de18d88dd2789745aa3f2bb6",
  "span_id": "2ab38d5d6696a6f0",
  "parent_id": "b757b9fe9c75333c",
  "service": "s11",
  "operation": "fixture_request",
  "start_ns": 1798611379285668600,
  "end_ns": 1798611379289773247,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "866829d968cf4e71a9a039604d3740e0",
    "atlas.route": 2,
    "atlas.error_kind": "dependency",
    "http.response.status_code": 503
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'baseline-c525ac70a14b543d',
'2026-12-30T06:16:19.289183+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "6c6627b5de18d88dd2789745aa3f2bb6",
  "span_id": "c525ac70a14b543d",
  "parent_id": "2ab38d5d6696a6f0",
  "service": "s12",
  "operation": "fixture_request",
  "start_ns": 1798611379286435860,
  "end_ns": 1798611379289183465,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "866829d968cf4e71a9a039604d3740e0",
    "atlas.route": 2,
    "atlas.error_kind": "dependency",
    "http.response.status_code": 503
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'baseline-9581ca79356173a8',
'2026-12-30T06:16:19.288785+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "6c6627b5de18d88dd2789745aa3f2bb6",
  "span_id": "9581ca79356173a8",
  "parent_id": "c525ac70a14b543d",
  "service": "s13",
  "operation": "fixture_request",
  "start_ns": 1798611379287226926,
  "end_ns": 1798611379288784885,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "866829d968cf4e71a9a039604d3740e0",
    "atlas.route": 2,
    "atlas.error_kind": "dependency",
    "http.response.status_code": 503
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'baseline-eaa74cb476ecd9ea',
'2026-12-30T06:16:19.288105+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "6c6627b5de18d88dd2789745aa3f2bb6",
  "span_id": "eaa74cb476ecd9ea",
  "parent_id": "9581ca79356173a8",
  "service": "s14",
  "operation": "fixture_request",
  "start_ns": 1798611379287998919,
  "end_ns": 1798611379288105339,
  "status": "ERROR",
  "attributes": {
    "atlas.fixture_trial": "866829d968cf4e71a9a039604d3740e0",
    "atlas.route": 2,
    "atlas.error_kind": "local_validation",
    "http.response.status_code": 500
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'baseline-91472e7daf76d942',
'2026-12-30T06:16:19.299363+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "1ac2852e7a2da115041364a33f9553e6",
  "span_id": "91472e7daf76d942",
  "parent_id": null,
  "service": "s15",
  "operation": "fixture_request",
  "start_ns": 1798611379291513830,
  "end_ns": 1798611379299362876,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "866829d968cf4e71a9a039604d3740e0",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'baseline-0c39db1aecc7cd71',
'2026-12-30T06:16:19.296825+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "1ac2852e7a2da115041364a33f9553e6",
  "span_id": "0c39db1aecc7cd71",
  "parent_id": "91472e7daf76d942",
  "service": "s16",
  "operation": "fixture_request",
  "start_ns": 1798611379292268268,
  "end_ns": 1798611379296825352,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "866829d968cf4e71a9a039604d3740e0",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'baseline-eec39163229d04da',
'2026-12-30T06:16:19.296303+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "1ac2852e7a2da115041364a33f9553e6",
  "span_id": "eec39163229d04da",
  "parent_id": "0c39db1aecc7cd71",
  "service": "s17",
  "operation": "fixture_request",
  "start_ns": 1798611379293143964,
  "end_ns": 1798611379296303044,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "866829d968cf4e71a9a039604d3740e0",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'baseline-dddf0a687f3a0c0a',
'2026-12-30T06:16:19.295804+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "1ac2852e7a2da115041364a33f9553e6",
  "span_id": "dddf0a687f3a0c0a",
  "parent_id": "eec39163229d04da",
  "service": "s18",
  "operation": "fixture_request",
  "start_ns": 1798611379294392528,
  "end_ns": 1798611379295803521,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "866829d968cf4e71a9a039604d3740e0",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'baseline-05f868a11acf940a',
'2026-12-30T06:16:19.295449+00:00',
'OTEL_SPAN',
'baseline',
NULL,
'{
  "trace_id": "1ac2852e7a2da115041364a33f9553e6",
  "span_id": "05f868a11acf940a",
  "parent_id": "dddf0a687f3a0c0a",
  "service": "s19",
  "operation": "fixture_request",
  "start_ns": 1798611379295346937,
  "end_ns": 1798611379295449179,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "866829d968cf4e71a9a039604d3740e0",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'verification-2c5d079c2f5c9110',
'2026-12-30T06:16:20.954098+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "c74a5735ad1c5e31e8faeedc60f29a8d",
  "span_id": "2c5d079c2f5c9110",
  "parent_id": null,
  "service": "s00",
  "operation": "fixture_request",
  "start_ns": 1798611380949476837,
  "end_ns": 1798611380954097693,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "51b74958378b4e46967f475a6441288d",
    "atlas.route": 0,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'verification-8df74a2b19662416',
'2026-12-30T06:16:20.953748+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "c74a5735ad1c5e31e8faeedc60f29a8d",
  "span_id": "8df74a2b19662416",
  "parent_id": "2c5d079c2f5c9110",
  "service": "s01",
  "operation": "fixture_request",
  "start_ns": 1798611380950098479,
  "end_ns": 1798611380953747599,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "51b74958378b4e46967f475a6441288d",
    "atlas.route": 0,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'verification-ded3b9f843f6c9a1',
'2026-12-30T06:16:20.953414+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "c74a5735ad1c5e31e8faeedc60f29a8d",
  "span_id": "ded3b9f843f6c9a1",
  "parent_id": "8df74a2b19662416",
  "service": "s02",
  "operation": "fixture_request",
  "start_ns": 1798611380950788120,
  "end_ns": 1798611380953413566,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "51b74958378b4e46967f475a6441288d",
    "atlas.route": 0,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'verification-c872a356064669d0',
'2026-12-30T06:16:20.952932+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "c74a5735ad1c5e31e8faeedc60f29a8d",
  "span_id": "c872a356064669d0",
  "parent_id": "ded3b9f843f6c9a1",
  "service": "s03",
  "operation": "fixture_request",
  "start_ns": 1798611380951632933,
  "end_ns": 1798611380952932476,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "51b74958378b4e46967f475a6441288d",
    "atlas.route": 0,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'verification-72c98911ff145720',
'2026-12-30T06:16:20.952520+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "c74a5735ad1c5e31e8faeedc60f29a8d",
  "span_id": "72c98911ff145720",
  "parent_id": "c872a356064669d0",
  "service": "s04",
  "operation": "fixture_request",
  "start_ns": 1798611380952443204,
  "end_ns": 1798611380952520269,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "51b74958378b4e46967f475a6441288d",
    "atlas.route": 0,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'verification-b7a69aacb4784b1b',
'2026-12-30T06:16:20.962222+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "2aa64de9b532a96978068dad36afcf4e",
  "span_id": "b7a69aacb4784b1b",
  "parent_id": null,
  "service": "s05",
  "operation": "fixture_request",
  "start_ns": 1798611380956062649,
  "end_ns": 1798611380962221909,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "51b74958378b4e46967f475a6441288d",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'verification-7cd94fcacb994af1',
'2026-12-30T06:16:20.961830+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "2aa64de9b532a96978068dad36afcf4e",
  "span_id": "7cd94fcacb994af1",
  "parent_id": "b7a69aacb4784b1b",
  "service": "s06",
  "operation": "fixture_request",
  "start_ns": 1798611380957200742,
  "end_ns": 1798611380961830386,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "51b74958378b4e46967f475a6441288d",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'verification-c9c780af9b931f7b',
'2026-12-30T06:16:20.961278+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "2aa64de9b532a96978068dad36afcf4e",
  "span_id": "c9c780af9b931f7b",
  "parent_id": "7cd94fcacb994af1",
  "service": "s07",
  "operation": "fixture_request",
  "start_ns": 1798611380958459986,
  "end_ns": 1798611380961278115,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "51b74958378b4e46967f475a6441288d",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'verification-58bf525bdec832fb',
'2026-12-30T06:16:20.960874+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "2aa64de9b532a96978068dad36afcf4e",
  "span_id": "58bf525bdec832fb",
  "parent_id": "c9c780af9b931f7b",
  "service": "s08",
  "operation": "fixture_request",
  "start_ns": 1798611380959286062,
  "end_ns": 1798611380960873897,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "51b74958378b4e46967f475a6441288d",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'verification-64f39520cd7fbf00',
'2026-12-30T06:16:20.960149+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "2aa64de9b532a96978068dad36afcf4e",
  "span_id": "64f39520cd7fbf00",
  "parent_id": "58bf525bdec832fb",
  "service": "s09",
  "operation": "fixture_request",
  "start_ns": 1798611380960062706,
  "end_ns": 1798611380960149069,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "51b74958378b4e46967f475a6441288d",
    "atlas.route": 1,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'verification-269bbaadde243486',
'2026-12-30T06:16:20.969721+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "540d307f411f1ca297a410b6ab9a10a5",
  "span_id": "269bbaadde243486",
  "parent_id": null,
  "service": "s10",
  "operation": "fixture_request",
  "start_ns": 1798611380963172816,
  "end_ns": 1798611380969720958,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "51b74958378b4e46967f475a6441288d",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'verification-b9484e0939f9327f',
'2026-12-30T06:16:20.969217+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "540d307f411f1ca297a410b6ab9a10a5",
  "span_id": "b9484e0939f9327f",
  "parent_id": "269bbaadde243486",
  "service": "s11",
  "operation": "fixture_request",
  "start_ns": 1798611380963904853,
  "end_ns": 1798611380969216833,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "51b74958378b4e46967f475a6441288d",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'verification-728d31afd7987905',
'2026-12-30T06:16:20.968585+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "540d307f411f1ca297a410b6ab9a10a5",
  "span_id": "728d31afd7987905",
  "parent_id": "b9484e0939f9327f",
  "service": "s12",
  "operation": "fixture_request",
  "start_ns": 1798611380964847605,
  "end_ns": 1798611380968585002,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "51b74958378b4e46967f475a6441288d",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'verification-28747d7631386dc3',
'2026-12-30T06:16:20.968121+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "540d307f411f1ca297a410b6ab9a10a5",
  "span_id": "28747d7631386dc3",
  "parent_id": "728d31afd7987905",
  "service": "s13",
  "operation": "fixture_request",
  "start_ns": 1798611380965919474,
  "end_ns": 1798611380968121153,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "51b74958378b4e46967f475a6441288d",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'verification-1e0e4e84b18512dd',
'2026-12-30T06:16:20.967612+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "540d307f411f1ca297a410b6ab9a10a5",
  "span_id": "1e0e4e84b18512dd",
  "parent_id": "28747d7631386dc3",
  "service": "s14",
  "operation": "fixture_request",
  "start_ns": 1798611380967520507,
  "end_ns": 1798611380967611579,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "51b74958378b4e46967f475a6441288d",
    "atlas.route": 2,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'verification-245cc6391bd1a17d',
'2026-12-30T06:16:20.977816+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "b6035d7321bde451a094b448e87b0bfd",
  "span_id": "245cc6391bd1a17d",
  "parent_id": null,
  "service": "s15",
  "operation": "fixture_request",
  "start_ns": 1798611380971095542,
  "end_ns": 1798611380977816357,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "51b74958378b4e46967f475a6441288d",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'verification-ab16b04c639cf6c1',
'2026-12-30T06:16:20.977164+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "b6035d7321bde451a094b448e87b0bfd",
  "span_id": "ab16b04c639cf6c1",
  "parent_id": "245cc6391bd1a17d",
  "service": "s16",
  "operation": "fixture_request",
  "start_ns": 1798611380972038755,
  "end_ns": 1798611380977164292,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "51b74958378b4e46967f475a6441288d",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'verification-c0870cb63c2da499',
'2026-12-30T06:16:20.976430+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "b6035d7321bde451a094b448e87b0bfd",
  "span_id": "c0870cb63c2da499",
  "parent_id": "ab16b04c639cf6c1",
  "service": "s17",
  "operation": "fixture_request",
  "start_ns": 1798611380973887744,
  "end_ns": 1798611380976429817,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "51b74958378b4e46967f475a6441288d",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'verification-521a4be247181bad',
'2026-12-30T06:16:20.975979+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "b6035d7321bde451a094b448e87b0bfd",
  "span_id": "521a4be247181bad",
  "parent_id": "c0870cb63c2da499",
  "service": "s18",
  "operation": "fixture_request",
  "start_ns": 1798611380974750794,
  "end_ns": 1798611380975978673,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "51b74958378b4e46967f475a6441288d",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.observations (tenant_id,incident_id,version,observation_id,published_at,kind,signal_group,asserted_class,details) VALUES (
'public-study',
'order-sensitive',
1,
'verification-f0ce99c58cab2f62',
'2026-12-30T06:16:20.975613+00:00',
'OTEL_SPAN',
'verification',
NULL,
'{
  "trace_id": "b6035d7321bde451a094b448e87b0bfd",
  "span_id": "f0ce99c58cab2f62",
  "parent_id": "521a4be247181bad",
  "service": "s19",
  "operation": "fixture_request",
  "start_ns": 1798611380975536379,
  "end_ns": 1798611380975613504,
  "status": "OK",
  "attributes": {
    "atlas.fixture_trial": "51b74958378b4e46967f475a6441288d",
    "atlas.route": 3,
    "http.response.status_code": 200
  }
}'::jsonb
);
INSERT INTO portfolio_v3_atlas.audit_outcomes (tenant_id,incident_id,version,run_id,as_of,engine_version,status,result,result_sha256) VALUES (
'public-study',
'order-sensitive',
1,
'local-observed',
'2026-12-30T06:16:20.977816+00:00',
'atlas-v3-local-1',
'REPEATED_ORDERED_SEQUENCE',
'{
  "scope": "Ordered local stateful fixture transitions only; no production actions. Finite distinct sequence registry.",
  "repeats": 3,
  "max_executions": 180,
  "one_minimal": [
    "s02",
    "s04",
    "s14"
  ],
  "order_sensitive": true,
  "leaf_substitution_comparison": {
    "substitutions": [
      "s02",
      "s14"
    ],
    "state": "FAILURE",
    "executions": 3,
    "substitution_count": 2,
    "note": "Order uses sorted observed leaves only; no actual production risk claim."
  },
  "status": "REPEATED_ORDERED_SEQUENCE",
  "ordered_sequence": [
    "s02",
    "s04",
    "s14"
  ],
  "reverse_sequence": [
    "s14",
    "s04",
    "s02"
  ],
  "reverse_state": "FAILURE",
  "strict_superset_sequence": [
    "s02",
    "s04",
    "s14",
    "s07"
  ],
  "strict_superset_state": "FAILURE",
  "baseline_reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
  "executions": 69,
  "baseline": {
    "repairs": [],
    "successes": 0,
    "repeats": 3,
    "success_rate": 0.0,
    "wilson95_descriptive": [
      0,
      0.561497
    ],
    "state": "FAILURE",
    "trials": [
      {
        "complete": true,
        "issues": [],
        "failed_routes": 2,
        "leaf_baseline": [
          "s02",
          "s14"
        ],
        "span_count": 18,
        "elapsed_ms": 29.286,
        "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
        "transition_count": 0,
        "trace_sha256": "5d0d7e72cada1d42050ca14c640604cb6d74456018a8ea94195d74dd7985682b"
      },
      {
        "complete": true,
        "issues": [],
        "failed_routes": 2,
        "leaf_baseline": [
          "s02",
          "s14"
        ],
        "span_count": 18,
        "elapsed_ms": 30.422,
        "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
        "transition_count": 0,
        "trace_sha256": "43bc2a1163d904ba2514c28571c3a1786fa7540ff386be59321d89b2db58a9de"
      },
      {
        "complete": true,
        "issues": [],
        "failed_routes": 2,
        "leaf_baseline": [
          "s02",
          "s14"
        ],
        "span_count": 18,
        "elapsed_ms": 30.09,
        "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
        "transition_count": 0,
        "trace_sha256": "b3af1106a24edbeb2111394323694b4b984664b5d6708c9f421439ef2698bfb9"
      }
    ]
  },
  "trial_groups": [
    {
      "repairs": [],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "state": "FAILURE",
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 29.286,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "5d0d7e72cada1d42050ca14c640604cb6d74456018a8ea94195d74dd7985682b"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 30.422,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "43bc2a1163d904ba2514c28571c3a1786fa7540ff386be59321d89b2db58a9de"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 30.09,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 0,
          "trace_sha256": "b3af1106a24edbeb2111394323694b4b984664b5d6708c9f421439ef2698bfb9"
        }
      ]
    },
    {
      "repairs": [
        "s02",
        "s14"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "state": "FAILURE",
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 28.884,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "55519c8eeb8013ec7766743dfdc29698b70c72d5f2803a92748cceac1e5622a6"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 32.817,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "08df4c665519f5ac40375b0d90cc12e5efd884271242a535921e5a154dbfd499"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 27.907,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "7fb35a10c469786e6d343d494526743d481288cd7e9c8d8714ed4ac02952ac12"
        }
      ]
    },
    {
      "repairs": [
        "s02"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "state": "FAILURE",
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 25.397,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 1,
          "trace_sha256": "ed45e78ac1ab8a99e8a2029698a3d792d6fba9bb62422353ec9d514a6ecaeca1"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 28.244,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 1,
          "trace_sha256": "2fa17c348541c01b4da6ef83faefff07dd00ae0ed32c41343941324d62ba3341"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 36.782,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 1,
          "trace_sha256": "81502e8e4cc54518fae0bf30dc61a07879dd9c0532224e95723b7df37f033718"
        }
      ]
    },
    {
      "repairs": [
        "s04"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "state": "FAILURE",
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 22.273,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 1,
          "trace_sha256": "dd564a1217c7233b00186a294dfb1e1bc40b871bba1e839928e9b78fc00d9102"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 20.309,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 1,
          "trace_sha256": "7143cc7bf2db5ec1c7db1986351f338f9c269d0c095ebf2149acc878af7df285"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 24.121,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 1,
          "trace_sha256": "f67eeb529038386192fe0ab67823a79895cf58078765a33efc153cc9a545e9d9"
        }
      ]
    },
    {
      "repairs": [
        "s07"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "state": "FAILURE",
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 25.138,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 1,
          "trace_sha256": "67ad8f485fc6c80c5ab0617e349bdc82ecd656dcc1d5fb13cbb0e63a9833b983"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 23.969,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 1,
          "trace_sha256": "ceb5a971ca77a20cc4d21c2ed1ae60e7bdc61ea66afa2dd4080867eb09540037"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 25.902,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 1,
          "trace_sha256": "01cb02e4c13d1c9c3d0c3074302f075a932bbeeb3b2cd20ca026e45177e45554"
        }
      ]
    },
    {
      "repairs": [
        "s14"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "state": "FAILURE",
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 25.709,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 1,
          "trace_sha256": "c82ee7bb2ec031f0aa6a512dd7f50fcfab247af8a5a12d4bd9a40d2d9c567bd2"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 31.316,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 1,
          "trace_sha256": "67e4f7682c2578f1849168d698788b1358948913c8ed81ce9520c692e974edbe"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 28.625,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 1,
          "trace_sha256": "a96f474b4eeb9b9fa1b60f6aa9c1c83d098e246ddce4dc6fb46d358085ff8b98"
        }
      ]
    },
    {
      "repairs": [
        "s02",
        "s04"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "state": "FAILURE",
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 46.386,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "10ac98f604b83a313d33f41cf647efaa08becbaa7a258ec41a60be26c41b22e9"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 26.621,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "ed883b05ab1eaca4a50d3a7ef18d6ff752d26390d7208ab7c107ad1956df85bb"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 1,
          "leaf_baseline": [
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 28.108,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "9e7339a5b4a8ad5a4cd62ee45747a003852fc8d6903ed84e0af8dcf914ade2ef"
        }
      ]
    },
    {
      "repairs": [
        "s02",
        "s07"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "state": "FAILURE",
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 28.822,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "3b296e3d7496019060827586bd8d3a491d82817cd86c48cbcc3d395ea9807d41"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 28.582,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "66aa56e233acc5a24b51ffbc4d25f3010320011b53e6179d47fb7b6a61f45a6d"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 34.928,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "15f57f86be9fd1f9db3a5f48c32344c7b18c89b4f4870921fa4e1afee7f80d0f"
        }
      ]
    },
    {
      "repairs": [
        "s02",
        "s14"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "state": "FAILURE",
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 39.874,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "d906e3eaf8846ba1d444c7da2da7de3412ed860e8568713f441c72338187704a"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 32.208,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "6249832a7fe541de0f330bc00e8001a9a525e44526504f61d4dbbf32744adc77"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 27.233,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "80c91b5a2534b9f7a821bee8dac093550bd9381f4b45185c5b1ee678f20e2129"
        }
      ]
    },
    {
      "repairs": [
        "s04",
        "s02"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "state": "FAILURE",
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 32.925,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "11ad7e14f0601084430f528dd9729d53506edc9231065525d542c6a3f2711b66"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 28.301,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "248dd9281f2d4f3d3b04b856f3ad5c05109839d53dfe53868b7482f78a3d7ab4"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 32.156,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "10f86364c2baf80ec27799c0a422ee0361ab5848b5747bdd35cf5b53798c94df"
        }
      ]
    },
    {
      "repairs": [
        "s04",
        "s07"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "state": "FAILURE",
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 27.976,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "635600b419e87cd08ccce1a484f837b52e11134f751f712b38872a86f8aaea4c"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 28.883,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "00ea2a47620c18cf0a2f1f658d5bf50e27b97a3645028b37a378e9a23f7739b4"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 34.52,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "7406ba415254627f355d66a41613484da5a40d3b1c5e9ecb192befc0a0c20278"
        }
      ]
    },
    {
      "repairs": [
        "s04",
        "s14"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "state": "FAILURE",
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 24.592,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "168c0ad2b84bcdd26d98fd284b9928219172311b092b8d00348b81cf151a7a89"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 32.308,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "0d47fe2d641bfe8e96af7c201913b0844b0967537516c9d75da4ad4919f9bee9"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 28.629,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "30cdeeb9fc813a5efee5beb89f45b10b237f181251b4a421078fa4ff59589d47"
        }
      ]
    },
    {
      "repairs": [
        "s07",
        "s02"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "state": "FAILURE",
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 33.556,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "a34a1c06f58479fad4e7e65d6e426959423a155a91df794d25da586ec4f6b8d7"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 34.474,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "fd392e2095c5bd689eb0d9b7da6cd94c01c1ea4c58ae2a0ce18f36a1e2cca656"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 28.605,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "bae3fd54da6e0878807c39541273e0ca820e231554f558585bb2a467b5de4b65"
        }
      ]
    },
    {
      "repairs": [
        "s07",
        "s04"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "state": "FAILURE",
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 23.287,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "21295560a6727f9df060f48254b71453b85615ce91b2a60bca91de9eac019541"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 26.105,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "76731d8c2fdd94bc8f216c9f4ea619cca50d77fa97e7b04b91733d14f94912d0"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 24.169,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "0d8c8a4ae1320052f205dc68e23fa53e61272415d91a9e3ad54e98ff6d65758b"
        }
      ]
    },
    {
      "repairs": [
        "s07",
        "s14"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "state": "FAILURE",
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 25.88,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "6a02ebfc503f094162ba79843cd5556313b9a443553bc90a0884bdf9d56e5dec"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 25.286,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "3613bd68a22044e6005a71b0fc79e88c82f686260d321d1a5496d7cddf517f9c"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 29.655,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "4d485ff381f5e7c3ec48c3400824f7bf72a2337d098d69da392c3a4efeed30df"
        }
      ]
    },
    {
      "repairs": [
        "s14",
        "s02"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "state": "FAILURE",
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 26.907,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "4609099f67627a445133ec6ff571e2c6dd9120cab0ce3a7940cbaafad20ad3b9"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 25.563,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "a4d67c92d6085def09a96657d63b6e3f0250d8c599d60525c3f82e425429b938"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 24.752,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "1f510807c5141ed5edcd46715994818f074b2b181a46420a718b971f42684682"
        }
      ]
    },
    {
      "repairs": [
        "s14",
        "s04"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "state": "FAILURE",
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 22.388,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "229c9348fbf853704cf515e1bb09670a6843ca22c02a361f0c83b5b96b9dddda"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 24.213,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "5d774859f7e5b4d41cf0587493bbcac44643aa273d410bc6dc93b7be11c62ddb"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 24.359,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "fef131393f6a71528cd8535482a5376f00f13c494242244f452eac87f51fcbfc"
        }
      ]
    },
    {
      "repairs": [
        "s14",
        "s07"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "state": "FAILURE",
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 23.489,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "0503d048a9fc1fbabc694fad67b175ff25f4d3ca62c546ee93a51a22fe488847"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 21.954,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "57e87f12785cfa390e1232f39db962a2bc1bc71e75ff91718192cca0072d1f9f"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s02",
            "s14"
          ],
          "span_count": 18,
          "elapsed_ms": 27.217,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 2,
          "trace_sha256": "c721ca26b865d18c7eaa74978c3c4057792a9f864b1ca17e8c9f5d03d1925d8a"
        }
      ]
    },
    {
      "repairs": [
        "s02",
        "s04",
        "s07"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "state": "FAILURE",
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 27.211,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 3,
          "trace_sha256": "9c44a3a07a733aa1aca93fba97c7b9920d1edcb3a4c90a050399b56c811ea798"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 24.87,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 3,
          "trace_sha256": "6105f12f3851d049fe92c2a2ecdaacbc62809c9f474aa059cd1d45b3033c3314"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 26.361,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 3,
          "trace_sha256": "f96906b9748c85602ef6199f49c30b6436d42e077668809f1212f5e96a7faa1e"
        }
      ]
    },
    {
      "repairs": [
        "s02",
        "s04",
        "s14"
      ],
      "successes": 3,
      "repeats": 3,
      "success_rate": 1.0,
      "wilson95_descriptive": [
        0.438503,
        1
      ],
      "state": "SUCCESS",
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 33.237,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 3,
          "trace_sha256": "d8d4bc6200bfcab7fd8135dfb3db536259c65df63792b6abb0a1ba4576a77158"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 34.307,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 3,
          "trace_sha256": "840ad411bae77c54e1edab8091ba508448e1698f4dd4604747bcc8d303dc0473"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 28.214,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 3,
          "trace_sha256": "e377132fb252079334ea013650a3c1d00a75927842f3ce212de52a36286ca7b2"
        }
      ]
    },
    {
      "repairs": [
        "s02",
        "s04",
        "s14"
      ],
      "successes": 3,
      "repeats": 3,
      "success_rate": 1.0,
      "wilson95_descriptive": [
        0.438503,
        1
      ],
      "state": "SUCCESS",
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 28.719,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 3,
          "trace_sha256": "2bca98ef1453aef32dc70a9976d6f89ae0dfff4b215c60e8b1dd09d704f734b9"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 41.185,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 3,
          "trace_sha256": "9c1f6c130ced0d9266daa77d11eaed04a8e0656204821c063baea6a409b51ee3"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 0,
          "leaf_baseline": [],
          "span_count": 20,
          "elapsed_ms": 26.335,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 3,
          "trace_sha256": "d85da7b481f8ca809c0a9b09ad811a032459bc08a2ff14ffa2eab03ab232a0b0"
        }
      ]
    },
    {
      "repairs": [
        "s14",
        "s04",
        "s02"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "state": "FAILURE",
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 26.813,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 3,
          "trace_sha256": "e2f5f6593a888a2bd3f865e7c4ffc1dc92cd2a5d7dc4a1a2fbcd766bc593626a"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 27.204,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 3,
          "trace_sha256": "597a973d372aec24a58a750f19e6859f20e042f5058b92aebef1c621fc76d392"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 24.231,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 3,
          "trace_sha256": "17d8a13661437857e1ab6d1a204e888c01c22930b5adfd9887459212badf864a"
        }
      ]
    },
    {
      "repairs": [
        "s02",
        "s04",
        "s14",
        "s07"
      ],
      "successes": 0,
      "repeats": 3,
      "success_rate": 0.0,
      "wilson95_descriptive": [
        0,
        0.561497
      ],
      "state": "FAILURE",
      "trials": [
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 26.097,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 4,
          "trace_sha256": "9036a2ac31fc07a0b101b51924b0ebb6d74f345616499923d29169231212a63a"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 28.255,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 4,
          "trace_sha256": "0a3291e886dbe21bfe88c3a61ed7ae3a8825043a163bc2390106f60d7232f665"
        },
        {
          "complete": true,
          "issues": [],
          "failed_routes": 2,
          "leaf_baseline": [
            "s04",
            "s14"
          ],
          "span_count": 20,
          "elapsed_ms": 26.093,
          "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "transition_count": 4,
          "trace_sha256": "2ec0a724b40387a51bd665a76522c7482f1d800cacd32753514c669ae03070f5"
        }
      ]
    }
  ],
  "ordering_scope": "Shortest distinct-action sequence in this four-transition registry after all shorter candidates failed, not a global recovery proof. Repeated actions and real systems not modeled.",
  "representative_packet_manifest": {
    "baseline": {
      "emitted_count": 18,
      "visible_count": 18,
      "outcomes": [
        {
          "route": "s00",
          "status": 503,
          "visited": [
            "s00",
            "s01",
            "s02"
          ]
        },
        {
          "route": "s05",
          "status": 200,
          "visited": [
            "s05",
            "s06",
            "s07",
            "s08",
            "s09"
          ]
        },
        {
          "route": "s10",
          "status": 503,
          "visited": [
            "s10",
            "s11",
            "s12",
            "s13",
            "s14"
          ]
        },
        {
          "route": "s15",
          "status": 200,
          "visited": [
            "s15",
            "s16",
            "s17",
            "s18",
            "s19"
          ]
        }
      ],
      "trial": "866829d968cf4e71a9a039604d3740e0",
      "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
      "final_state_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
      "transitions": []
    },
    "verification": {
      "emitted_count": 20,
      "visible_count": 20,
      "outcomes": [
        {
          "route": "s00",
          "status": 200,
          "visited": [
            "s00",
            "s01",
            "s02",
            "s03",
            "s04"
          ]
        },
        {
          "route": "s05",
          "status": 200,
          "visited": [
            "s05",
            "s06",
            "s07",
            "s08",
            "s09"
          ]
        },
        {
          "route": "s10",
          "status": 200,
          "visited": [
            "s10",
            "s11",
            "s12",
            "s13",
            "s14"
          ]
        },
        {
          "route": "s15",
          "status": 200,
          "visited": [
            "s15",
            "s16",
            "s17",
            "s18",
            "s19"
          ]
        }
      ],
      "trial": "51b74958378b4e46967f475a6441288d",
      "reset_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
      "final_state_sha256": "4ce6e542f8a0769ac420d76cb44638f7b09c8663e2cf167a72607d1a1e6decf1",
      "transitions": [
        {
          "service": "s02",
          "before_sha256": "a91bfd76d9aeabc64eb087b41594b1d691a6974010559092f6d2f8608bb42651",
          "after_sha256": "698071b3f24e2d5c9e2e710fb9b4faec7612d90f4a6a4293b46a844cb98c2aa3",
          "revision": 1
        },
        {
          "service": "s04",
          "before_sha256": "698071b3f24e2d5c9e2e710fb9b4faec7612d90f4a6a4293b46a844cb98c2aa3",
          "after_sha256": "2c894b758b67784636ca1bf982bbf7e498fe73f5c1b265906b6092494bc84ad0",
          "revision": 2
        },
        {
          "service": "s14",
          "before_sha256": "2c894b758b67784636ca1bf982bbf7e498fe73f5c1b265906b6092494bc84ad0",
          "after_sha256": "4ce6e542f8a0769ac420d76cb44638f7b09c8663e2cf167a72607d1a1e6decf1",
          "revision": 3
        }
      ]
    }
  }
}'::jsonb,
'790f007c4debd69acf5288a1567d178a0ad6f02c816284b3fbf7a688e487b1cc'
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'order-sensitive',
1,
'local-observed',
's02',
'OBSERVED_LEAF',
'[
  "baseline repeated traces"
]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'order-sensitive',
1,
'local-observed',
's14',
'OBSERVED_LEAF',
'[
  "baseline repeated traces"
]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'order-sensitive',
1,
'local-observed',
's02',
'REPEATED_INTERVENTION_MEMBER',
'[
  "fresh full replay and each member removal"
]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'order-sensitive',
1,
'local-observed',
's04',
'REPEATED_INTERVENTION_MEMBER',
'[
  "fresh full replay and each member removal"
]'::jsonb
);
INSERT INTO portfolio_v3_atlas.evaluated_hypotheses (tenant_id,incident_id,version,run_id,hypothesis_id,disposition,witnesses) VALUES (
'public-study',
'order-sensitive',
1,
'local-observed',
's14',
'REPEATED_INTERVENTION_MEMBER',
'[
  "fresh full replay and each member removal"
]'::jsonb
);
COMMIT;
