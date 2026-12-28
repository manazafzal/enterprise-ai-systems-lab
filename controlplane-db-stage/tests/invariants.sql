-- All identifiers fictional. This test fixture's superuser sets auth context before role switch.
SET ROLE controlplane_owner;
INSERT INTO controlplane.tenants VALUES ('00000000-0000-0000-0000-000000000001','tenant A'),('00000000-0000-0000-0000-000000000002','tenant B');
SELECT controlplane.set_member('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000001','operator',true);
SELECT controlplane.set_member('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000002','reviewer',true);
SELECT controlplane.set_member('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000003','reviewer',true);
SELECT controlplane.set_member('00000000-0000-0000-0000-000000000002','10000000-0000-0000-0000-000000000004','operator',true);
SELECT controlplane.promote_policy('00000000-0000-0000-0000-000000000001',1,10000,2);
SELECT controlplane.promote_policy('00000000-0000-0000-0000-000000000002',1,10000,1);
RESET ROLE;
SET test.verified_subject='10000000-0000-0000-0000-000000000001';
SET ROLE authenticated;
DO $$ BEGIN
 IF (SELECT count(*) FROM controlplane.tenants)<>1 THEN RAISE EXCEPTION 'tenant RLS broken'; END IF;
 IF (SELECT count(*) FROM controlplane.policies)<>1 THEN RAISE EXCEPTION 'policy RLS broken'; END IF;
 BEGIN PERFORM controlplane.issue('00000000-0000-0000-0000-000000000002','20000000-0000-0000-0000-000000000001',100,'local:sandbox:credit'); RAISE EXCEPTION 'cross-tenant allowed'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 BEGIN PERFORM controlplane.issue('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001',10001,'local:sandbox:credit'); RAISE EXCEPTION 'limit accepted'; EXCEPTION WHEN invalid_parameter_value THEN NULL; END;
 BEGIN PERFORM controlplane.issue('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001',100,'external:payment'); RAISE EXCEPTION 'egress accepted'; EXCEPTION WHEN invalid_parameter_value THEN NULL; END;
 RAISE NOTICE 'PASS 01 tenant and policy isolation, cross-tenant issue, bound amount and destination';
END $$;
SELECT id FROM controlplane.issue('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001',100,'local:sandbox:credit');
SELECT id FROM controlplane.issue('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000002',200,'local:sandbox:credit');
DO $$ DECLARE z controlplane.intents; BEGIN
 SELECT * INTO z FROM controlplane.intents WHERE nonce='20000000-0000-0000-0000-000000000001';
 BEGIN PERFORM controlplane.issue(z.tenant,z.nonce,z.amount_cents,z.destination); RAISE EXCEPTION 'duplicate nonce'; EXCEPTION WHEN unique_violation THEN NULL; END;
 BEGIN PERFORM controlplane.approve(z.tenant,z.id,z.digest); RAISE EXCEPTION 'self approval'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 BEGIN PERFORM controlplane.execute_mock(z.tenant,z.id,z.digest,'30000000-0000-0000-0000-000000000001'); RAISE EXCEPTION 'no quorum allowed'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 BEGIN UPDATE controlplane.intents SET amount_cents=1; RAISE EXCEPTION 'mutable intent'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 BEGIN TRUNCATE controlplane.receipts; RAISE EXCEPTION 'truncation allowed'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 BEGIN SELECT * INTO z FROM controlplane.members; RAISE EXCEPTION 'membership data visible'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 RAISE NOTICE 'PASS 02 nonce uniqueness, self approval, quorum, table writes and membership denied';
END $$;
RESET ROLE;
SET test.verified_subject='10000000-0000-0000-0000-000000000002';
SET ROLE authenticated;
DO $$ DECLARE z controlplane.intents; BEGIN
 SELECT * INTO z FROM controlplane.intents WHERE nonce='20000000-0000-0000-0000-000000000001';
 BEGIN PERFORM controlplane.approve(z.tenant,z.id,pg_catalog.decode(repeat('ff',32),'hex')); RAISE EXCEPTION 'wrong digest'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 PERFORM controlplane.approve(z.tenant,z.id,z.digest);
 BEGIN PERFORM controlplane.approve(z.tenant,z.id,z.digest); RAISE EXCEPTION 'duplicate reviewer'; EXCEPTION WHEN unique_violation THEN NULL; END;
 RAISE NOTICE 'PASS 03 exact approval digest and distinct reviewer';
END $$;
RESET ROLE;
SET test.verified_subject='10000000-0000-0000-0000-000000000003';
SET ROLE authenticated;
DO $$ DECLARE z controlplane.intents; BEGIN
 SELECT * INTO z FROM controlplane.intents WHERE nonce='20000000-0000-0000-0000-000000000001';
 PERFORM controlplane.approve(z.tenant,z.id,z.digest);
END $$;
RESET ROLE;
SET test.verified_subject='10000000-0000-0000-0000-000000000001';
SET ROLE authenticated;
DO $$ DECLARE z controlplane.intents; z2 controlplane.intents; r controlplane.receipts; r2 controlplane.receipts; BEGIN
 SELECT * INTO z FROM controlplane.intents WHERE nonce='20000000-0000-0000-0000-000000000001';
 SELECT * INTO z2 FROM controlplane.intents WHERE nonce='20000000-0000-0000-0000-000000000002';
 -- Fault after all inserts in enclosing transaction: rollback all three records atomically.
 BEGIN PERFORM controlplane.execute_mock(z.tenant,z.id,z.digest,'30000000-0000-0000-0000-000000000001'); RAISE EXCEPTION 'injected rollback' USING ERRCODE='P0002'; EXCEPTION WHEN no_data_found THEN NULL; END;
 IF EXISTS(SELECT 1 FROM controlplane.effects) OR EXISTS(SELECT 1 FROM controlplane.receipts) OR EXISTS(SELECT 1 FROM controlplane.replays) THEN RAISE EXCEPTION 'partial commit'; END IF;
 r:=controlplane.execute_mock(z.tenant,z.id,z.digest,'30000000-0000-0000-0000-000000000001');
 r2:=controlplane.execute_mock(z.tenant,z.id,z.digest,'30000000-0000-0000-0000-000000000001');
 IF r IS DISTINCT FROM r2 OR (SELECT count(*) FROM controlplane.effects)<>1 OR (SELECT count(*) FROM controlplane.receipts)<>1 OR (SELECT count(*) FROM controlplane.replays)<>1 THEN RAISE EXCEPTION 'idempotency failed'; END IF;
 BEGIN PERFORM controlplane.execute_mock(z.tenant,z.id,z.digest,'30000000-0000-0000-0000-000000000002'); RAISE EXCEPTION 'duplicate effect'; EXCEPTION WHEN unique_violation THEN NULL; END;
 BEGIN PERFORM controlplane.execute_mock(z2.tenant,z2.id,z2.digest,'30000000-0000-0000-0000-000000000001'); RAISE EXCEPTION 'idempotency key collision'; EXCEPTION WHEN unique_violation THEN NULL; END;
 BEGIN PERFORM controlplane.execute_mock(z.tenant,z.id,decode(repeat('ff',32),'hex'),'30000000-0000-0000-0000-000000000001'); RAISE EXCEPTION 'mutated digest replay'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 RAISE NOTICE 'PASS 04 atomic rollback, one logical effect, identical replay, changed key/digest conflict';
END $$;
RESET ROLE;
SET ROLE controlplane_owner;
DO $$ BEGIN
 BEGIN UPDATE controlplane.receipts SET amount_cents=1; RAISE EXCEPTION 'owner modified receipt'; EXCEPTION WHEN object_not_in_prerequisite_state THEN NULL; END;
 BEGIN DELETE FROM controlplane.effects; RAISE EXCEPTION 'owner deleted effect'; EXCEPTION WHEN object_not_in_prerequisite_state THEN NULL; END;
 BEGIN TRUNCATE controlplane.replays; RAISE EXCEPTION 'owner truncated replay'; EXCEPTION WHEN object_not_in_prerequisite_state THEN NULL; END;
 RAISE NOTICE 'PASS 05 append-only owner trigger versus ordinary DML';
END $$;
SELECT controlplane.set_member('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000002','reviewer',false);
RESET ROLE;
SET test.verified_subject='10000000-0000-0000-0000-000000000002';
SET ROLE authenticated;
DO $$ BEGIN
 IF EXISTS(SELECT 1 FROM controlplane.receipts) OR EXISTS(SELECT 1 FROM controlplane.intents) THEN RAISE EXCEPTION 'revoked read allowed'; END IF;
 RAISE NOTICE 'PASS 06 revoked membership denies existing data';
END $$;
RESET ROLE;
SET test.verified_subject='10000000-0000-0000-0000-000000000004';
SET ROLE authenticated;
DO $$ BEGIN
 IF EXISTS(SELECT 1 FROM controlplane.receipts) OR EXISTS(SELECT 1 FROM controlplane.intents) OR EXISTS(SELECT 1 FROM controlplane.effects) OR EXISTS(SELECT 1 FROM controlplane.approvals) OR EXISTS(SELECT 1 FROM controlplane.replays) THEN RAISE EXCEPTION 'cross tenant leak'; END IF;
 RAISE NOTICE 'PASS 07 foreign tenant cannot read intent, approval, effect, receipt or replay';
END $$;
RESET ROLE;
SET ROLE anon;
DO $$ BEGIN
 BEGIN PERFORM 1 FROM controlplane.tenants; RAISE EXCEPTION 'anon read'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 RAISE NOTICE 'PASS 08 anon denied';
END $$;
RESET ROLE;
-- Verify current policy and reviewer epoch at execution, not merely at authorisation.
SET test.verified_subject='10000000-0000-0000-0000-000000000002';
SET ROLE controlplane_owner;
SELECT controlplane.set_member('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000002','reviewer',true);
RESET ROLE;
SET ROLE authenticated;
DO $$ DECLARE z controlplane.intents; BEGIN
 SELECT * INTO z FROM controlplane.intents WHERE nonce='20000000-0000-0000-0000-000000000002';
 PERFORM controlplane.approve(z.tenant,z.id,z.digest);
END $$;
RESET ROLE;
SET test.verified_subject='10000000-0000-0000-0000-000000000003';
SET ROLE authenticated;
DO $$ DECLARE z controlplane.intents; BEGIN
 SELECT * INTO z FROM controlplane.intents WHERE nonce='20000000-0000-0000-0000-000000000002';
 PERFORM controlplane.approve(z.tenant,z.id,z.digest);
END $$;
RESET ROLE;
SET ROLE controlplane_owner;
SELECT controlplane.set_member('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000002','reviewer',false);
SELECT controlplane.set_member('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000002','reviewer',true);
RESET ROLE;
SET test.verified_subject='10000000-0000-0000-0000-000000000001';
SET ROLE authenticated;
DO $$ DECLARE z controlplane.intents; BEGIN
 SELECT * INTO z FROM controlplane.intents WHERE nonce='20000000-0000-0000-0000-000000000002';
 BEGIN PERFORM controlplane.execute_mock(z.tenant,z.id,z.digest,'30000000-0000-0000-0000-000000000003'); RAISE EXCEPTION 'stale reviewer approval accepted'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 RAISE NOTICE 'PASS 09 reviewer epoch invalidates stale approval after reactivation';
END $$;
RESET ROLE;
SET ROLE controlplane_owner;
SELECT controlplane.promote_policy('00000000-0000-0000-0000-000000000001',2,10000,1);
DO $$ BEGIN
 BEGIN PERFORM controlplane.promote_policy('00000000-0000-0000-0000-000000000001',1,10000,1); RAISE EXCEPTION 'policy rollback accepted'; EXCEPTION WHEN invalid_parameter_value THEN NULL; END;
END $$;
RESET ROLE;
SET ROLE authenticated;
DO $$ DECLARE z controlplane.intents; BEGIN
 SELECT * INTO z FROM controlplane.intents WHERE nonce='20000000-0000-0000-0000-000000000002';
 BEGIN PERFORM controlplane.execute_mock(z.tenant,z.id,z.digest,'30000000-0000-0000-0000-000000000003'); RAISE EXCEPTION 'stale policy allowed'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 RAISE NOTICE 'PASS 10 policy promotion invalidates outstanding intent';
END $$;
SELECT id FROM controlplane.issue('00000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000003',300,'local:sandbox:credit');
RESET ROLE;
SET test.verified_subject='10000000-0000-0000-0000-000000000003';
SET ROLE authenticated;
DO $$ DECLARE z controlplane.intents; BEGIN
 SELECT * INTO z FROM controlplane.intents WHERE nonce='20000000-0000-0000-0000-000000000003';
 PERFORM controlplane.approve(z.tenant,z.id,z.digest);
END $$;
RESET ROLE;
SET test.verified_subject='10000000-0000-0000-0000-000000000001';
SET app.current_tenant_id='00000000-0000-0000-0000-000000000002';
SET ROLE authenticated;
DO $$ DECLARE z controlplane.intents; r controlplane.receipts; BEGIN
 SELECT * INTO z FROM controlplane.intents WHERE nonce='20000000-0000-0000-0000-000000000003';
 r:=controlplane.execute_mock(z.tenant,z.id,z.digest,'30000000-0000-0000-0000-000000000003');
 IF r.seq<>2 OR r.prev_hash IS DISTINCT FROM (SELECT receipt_hash FROM controlplane.receipts WHERE seq=1) THEN RAISE EXCEPTION 'broken chain'; END IF;
 IF EXISTS(SELECT 1 FROM controlplane.tenants WHERE id='00000000-0000-0000-0000-000000000002') THEN RAISE EXCEPTION 'tenant GUC spoof accepted'; END IF;
 RAISE NOTICE 'PASS 11 chain sequence and predecessor digest; caller tenant GUC ignored';
END $$;
RESET ROLE;
