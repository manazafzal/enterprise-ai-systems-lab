-- DESIGN ONLY, not applied. Review with tenant identity mapping before release.
BEGIN;
CREATE TABLE datachronos.correction_plan (
 tenant_id uuid NOT NULL, plan_id uuid NOT NULL, parent_snapshot bigint NOT NULL,
 plan_sha256 text NOT NULL CHECK(plan_sha256 ~ '^[a-f0-9]{64}$'),
 manifest jsonb NOT NULL, chosen_strategy text NOT NULL CHECK(chosen_strategy IN ('incremental','full')),
 review_state text NOT NULL CHECK(review_state IN ('prepared','approved','expired','consumed','blocked')),
 reviewer_subject text, approved_at timestamptz, expires_at timestamptz NOT NULL,
 rollback_parent bigint NOT NULL, PRIMARY KEY(tenant_id,plan_id),
 FOREIGN KEY(tenant_id,parent_snapshot) REFERENCES datachronos.snapshot(tenant_id,id),
 FOREIGN KEY(tenant_id,rollback_parent) REFERENCES datachronos.snapshot(tenant_id,id),
 CHECK(rollback_parent=parent_snapshot),
 CHECK(review_state NOT IN ('approved','consumed') OR (reviewer_subject IS NOT NULL AND approved_at IS NOT NULL))
);
ALTER TABLE datachronos.correction_plan ENABLE ROW LEVEL SECURITY;
ALTER TABLE datachronos.correction_plan FORCE ROW LEVEL SECURITY;
-- No grants or policies. Production must bind reviewer identity from verified auth,
-- not accept browser acknowledgement as authority. Atomically consume approval in
-- serializable per-tenant write transaction with parent/head check.
ROLLBACK;
