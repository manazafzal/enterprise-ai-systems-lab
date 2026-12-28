BEGIN;
SET LOCAL ROLE controlplane_owner;
-- Read exact intent for JCS binding, only via trusted service. Reject unactive membership and unrelated requester.
CREATE FUNCTION controlplane.agentproof_intent(t uuid,subject0 uuid,i uuid) RETURNS controlplane.intents
 LANGUAGE plpgsql SECURITY DEFINER SET search_path='' AS $$
 DECLARE z controlplane.intents; m controlplane.members;
 BEGIN
 SELECT * INTO m FROM controlplane.members WHERE tenant=t AND subject=subject0 AND active;
 IF NOT FOUND THEN RAISE EXCEPTION 'not authorized' USING ERRCODE='42501'; END IF;
 SELECT * INTO z FROM controlplane.intents WHERE tenant=t AND id=i;
 IF NOT FOUND OR (m.role='operator' AND z.actor<>subject0) THEN RAISE EXCEPTION 'not authorized' USING ERRCODE='42501'; END IF;
 RETURN z;
 END $$;
GRANT EXECUTE ON FUNCTION controlplane.agentproof_intent(uuid,uuid,uuid) TO service_role;
RESET ROLE;
-- PostgREST public bridge (not public authorization). SECURITY INVOKER no privilege elevation.
CREATE FUNCTION public.agentproof_issue(t uuid,subject0 uuid,n uuid,a bigint,d text) RETURNS controlplane.intents
 LANGUAGE sql SECURITY INVOKER SET search_path='' AS $$
 SELECT controlplane.issue(t,subject0,n,a,d) $$;
CREATE FUNCTION public.agentproof_intent(t uuid,subject0 uuid,i uuid) RETURNS controlplane.intents
 LANGUAGE sql SECURITY INVOKER SET search_path='' AS $$
 SELECT controlplane.agentproof_intent(t,subject0,i) $$;
CREATE FUNCTION public.agentproof_approve(t uuid,subject0 uuid,i uuid,h bytea) RETURNS void
 LANGUAGE sql SECURITY INVOKER SET search_path='' AS $$
 SELECT controlplane.approve(t,subject0,i,h) $$;
CREATE FUNCTION public.agentproof_execute(t uuid,subject0 uuid,i uuid,h bytea,k uuid) RETURNS controlplane.receipts
 LANGUAGE sql SECURITY INVOKER SET search_path='' AS $$
 SELECT controlplane.execute_mock(t,subject0,i,h,k) $$;
REVOKE ALL ON FUNCTION public.agentproof_issue(uuid,uuid,uuid,bigint,text),public.agentproof_intent(uuid,uuid,uuid),public.agentproof_approve(uuid,uuid,uuid,bytea),public.agentproof_execute(uuid,uuid,uuid,bytea,uuid) FROM PUBLIC,anon,authenticated;
GRANT EXECUTE ON FUNCTION public.agentproof_issue(uuid,uuid,uuid,bigint,text),public.agentproof_intent(uuid,uuid,uuid),public.agentproof_approve(uuid,uuid,uuid,bytea),public.agentproof_execute(uuid,uuid,uuid,bytea,uuid) TO service_role;
COMMIT;
