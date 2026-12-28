BEGIN;
SET LOCAL ROLE controlplane_owner;
INSERT INTO controlplane.tenants VALUES ('00000000-0000-0000-0000-000000000001','fixture A'),('00000000-0000-0000-0000-000000000002','fixture B');
SELECT controlplane.set_member('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000001','operator',true);
SELECT controlplane.set_member('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000002','reviewer',true);
SELECT controlplane.set_member('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000003','reviewer',true);
SELECT controlplane.set_member('00000000-0000-0000-0000-000000000002','10000000-0000-0000-0000-000000000004','operator',true);
SELECT controlplane.promote_policy('00000000-0000-0000-0000-000000000001',1,10000,2);
SELECT controlplane.promote_policy('00000000-0000-0000-0000-000000000002',1,10000,1);
RESET ROLE;
SELECT set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000001',true); SELECT set_config('request.jwt.claims','{"sub":"10000000-0000-0000-0000-000000000001","role":"authenticated"}',true);
SET LOCAL ROLE authenticated;
DO $$ BEGIN
 IF (SELECT count(*) FROM controlplane.tenants)<>1 OR (SELECT count(*) FROM controlplane.members)<>1 THEN RAISE EXCEPTION 'tenant/member leak'; END IF;
 BEGIN PERFORM public.agentproof_issue('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001',100,'local:sandbox:credit'); RAISE EXCEPTION 'private issue callable'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 BEGIN PERFORM public.agentproof_approve('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000002','20000000-0000-0000-0000-000000000001',decode(repeat('ff',32),'hex')); RAISE EXCEPTION 'private approval callable'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 BEGIN PERFORM public.agentproof_execute('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001',decode(repeat('ff',32),'hex'),'30000000-0000-0000-0000-000000000001'); RAISE EXCEPTION 'private execution callable'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 BEGIN INSERT INTO controlplane.members VALUES('00000000-0000-0000-0000-000000000002','10000000-0000-0000-0000-000000000001','operator',true,1); RAISE EXCEPTION 'self provision'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 RAISE NOTICE 'PASS 1 authenticated RLS / private RPC denied';
END $$;
RESET ROLE;
SET LOCAL ROLE anon;
DO $$ BEGIN
 BEGIN PERFORM public.agentproof_issue('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001',100,'local:sandbox:credit'); RAISE EXCEPTION 'anon write'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 BEGIN PERFORM 1 FROM controlplane.tenants; RAISE EXCEPTION 'anon read'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 RAISE NOTICE 'PASS 2 anon denied';
END $$;
RESET ROLE;
SET LOCAL ROLE service_role;
DO $$ BEGIN
 BEGIN PERFORM public.agentproof_issue('00000000-0000-0000-0000-000000000002','10000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001',100,'local:sandbox:credit'); RAISE EXCEPTION 'cross tenant allowed'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 BEGIN PERFORM 1 FROM controlplane.members; RAISE EXCEPTION 'service direct table access'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 BEGIN PERFORM public.agentproof_issue('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001',100,'external:payment'); RAISE EXCEPTION 'egress'; EXCEPTION WHEN invalid_parameter_value THEN NULL; END;
 RAISE NOTICE 'PASS 3 service-only private RPC; cross tenant and egress denied';
END $$;
-- The issuer result returns exact typed digest; read that value under admin for controlled harness only.
SELECT id FROM public.agentproof_issue('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000001','20000000-0000-0000-0000-000000000001',100,'local:sandbox:credit');
RESET ROLE;
DO $$ DECLARE z controlplane.intents; BEGIN
 SELECT * INTO z FROM controlplane.intents WHERE nonce='20000000-0000-0000-0000-000000000001';
 SET LOCAL ROLE service_role;
 IF (public.agentproof_intent(z.tenant,'10000000-0000-0000-0000-000000000001',z.id)).digest <> z.digest THEN RAISE EXCEPTION 'intent binding mismatch'; END IF;
 BEGIN PERFORM public.agentproof_intent(z.tenant,'10000000-0000-0000-0000-000000000004',z.id); RAISE EXCEPTION 'foreign lookup'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 BEGIN PERFORM public.agentproof_approve(z.tenant,'10000000-0000-0000-0000-000000000001',z.id,z.digest); RAISE EXCEPTION 'self approval'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 BEGIN PERFORM public.agentproof_execute(z.tenant,'10000000-0000-0000-0000-000000000001',z.id,z.digest,'30000000-0000-0000-0000-000000000001'); RAISE EXCEPTION 'quorum missing'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 BEGIN PERFORM public.agentproof_approve(z.tenant,'10000000-0000-0000-0000-000000000002',z.id,decode(repeat('ff',32),'hex')); RAISE EXCEPTION 'wrong digest'; EXCEPTION WHEN insufficient_privilege THEN NULL; END;
 PERFORM public.agentproof_approve(z.tenant,'10000000-0000-0000-0000-000000000002',z.id,z.digest);
 PERFORM public.agentproof_approve(z.tenant,'10000000-0000-0000-0000-000000000003',z.id,z.digest);
 BEGIN PERFORM public.agentproof_approve(z.tenant,'10000000-0000-0000-0000-000000000003',z.id,z.digest); RAISE EXCEPTION 'duplicate reviewer'; EXCEPTION WHEN unique_violation THEN NULL; END;
 RESET ROLE;
 RAISE NOTICE 'PASS 4 exact approvals and quorum';
END $$;
DO $$ DECLARE z controlplane.intents; r controlplane.receipts; r2 controlplane.receipts; BEGIN
 SELECT * INTO z FROM controlplane.intents WHERE nonce='20000000-0000-0000-0000-000000000001';
 SET LOCAL ROLE service_role;
 BEGIN PERFORM public.agentproof_execute(z.tenant,'10000000-0000-0000-0000-000000000001',z.id,z.digest,'30000000-0000-0000-0000-000000000001'); RAISE EXCEPTION 'fault' USING ERRCODE='P0002'; EXCEPTION WHEN no_data_found THEN NULL; END;
 RESET ROLE;
 IF EXISTS(SELECT 1 FROM controlplane.effects) OR EXISTS(SELECT 1 FROM controlplane.receipts) OR EXISTS(SELECT 1 FROM controlplane.replays) THEN RAISE EXCEPTION 'partial commit'; END IF;
 SET LOCAL ROLE service_role;
 r:=public.agentproof_execute(z.tenant,'10000000-0000-0000-0000-000000000001',z.id,z.digest,'30000000-0000-0000-0000-000000000001');
 r2:=public.agentproof_execute(z.tenant,'10000000-0000-0000-0000-000000000001',z.id,z.digest,'30000000-0000-0000-0000-000000000001');
 IF r IS DISTINCT FROM r2 THEN RAISE EXCEPTION 'replay changed'; END IF;
 BEGIN PERFORM public.agentproof_execute(z.tenant,'10000000-0000-0000-0000-000000000001',z.id,z.digest,'30000000-0000-0000-0000-000000000002'); RAISE EXCEPTION 'repeated effect'; EXCEPTION WHEN unique_violation THEN NULL; END;
 RESET ROLE;
 IF (SELECT count(*) FROM controlplane.effects)<>1 OR (SELECT count(*) FROM controlplane.receipts)<>1 OR (SELECT count(*) FROM controlplane.replays)<>1 THEN RAISE EXCEPTION 'atomic failed'; END IF;
 RAISE NOTICE 'PASS 5 rollback and exact idempotency';
END $$;
SET LOCAL ROLE controlplane_owner;
DO $$ BEGIN
 BEGIN UPDATE controlplane.receipts SET amount_cents=1; RAISE EXCEPTION 'mutable receipt'; EXCEPTION WHEN object_not_in_prerequisite_state THEN NULL; END;
 BEGIN DELETE FROM controlplane.effects; RAISE EXCEPTION 'deletable effect'; EXCEPTION WHEN object_not_in_prerequisite_state THEN NULL; END;
 BEGIN TRUNCATE controlplane.replays; RAISE EXCEPTION 'truncation'; EXCEPTION WHEN object_not_in_prerequisite_state THEN NULL; END;
 RAISE NOTICE 'PASS 6 owner ordinary DML immutable';
END $$;
SELECT controlplane.set_member('00000000-0000-0000-0000-000000000001','10000000-0000-0000-0000-000000000001','operator',false);
RESET ROLE;
SELECT set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000001',true); SELECT set_config('request.jwt.claims','{"sub":"10000000-0000-0000-0000-000000000001","role":"authenticated"}',true);
SET LOCAL ROLE authenticated;
DO $$ BEGIN
 IF EXISTS(SELECT 1 FROM controlplane.receipts) OR EXISTS(SELECT 1 FROM controlplane.intents) THEN RAISE EXCEPTION 'revoked read'; END IF;
 RAISE NOTICE 'PASS 7 revocation hides data';
END $$;
RESET ROLE;
SELECT set_config('request.jwt.claim.sub','10000000-0000-0000-0000-000000000004',true); SELECT set_config('request.jwt.claims','{"sub":"10000000-0000-0000-0000-000000000004","role":"authenticated"}',true);
SET LOCAL ROLE authenticated;
DO $$ BEGIN
 IF EXISTS(SELECT 1 FROM controlplane.receipts) OR EXISTS(SELECT 1 FROM controlplane.intents) OR EXISTS(SELECT 1 FROM controlplane.effects) OR EXISTS(SELECT 1 FROM controlplane.approvals) OR EXISTS(SELECT 1 FROM controlplane.replays) THEN RAISE EXCEPTION 'other tenant read'; END IF;
 RAISE NOTICE 'PASS 8 foreign tenant cannot read effects';
END $$;
RESET ROLE;
SELECT '8 invariant groups passed; transaction rolled back' AS result;
ROLLBACK;
