-- Additive isolated study. All source data are public or labelled synthetic.
CREATE SCHEMA portfolio_v3_chronos;
REVOKE ALL ON SCHEMA portfolio_v3_chronos FROM PUBLIC;
CREATE TABLE portfolio_v3_chronos.manifest(singleton boolean PRIMARY KEY CHECK(singleton),data jsonb NOT NULL);
CREATE TABLE portfolio_v3_chronos.source_row(
 event_id text PRIMARY KEY,source_ordinal integer NOT NULL UNIQUE CHECK(source_ordinal>=2),
 effective_on date NOT NULL,account text NOT NULL,expense_type text NOT NULL,
 amount_pence bigint NOT NULL CHECK(amount_pence BETWEEN -1000000000000 AND 1000000000000)
);
CREATE TABLE portfolio_v3_chronos.batch(
 version bigint PRIMARY KEY,request_key text UNIQUE NOT NULL,request_hash text NOT NULL,
 kind text NOT NULL CHECK(kind IN ('PUBLIC_SOURCE_BASELINE','SYNTHETIC_CORRECTION')),
 recorded_at timestamptz NOT NULL UNIQUE
);
CREATE TABLE portfolio_v3_chronos.head(singleton boolean PRIMARY KEY CHECK(singleton),version bigint NOT NULL REFERENCES portfolio_v3_chronos.batch);
CREATE TABLE portfolio_v3_chronos.revision(
 event_id text NOT NULL,version bigint NOT NULL REFERENCES portfolio_v3_chronos.batch,
 supersedes_version bigint,
 source_ordinal integer REFERENCES portfolio_v3_chronos.source_row(source_ordinal),
 effective_on date,account text,amount_pence bigint,tombstone boolean NOT NULL,
 PRIMARY KEY(event_id,version),
 FOREIGN KEY(event_id,supersedes_version) REFERENCES portfolio_v3_chronos.revision(event_id,version),
 CHECK(supersedes_version IS NULL OR supersedes_version<version),
 CHECK((tombstone AND effective_on IS NULL AND account IS NULL AND amount_pence IS NULL) OR
       (NOT tombstone AND effective_on IS NOT NULL AND account IS NOT NULL AND amount_pence IS NOT NULL AND amount_pence BETWEEN -1000000000000 AND 1000000000000))
);
CREATE INDEX chronos_revision_history ON portfolio_v3_chronos.revision(event_id,version DESC);
CREATE TABLE portfolio_v3_chronos.daily_balance(
 account text NOT NULL,effective_on date NOT NULL,event_count integer NOT NULL CHECK(event_count>=0),
 amount_pence bigint NOT NULL,PRIMARY KEY(account,effective_on)
);
CREATE TABLE portfolio_v3_chronos.account_digest(
 version bigint NOT NULL REFERENCES portfolio_v3_chronos.batch,account text NOT NULL,digest text NOT NULL,PRIMARY KEY(version,account)
);
CREATE TABLE portfolio_v3_chronos.audit(
 version bigint NOT NULL REFERENCES portfolio_v3_chronos.batch,checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 mismatched_keys bigint NOT NULL,incorrect_digests bigint NOT NULL,result text NOT NULL CHECK(result IN ('PASS','FAIL')),
 PRIMARY KEY(version,checked_at)
);
-- Audit history cannot be rewritten through the runtime API. This trigger also prevents accidental owner-level row mutation.
CREATE FUNCTION portfolio_v3_chronos.immutable() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN RAISE EXCEPTION 'immutable ledger row'; END $$;
CREATE TRIGGER source_immutable BEFORE UPDATE OR DELETE ON portfolio_v3_chronos.source_row FOR EACH ROW EXECUTE FUNCTION portfolio_v3_chronos.immutable();
CREATE TRIGGER revision_immutable BEFORE UPDATE OR DELETE ON portfolio_v3_chronos.revision FOR EACH ROW EXECUTE FUNCTION portfolio_v3_chronos.immutable();
CREATE TRIGGER batch_immutable BEFORE UPDATE OR DELETE ON portfolio_v3_chronos.batch FOR EACH ROW EXECUTE FUNCTION portfolio_v3_chronos.immutable();
CREATE TRIGGER digest_immutable BEFORE UPDATE OR DELETE ON portfolio_v3_chronos.account_digest FOR EACH ROW EXECUTE FUNCTION portfolio_v3_chronos.immutable();
CREATE TRIGGER audit_immutable BEFORE UPDATE OR DELETE ON portfolio_v3_chronos.audit FOR EACH ROW EXECUTE FUNCTION portfolio_v3_chronos.immutable();
CREATE TRIGGER manifest_immutable BEFORE UPDATE OR DELETE ON portfolio_v3_chronos.manifest FOR EACH ROW EXECUTE FUNCTION portfolio_v3_chronos.immutable();
CREATE FUNCTION portfolio_v3_chronos.current_digest(p_account text) RETURNS text LANGUAGE sql STABLE SET search_path=pg_catalog AS $$
 SELECT encode(sha256(convert_to(coalesce(string_agg(effective_on::text||'|'||event_count::text||'|'||amount_pence::text,E'\n' ORDER BY effective_on),''),'UTF8')),'hex')
 FROM portfolio_v3_chronos.daily_balance WHERE account=p_account AND event_count>0;
$$;
CREATE FUNCTION portfolio_v3_chronos.apply_batch(p_key text,p_parent bigint,p_recorded timestamptz,p_events jsonb,p_treatment text DEFAULT 'DENY_CLOSED_PERIOD') RETURNS jsonb
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE h bigint; v bigint; prev_ts timestamptz; req_hash text; previous record; item jsonb; old record; old_exists boolean;
 eid text; op text; a text; d date; m bigint; s integer; touched text[]:=ARRAY[]::text[]; acct text;
BEGIN
 -- December 2025 is closed for this study; only a separately labelled synthetic restatement overlay may be recorded.
 IF p_treatment IS DISTINCT FROM 'SYNTHETIC_RESTATEMENT' THEN RAISE EXCEPTION 'closed period: explicit synthetic restatement required'; END IF;
 IF p_key IS NULL OR p_key !~ '^[A-Za-z0-9_-]{8,96}$' OR p_parent IS NULL OR p_recorded IS NULL OR NOT isfinite(p_recorded) OR p_events IS NULL OR jsonb_typeof(p_events)<>'array' THEN RAISE EXCEPTION 'invalid batch'; END IF;
 IF jsonb_array_length(p_events)<1 OR jsonb_array_length(p_events)>100 OR octet_length(p_events::text)>65536 THEN RAISE EXCEPTION 'bounded batch required'; END IF;
 req_hash:=encode(sha256(convert_to(jsonb_build_object('parent',p_parent,'recorded',p_recorded AT TIME ZONE 'UTC','events',p_events,'treatment',p_treatment)::text,'UTF8')),'hex');
 -- Serialize the head and all old-row reads as part of the same transaction.
 SELECT version INTO STRICT h FROM portfolio_v3_chronos.head WHERE singleton FOR UPDATE;
 SELECT * INTO previous FROM portfolio_v3_chronos.batch WHERE request_key=p_key;
 IF FOUND THEN
   IF previous.request_hash<>req_hash THEN RAISE EXCEPTION 'idempotency conflict'; END IF;
   RETURN jsonb_build_object('version',previous.version,'status','IDEMPOTENT_REPLAY');
 END IF;
 IF h<>p_parent THEN RAISE EXCEPTION 'stale parent'; END IF;
 IF EXISTS(SELECT 1 FROM portfolio_v3_chronos.audit WHERE result='FAIL') THEN RAISE EXCEPTION 'failed audit; reconciliation required'; END IF;
 IF h-(SELECT coalesce(max(version),0) FROM portfolio_v3_chronos.audit WHERE result='PASS')>=8 THEN RAISE EXCEPTION 'audit backlog limit'; END IF;
 SELECT recorded_at INTO STRICT prev_ts FROM portfolio_v3_chronos.batch WHERE version=h;
 IF p_recorded<=prev_ts THEN RAISE EXCEPTION 'nonmonotonic recorded time'; END IF;
 IF (SELECT count(DISTINCT value->>'event_id') FROM jsonb_array_elements(p_events))<>jsonb_array_length(p_events) THEN RAISE EXCEPTION 'duplicate or missing event identity';END IF;
 v:=h+1;
 INSERT INTO portfolio_v3_chronos.batch VALUES(v,p_key,req_hash,'SYNTHETIC_CORRECTION',p_recorded);
 FOR item IN SELECT value FROM jsonb_array_elements(p_events) LOOP
   IF jsonb_typeof(item) IS DISTINCT FROM 'object' OR coalesce(item->>'event_id','') !~ '^(dft-row-[0-9]+|synthetic-[A-Za-z0-9_-]{1,64})$' OR coalesce(item->>'op','') NOT IN ('insert','update','delete') THEN RAISE EXCEPTION 'invalid change';END IF;
   eid:=item->>'event_id';op:=item->>'op';
   SELECT * INTO old FROM portfolio_v3_chronos.revision WHERE event_id=eid ORDER BY version DESC LIMIT 1;
   old_exists:=FOUND AND NOT old.tombstone;
   IF (op='insert' AND (FOUND OR eid NOT LIKE 'synthetic-%')) OR (op<>'insert' AND NOT old_exists) THEN RAISE EXCEPTION 'invalid event lineage'; END IF;
   IF op='delete' THEN
     IF item - ARRAY['event_id','op'] <> '{}'::jsonb THEN RAISE EXCEPTION 'unknown delete keys';END IF;
     a:=NULL;d:=NULL;m:=NULL;
   ELSE
     IF item - ARRAY['event_id','op','account','effective_on','amount_pence'] <> '{}'::jsonb OR jsonb_typeof(item->'account') IS DISTINCT FROM 'string' OR jsonb_typeof(item->'effective_on') IS DISTINCT FROM 'string' OR jsonb_typeof(item->'amount_pence') IS DISTINCT FROM 'number' OR (item->>'amount_pence') !~ '^-?[0-9]{1,13}$' OR (item->>'effective_on') !~ '^2025-12-[0-9]{2}$' THEN RAISE EXCEPTION 'typed correction required';END IF;
     a:=item->>'account';d:=(item->>'effective_on')::date;m:=(item->>'amount_pence')::bigint;
     IF NOT EXISTS(SELECT 1 FROM portfolio_v3_chronos.source_row WHERE account=a) OR abs(m)>1000000000000 THEN RAISE EXCEPTION 'account or amount out of scope'; END IF;
   END IF;
   s:=CASE WHEN old_exists THEN old.source_ordinal ELSE NULL END;
   IF old_exists THEN
     UPDATE portfolio_v3_chronos.daily_balance SET event_count=event_count-1,amount_pence=amount_pence-old.amount_pence WHERE account=old.account AND effective_on=old.effective_on;
     IF NOT FOUND THEN RAISE EXCEPTION 'old balance missing'; END IF;
     touched:=array_append(touched,old.account);
   END IF;
   IF op<>'delete' THEN
     INSERT INTO portfolio_v3_chronos.daily_balance VALUES(a,d,1,m) ON CONFLICT(account,effective_on) DO UPDATE SET event_count=portfolio_v3_chronos.daily_balance.event_count+1,amount_pence=portfolio_v3_chronos.daily_balance.amount_pence+excluded.amount_pence;
     touched:=array_append(touched,a);
   END IF;
   INSERT INTO portfolio_v3_chronos.revision VALUES(eid,v,CASE WHEN old_exists THEN old.version ELSE NULL END,s,d,a,m,op='delete');
 END LOOP;
 DELETE FROM portfolio_v3_chronos.daily_balance WHERE event_count=0 AND amount_pence=0;
 FOR acct IN SELECT DISTINCT x FROM unnest(touched) x LOOP
   INSERT INTO portfolio_v3_chronos.account_digest VALUES(v,acct,portfolio_v3_chronos.current_digest(acct));
 END LOOP;
 UPDATE portfolio_v3_chronos.head SET version=v WHERE singleton;
 RETURN jsonb_build_object('version',v,'status','PENDING_INDEPENDENT_AUDIT','affected_accounts',(SELECT count(DISTINCT x) FROM unnest(touched) x));
END $$;
-- Full independent reconstruction with ROW_NUMBER; latest revision by recorded/version time then effective day.
CREATE FUNCTION portfolio_v3_chronos.full_rebuild(p_known timestamptz,p_effective date)
RETURNS TABLE(account text,effective_on date,event_count bigint,amount_pence numeric)
LANGUAGE sql STABLE SET search_path=pg_catalog AS $$
 WITH ordered AS (
   SELECT r.*,row_number() OVER(PARTITION BY r.event_id ORDER BY b.recorded_at DESC,r.version DESC) AS rn
   FROM portfolio_v3_chronos.revision r JOIN portfolio_v3_chronos.batch b ON b.version=r.version
   WHERE b.recorded_at<=p_known
 ) SELECT o.account,o.effective_on,count(*),sum(o.amount_pence) FROM ordered o
   WHERE o.rn=1 AND NOT o.tombstone AND o.effective_on<=p_effective GROUP BY o.account,o.effective_on ORDER BY o.account,o.effective_on;
$$;
CREATE FUNCTION portfolio_v3_chronos.audit_head() RETURNS jsonb LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE h bigint; known timestamptz; bad bigint; dig bigint; status text;
BEGIN
 SELECT version INTO STRICT h FROM portfolio_v3_chronos.head WHERE singleton FOR UPDATE;
 SELECT recorded_at INTO STRICT known FROM portfolio_v3_chronos.batch WHERE version=h;
 WITH rebuilt AS (SELECT * FROM portfolio_v3_chronos.full_rebuild(known,'2025-12-31'))
 SELECT count(*) INTO bad FROM rebuilt r FULL JOIN portfolio_v3_chronos.daily_balance d USING(account,effective_on)
 WHERE r.event_count IS DISTINCT FROM d.event_count OR r.amount_pence IS DISTINCT FROM d.amount_pence;
 WITH accounts AS (SELECT DISTINCT account FROM portfolio_v3_chronos.source_row),
 latest AS (SELECT DISTINCT ON(account) account,digest FROM portfolio_v3_chronos.account_digest WHERE version<=h ORDER BY account,version DESC)
 SELECT count(*) INTO dig FROM accounts a LEFT JOIN latest l USING(account) WHERE l.digest IS DISTINCT FROM portfolio_v3_chronos.current_digest(a.account);
 status:=CASE WHEN bad=0 AND dig=0 THEN 'PASS' ELSE 'FAIL' END;
 INSERT INTO portfolio_v3_chronos.audit(version,mismatched_keys,incorrect_digests,result) VALUES(h,bad,dig,status);
 RETURN jsonb_build_object('version',h,'mismatched_keys',bad,'incorrect_digests',dig,'status',status);
END $$;
-- Curated public demo reads fixed snapshots only; never returns customer or arbitrary input data.
CREATE FUNCTION public.portfolio_v3_chronos_demo(p_view text) RETURNS jsonb LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE h bigint; known timestamptz; chosen bigint; version0 timestamptz; baseline_total numeric; summary jsonb; audits jsonb;
BEGIN
 IF p_view IS NULL OR p_view NOT IN ('baseline','corrected') THEN RAISE EXCEPTION 'unknown curated view'; END IF;
 chosen:=CASE WHEN p_view='baseline' THEN 0 ELSE 1 END;
 SELECT version INTO STRICT h FROM portfolio_v3_chronos.head WHERE singleton;
 IF h<chosen THEN RAISE EXCEPTION 'curated snapshot unavailable';END IF;
 SELECT recorded_at INTO STRICT known FROM portfolio_v3_chronos.batch WHERE version=chosen;
 SELECT recorded_at INTO STRICT version0 FROM portfolio_v3_chronos.batch WHERE version=0;
 SELECT sum(amount_pence) INTO baseline_total FROM portfolio_v3_chronos.source_row;
 SELECT jsonb_build_object('events',coalesce(sum(event_count),0),'amount_pence',coalesce(sum(amount_pence),0)::text,'accounts',count(DISTINCT account),'daily_keys',count(*),'account_totals',
 (SELECT jsonb_agg(x ORDER BY x->>'account') FROM (SELECT jsonb_build_object('account',account,'events',sum(event_count),'amount_pence',sum(amount_pence)::text) x FROM portfolio_v3_chronos.full_rebuild(known,'2025-12-31') GROUP BY account) q),
 'daily_totals',(SELECT jsonb_agg(x ORDER BY x->>'effective_on') FROM (SELECT jsonb_build_object('effective_on',effective_on,'events',sum(event_count),'amount_pence',sum(amount_pence)::text) x FROM portfolio_v3_chronos.full_rebuild(known,'2025-12-31') GROUP BY effective_on) q))
 INTO summary FROM portfolio_v3_chronos.full_rebuild(known,'2025-12-31');
 SELECT jsonb_agg(jsonb_build_object('version',version,'mismatched_keys',mismatched_keys,'incorrect_digests',incorrect_digests,'result',result) ORDER BY version,checked_at) INTO audits FROM (SELECT * FROM portfolio_v3_chronos.audit WHERE version<=chosen ORDER BY version DESC,checked_at DESC LIMIT 10) q;
 RETURN jsonb_build_object('study','DataChronos v3','view',p_view,'version',chosen,'recorded_at',known,'effective_through','2025-12-31','currency','GBP','minor_unit','pence','source',(SELECT data FROM portfolio_v3_chronos.manifest WHERE singleton),'baseline_amount_pence',baseline_total::text,'summary',summary,'audit',coalesce(audits,'[]'::jsonb),'scope','Official public source baseline; later corrections synthetic scenario only. Recorded times model publication/fixture times, not official transaction knowledge timestamps. Closed-period synthetic analytical restatement only; no real ledger posting.');
END $$;
REVOKE ALL ON ALL TABLES IN SCHEMA portfolio_v3_chronos FROM PUBLIC;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA portfolio_v3_chronos FROM PUBLIC;
REVOKE ALL ON FUNCTION public.portfolio_v3_chronos_demo(text) FROM PUBLIC;
-- Supabase roles exist on hosted staging; local test creates them explicitly.
REVOKE ALL ON SCHEMA portfolio_v3_chronos FROM anon,authenticated,service_role;
REVOKE ALL ON ALL TABLES IN SCHEMA portfolio_v3_chronos FROM anon,authenticated,service_role;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA portfolio_v3_chronos FROM anon,authenticated,service_role;
REVOKE ALL ON FUNCTION public.portfolio_v3_chronos_demo(text) FROM anon,authenticated,service_role;
GRANT EXECUTE ON FUNCTION public.portfolio_v3_chronos_demo(text) TO service_role;

INSERT INTO portfolio_v3_chronos.manifest VALUES(true,'{"source_url":"https://assets.publishing.service.gov.uk/media/69e8aee6d36883a64473b821/dft-spending-over-25000-december-2025.csv","publisher":"Department for Transport, UK","source_page":"https://www.gov.uk/government/publications/dft-spending-over-25000-december-2025","licence":"Open Government Licence v3.0","licence_url":"https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/","source_sha256":"3f7cc785878163a0d544127131f650427bd69e979dcaa631f596bd85a7b2c77b","source_rows":2626,"selected_rows":543,"selection":"Entity exactly Department for Transport (all matching rows)","quarantine":[],"duplicate_transaction_number_rows":141,"source_sum_pence":"290022868701","projection":"Supplier, transaction number, free-text narrative and postal code omitted. Ordinal IDs preserve repeated invoice line items."}'::jsonb);
INSERT INTO portfolio_v3_chronos.source_row VALUES
('dft-row-2',2,'2025-12-31','DG Road Transport Group','Grt Aid to NDPBs',47000000000),
('dft-row-3',3,'2025-12-09','DG Public Transport and Local Group','Grt Aid to NDPBs',26729500000),
('dft-row-6',6,'2025-12-31','DG Rail Services Group','TOCOpCosts(Pub)',15373704775),
('dft-row-7',7,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',15119233120),
('dft-row-8',8,'2025-12-09','DG Public Transport and Local Group','Cap Grt NDPBs & CG',13250000000),
('dft-row-9',9,'2025-12-31','DG Rail Services Group','TOCOpCosts(Pub)',12868721477),
('dft-row-10',10,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',12598020910),
('dft-row-11',11,'2025-12-31','DG Rail Services Group','TOCOpCosts(Pub)',10134000000),
('dft-row-12',12,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',9436300000),
('dft-row-14',14,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',8454214400),
('dft-row-15',15,'2025-12-31','DG Rail Services Group','TOCOpCosts(Pub)',8412796600),
('dft-row-16',16,'2025-12-31','DG Rail Services Group','TOCOpCosts(Pub)',8230543497),
('dft-row-17',17,'2025-12-12','DG Road Transport Group','Curr Grt Other CG Bo',8057720500),
('dft-row-18',18,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',8052986003),
('dft-row-19',19,'2025-12-30','DG Rail Services Group','TOCOpCosts(Pub)',5077791000),
('dft-row-20',20,'2025-12-31','DG Rail Services Group','TOCOpCosts(Pub)',4781335463),
('dft-row-21',21,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',4638140404),
('dft-row-23',23,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',2722224777),
('dft-row-25',25,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',2320038100),
('dft-row-26',26,'2025-12-31','DG Rail Services Group','TOCOpCosts(Pub)',2308438400),
('dft-row-27',27,'2025-12-31','DG Rail Services Group','TOCOpCosts(Pub)',2058332296),
('dft-row-28',28,'2025-12-31','DG Rail Services Group','TOCOpCosts(Pub)',1968205579),
('dft-row-29',29,'2025-12-30','DG Rail Services Group','TOCWorkngCapitl(Pub)',1947731406),
('dft-row-30',30,'2025-12-31','DG Rail Services Group','TOCOpCosts(Pub)',1944447733),
('dft-row-31',31,'2025-12-31','DG Rail Services Group','TOCOpCosts(Pub)',1872679901),
('dft-row-32',32,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',1835862083),
('dft-row-33',33,'2025-12-31','DG Rail Services Group','TOCOpCosts(Pub)',1777763310),
('dft-row-34',34,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',1764604653),
('dft-row-35',35,'2025-12-04','DG Rail Services Group','TOCPerfMgmtFee(Pub)',1734707595),
('dft-row-36',36,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',1640509300),
('dft-row-37',37,'2025-12-31','DG Rail Services Group','TOCOpCosts(Pub)',1637218418),
('dft-row-39',39,'2025-12-31','DG Public Transport and Local Group','CurrGrtOth to NDPBs',1620983200),
('dft-row-40',40,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',1479844939),
('dft-row-41',41,'2025-12-31','DG Rail Services Group','TOCOpCosts(Pub)',1409171958),
('dft-row-43',43,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',1304290328),
('dft-row-44',44,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',1237259483),
('dft-row-45',45,'2025-12-31','DG Rail Services Group','TOCOpCosts(Pub)',1233995109),
('dft-row-46',46,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',1215761385),
('dft-row-47',47,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',1143381440),
('dft-row-48',48,'2025-12-31','DG Rail Services Group','TOCOpCosts(Pub)',1134281602),
('dft-row-49',49,'2025-12-03','DG Rail Services Group','Pte Cost Of Servs Ch',1128750316),
('dft-row-50',50,'2025-12-30','DG Rail Services Group','Pte Cost Of Servs Ch',1128750316),
('dft-row-51',51,'2025-12-31','DG Rail Services Group','TOCPerfMgmtFee(Pub)',1091290048),
('dft-row-52',52,'2025-12-04','DG Rail Services Group','TOCPerfMgmtFee(Pub)',1032809660),
('dft-row-54',54,'2025-12-31','DG Rail Services Group','TOCOpCosts(Pub)',998195701),
('dft-row-57',57,'2025-12-01','DG Rail Reform and Strategy Group','Eurotunnel Admin Pay',892732127),
('dft-row-58',58,'2025-12-04','DG Rail Services Group','TOCRevenue(Pub)',883257463),
('dft-row-60',60,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',842426095),
('dft-row-61',61,'2025-12-02','DG Rail Reform and Strategy Group','Eurotunnel Admin Pay',787980939),
('dft-row-62',62,'2025-12-31','DG Rail Services Group','TOCOpCosts(Pub)',756267862),
('dft-row-63',63,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',745635609),
('dft-row-64',64,'2025-12-01','DG Rail Reform and Strategy Group','Eurotunnel Admin Pay',726447739),
('dft-row-66',66,'2025-12-17','DG Road Transport Group','Cap Grt Pri Sec-Cos.',679125000),
('dft-row-67',67,'2025-12-02','DG Rail Reform and Strategy Group','Eurotunnel Admin Pay',660221078),
('dft-row-73',73,'2025-12-04','DG Rail Services Group','TOCRevenue(Pub)',553441742),
('dft-row-79',79,'2025-12-31','DG Rail Services Group','TOCOpCosts(Pub)',482675501),
('dft-row-80',80,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',475953020),
('dft-row-81',81,'2025-12-31','DG Rail Services Group','TOCOpCosts(Pub)',464967570),
('dft-row-82',82,'2025-12-16','DG Public Transport and Local Group','Cap Grt Loc Auth',455543903),
('dft-row-83',83,'2025-12-18','DG Road Transport Group','Cap Grt Pri Sec-Cos.',454500000),
('dft-row-84',84,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',452861183),
('dft-row-85',85,'2025-12-31','DG Rail Services Group','TOCRevenue(Pub)',435131800),
('dft-row-86',86,'2025-12-04','DG Rail Services Group','TOCRevenue(Pub)',432422900),
('dft-row-88',88,'2025-12-31','DG Rail Services Group','TOCOpCosts(Pub)',413394672),
('dft-row-92',92,'2025-12-29','DG Rail Services Group','Cap Grt Loc Auth',386897500),
('dft-row-93',93,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',382368699),
('dft-row-97',97,'2025-12-08','DG Rail Services Group','Cap Grt Pri Sec-Cos.',349633600),
('dft-row-98',98,'2025-12-11','DG Corporate Delivery Group','Support Services',345101469),
('dft-row-102',102,'2025-12-04','DG Rail Services Group','Capital Subs To Tocs',316386645),
('dft-row-103',103,'2025-12-19','DG Road Transport Group','Cap Grt Pri Sec-Cos.',307650000),
('dft-row-106',106,'2025-12-31','DG Rail Services Group','TOCRevenue(Pub)',280427448),
('dft-row-109',109,'2025-12-29','DG Rail Services Group','Cap Grt Loc Auth',265027195),
('dft-row-111',111,'2025-12-31','DG Rail Services Group','TOCOpCosts(Pub)',258003465),
('dft-row-112',112,'2025-12-31','DG Rail Services Group','TOCPerfMgmtFee(Pub)',252023816),
('dft-row-113',113,'2025-12-29','DG Rail Services Group','CurrGrt Las in AEF/A',245752000),
('dft-row-117',117,'2025-12-31','DG Rail Services Group','TOCRevenue(Pub)',218076561),
('dft-row-118',118,'2025-12-31','DG Rail Services Group','TOCOpCosts(Pub)',216961000),
('dft-row-120',120,'2025-12-15','DG Public Transport and Local Group','Subsidies Private Se',211033863),
('dft-row-122',122,'2025-12-31','DG Rail Services Group','TOCOpCosts(Pub)',206003187),
('dft-row-123',123,'2025-12-04','DG Rail Services Group','Capital Subs To Tocs',205851665),
('dft-row-126',126,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',201272687),
('dft-row-127',127,'2025-12-31','DG Rail Services Group','TOCRevenue(Pub)',196793600),
('dft-row-128',128,'2025-12-04','DG Rail Services Group','Capital Subs To Tocs',189992753),
('dft-row-130',130,'2025-12-10','DG Road Transport Group','Cap Grt Pri Sec-Cos.',186000000),
('dft-row-133',133,'2025-12-04','DG Rail Services Group','TOCRevenue(Pub)',177717765),
('dft-row-135',135,'2025-12-31','DG Rail Services Group','Capital Subs To Tocs',168701087),
('dft-row-137',137,'2025-12-12','DG Road Transport Group','Cap Grt Pri Sec-Cos.',167334609),
('dft-row-141',141,'2025-12-10','DG Decarbonisation, Technology & Strategy','Cap Grt Pri Sec-Cos.',162222442),
('dft-row-142',142,'2025-12-03','DG Decarbonisation, Technology & Strategy','Cap Grt Pri Sec-Cos.',161886288),
('dft-row-144',144,'2025-12-18','DG Major Rail Projects Group','CurrGrt Las in AEF/A',156222700),
('dft-row-147',147,'2025-12-31','DG Rail Services Group','TOCPerfMgmtFee(Pub)',152765431),
('dft-row-152',152,'2025-12-24','DG Aviation, Maritime & Security Group','Curr Grt Overseas',146624093),
('dft-row-154',154,'2025-12-04','DG Rail Services Group','Capital Subs To Tocs',144571429),
('dft-row-158',158,'2025-12-01','DG Road Transport Group','Cap Grt Loc Auth',140934100),
('dft-row-161',161,'2025-12-31','DG Rail Services Group','Capital Subs To Tocs',136953200),
('dft-row-165',165,'2025-12-09','DG Public Transport and Local Group','Grt Aid to NDPBs',130380600),
('dft-row-166',166,'2025-12-04','DG Decarbonisation, Technology & Strategy','Cap Grt Pri Sec-Cos.',128710500),
('dft-row-168',168,'2025-12-04','DG Rail Services Group','Capital Subs To Tocs',127960400),
('dft-row-176',176,'2025-12-22','DG Decarbonisation, Technology & Strategy','Cap Grt Pri Sec-Cos.',124402652),
('dft-row-183',183,'2025-12-31','DG Rail Services Group','TOCOpCosts(Pub)',121561576),
('dft-row-184',184,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',120770332),
('dft-row-187',187,'2025-12-31','DG Rail Services Group','TOCSeasnTickts(Pub)',116764872),
('dft-row-193',193,'2025-12-22','DG Road Transport Group','Cap Grt Pri Sec-Cos.',113250000),
('dft-row-196',196,'2025-12-31','DG Rail Services Group','Capital Subs To Tocs',111536063),
('dft-row-197',197,'2025-12-19','DG Road Transport Group','Cap Grt Pri Sec-Cos.',110250000),
('dft-row-198',198,'2025-12-29','DG Public Transport and Local Group','Subsidies Private Se',109720479),
('dft-row-204',204,'2025-12-04','DG Rail Services Group','Pte Cost Of Servs Ch',105621624),
('dft-row-205',205,'2025-12-31','DG Rail Services Group','Pte Cost Of Servs Ch',105621624),
('dft-row-206',206,'2025-12-04','DG Road Transport Group','Cap Grt Loc Auth',105300000),
('dft-row-207',207,'2025-12-29','DG Public Transport and Local Group','Subsidies Private Se',105189128),
('dft-row-209',209,'2025-12-29','DG Rail Services Group','Cap Grt Pri Sec-Cos.',104645999),
('dft-row-210',210,'2025-12-17','DG Road Transport Group','Support Services',104300000),
('dft-row-224',224,'2025-12-03','DG Decarbonisation, Technology & Strategy','Cap Grt Pri Sec-Cos.',92769400),
('dft-row-227',227,'2025-12-31','DG Rail Services Group','TOCRevenue(Pub)',89854497),
('dft-row-228',228,'2025-12-29','DG Aviation, Maritime & Security Group','Corporate Subscripti',89833200),
('dft-row-231',231,'2025-12-24','DG Aviation, Maritime & Security Group','Curr Grt Overseas',86549888),
('dft-row-232',232,'2025-12-29','DG Road Transport Group','CurrGrt LAs out AEF/',86264000),
('dft-row-236',236,'2025-12-04','DG Decarbonisation, Technology & Strategy','Cap Research-CG',83791970),
('dft-row-238',238,'2025-12-31','DG Rail Services Group','TOCOpCosts(Pub)',83022000),
('dft-row-242',242,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',81330759),
('dft-row-248',248,'2025-12-01','DG Aviation, Maritime & Security Group','CurrGrtOth to NDPBs',78339294),
('dft-row-256',256,'2025-12-11','DG Road Transport Group','Cap Grt Pri Sec-Cos.',74000000),
('dft-row-260',260,'2025-12-03','DG Decarbonisation, Technology & Strategy','Research Grant-PS',72000000),
('dft-row-271',271,'2025-12-11','DG Road Transport Group','Cap Grt Pri Sec-Cos.',67500000),
('dft-row-283',283,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',62845758),
('dft-row-286',286,'2025-12-19','DG Decarbonisation, Technology & Strategy','Cap Grt Pri Sec-Cos.',62306600),
('dft-row-291',291,'2025-12-03','DG Decarbonisation, Technology & Strategy','Cap Grt Pri Sec-Cos.',59927312),
('dft-row-295',295,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',58312546),
('dft-row-297',297,'2025-12-15','DG Public Transport and Local Group','Subsidies Private Se',58151626),
('dft-row-303',303,'2025-12-31','DG Rail Services Group','TOCOpCosts(Pub)',56447765),
('dft-row-309',309,'2025-12-31','DG Rail Services Group','Capital Subs To Tocs',55571429),
('dft-row-314',314,'2025-12-24','DG Road Transport Group','Cap Grt Pri Sec-Cos.',54300000),
('dft-row-322',322,'2025-12-23','DG Road Transport Group','Cap Grt Pri Sec-Cos.',52950000),
('dft-row-326',326,'2025-12-05','DG Corporate Delivery Group','Travel Expenses UK',51976124),
('dft-row-329',329,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',50502361),
('dft-row-332',332,'2025-12-04','DG Rail Services Group','Pte Cost Of Servs Ch',49945063),
('dft-row-333',333,'2025-12-31','DG Rail Services Group','Pte Cost Of Servs Ch',49945063),
('dft-row-334',334,'2025-12-23','DG Public Transport and Local Group','IT Ser Running Costs',49855600),
('dft-row-342',342,'2025-12-17','DG Public Transport and Local Group','Grt Aid to NDPBs',48500000),
('dft-row-344',344,'2025-12-05','DG Road Transport Group','Cap Grt Loc Auth',47900000),
('dft-row-346',346,'2025-12-19','DG Corporate Delivery Group','Publicity',46950121),
('dft-row-359',359,'2025-12-31','DG Rail Services Group','TOCSeasnTickts(Pub)',45122985),
('dft-row-360',360,'2025-12-16','DG Road Transport Group','Cap Grt Loc Auth',44700000),
('dft-row-367',367,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',44252044),
('dft-row-369',369,'2025-12-24','DG Road Transport Group','Cap Grt Pri Sec-Cos.',43945940),
('dft-row-371',371,'2025-12-19','DG Decarbonisation, Technology & Strategy','Secondments',43321300),
('dft-row-373',373,'2025-12-11','DG Road Transport Group','IT Consultancy',42340834),
('dft-row-382',382,'2025-12-15','DG Public Transport and Local Group','Subsidies Private Se',41027926),
('dft-row-383',383,'2025-12-16','DG Corporate Delivery Group','Building Service Cha',40992171),
('dft-row-388',388,'2025-12-29','DG Public Transport and Local Group','Subsidies Private Se',40612243),
('dft-row-396',396,'2025-12-15','DG Road Transport Group','Cap Grt Pri Sec-Cos.',39250000),
('dft-row-406',406,'2025-12-29','DG Public Transport and Local Group','Subsidies Private Se',37845745),
('dft-row-407',407,'2025-12-09','DG Road Transport Group','Cap Grt Loc Auth',37700000),
('dft-row-414',414,'2025-12-09','DG Road Transport Group','Cap Grt Pri Sec-Cos.',36482810),
('dft-row-415',415,'2025-12-15','DG Road Transport Group','Cap Grt Pri Sec-Cos.',36450000),
('dft-row-417',417,'2025-12-04','DG Decarbonisation, Technology & Strategy','Cap Research-CG',36326065),
('dft-row-418',418,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',36218007),
('dft-row-419',419,'2025-12-31','DG Rail Services Group','TOCSeasnTickts(Pub)',36184932),
('dft-row-421',421,'2025-12-17','DG Road Transport Group','Support Services',36107639),
('dft-row-422',422,'2025-12-17','DG Road Transport Group','Support Services',36107639),
('dft-row-429',429,'2025-12-16','DG Aviation, Maritime & Security Group','Financial Consultanc',35564500),
('dft-row-435',435,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',35162606),
('dft-row-436',436,'2025-12-04','DG Road Transport Group','Support Services',35030550),
('dft-row-438',438,'2025-12-04','DG Decarbonisation, Technology & Strategy','Cap Research-CG',34738895),
('dft-row-439',439,'2025-12-01','DG Aviation, Maritime & Security Group','CurrGrtOth to NDPBs',34674634),
('dft-row-441',441,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',34611884),
('dft-row-442',442,'2025-12-29','DG Road Transport Group','Cap Grt Loc Auth',34600000),
('dft-row-448',448,'2025-12-09','DG Aviation, Maritime & Security Group','Curr Grt Other CG Bo',34064540),
('dft-row-457',457,'2025-12-15','DG Public Transport and Local Group','Subsidies Private Se',33226775),
('dft-row-466',466,'2025-12-23','DG Road Transport Group','Cap Grt Pri Sec-Cos.',32000000),
('dft-row-472',472,'2025-12-30','DG Aviation, Maritime & Security Group','Support Services',31563275),
('dft-row-473',473,'2025-12-10','DG Public Transport and Local Group','Other Professional F',31540440),
('dft-row-482',482,'2025-12-03','DG Public Transport and Local Group','Research',30916400),
('dft-row-489',489,'2025-12-29','DG Public Transport and Local Group','Subsidies Private Se',30268360),
('dft-row-494',494,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',29405310),
('dft-row-498',498,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',29287940),
('dft-row-502',502,'2025-12-29','DG Public Transport and Local Group','Subsidies Private Se',28718041),
('dft-row-504',504,'2025-12-11','DG Corporate Delivery Group','Small Software',28682400),
('dft-row-508',508,'2025-12-19','DG Rail Services Group','Legal Consultancy',28374138),
('dft-row-531',531,'2025-12-01','DG Aviation, Maritime & Security Group','Cap Grt NDPBs & CG',26580000),
('dft-row-535',535,'2025-12-01','DG Aviation, Maritime & Security Group','CurrGrtOth to NDPBs',26395798),
('dft-row-538',538,'2025-12-15','DG Corporate Delivery Group','IT Ser Running Costs',26352686),
('dft-row-549',549,'2025-12-16','DG Corporate Delivery Group','Support Services',25211143),
('dft-row-551',551,'2025-12-16','DG Road Transport Group','Cap Grt Loc Auth',25000000),
('dft-row-552',552,'2025-12-18','DG Rail Services Group','Financial Consultanc',25000000),
('dft-row-563',563,'2025-12-04','DG Rail Services Group','Capital Subs To Tocs',24300000),
('dft-row-566',566,'2025-12-03','DG Public Transport and Local Group','IT Ser Running Costs',24186775),
('dft-row-568',568,'2025-12-04','DG Corporate Delivery Group','Rent - L&B (non-PFI)',24140580),
('dft-row-574',574,'2025-12-04','DG Rail Services Group','Capital Subs To Tocs',23929711),
('dft-row-575',575,'2025-12-22','DG Corporate Delivery Group','IT Ser Running Costs',23902000),
('dft-row-582',582,'2025-12-03','DG Decarbonisation, Technology & Strategy','Research Grant-PS',23491100),
('dft-row-584',584,'2025-12-19','DG Public Transport and Local Group','CurrGrt Las in AEF/A',23200000),
('dft-row-587',587,'2025-12-15','DG Public Transport and Local Group','Subsidies Private Se',22923678),
('dft-row-589',589,'2025-12-12','DG Road Transport Group','Research Grant-PS',22869600),
('dft-row-592',592,'2025-12-04','DG Rail Services Group','TOCSeasnTickts(Pub)',22700573),
('dft-row-596',596,'2025-12-03','DG Road Transport Group','Cap Grt Loc Auth',22500000),
('dft-row-597',597,'2025-12-15','DG Road Transport Group','Cap Grt Pri Sec-Cos.',22500000),
('dft-row-598',598,'2025-12-19','DG Aviation, Maritime & Security Group','Rent - L&B (non-PFI)',22499870),
('dft-row-608',608,'2025-12-03','DG Corporate Delivery Group','Support Services',22011680),
('dft-row-610',610,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',21815668),
('dft-row-612',612,'2025-12-29','DG Road Transport Group','CurrGrt LAs out AEF/',21730000),
('dft-row-616',616,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',21469207),
('dft-row-619',619,'2025-12-29','DG Road Transport Group','CurrGrt LAs out AEF/',21402000),
('dft-row-620',620,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',21268369),
('dft-row-623',623,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',21132964),
('dft-row-624',624,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',21132964),
('dft-row-625',625,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',21132964),
('dft-row-626',626,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',21132964),
('dft-row-627',627,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',21132964),
('dft-row-628',628,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',21132964),
('dft-row-629',629,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',21132964),
('dft-row-630',630,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',21132964),
('dft-row-632',632,'2025-12-31','DG Rail Services Group','TOCSeasnTickts(Pub)',21115219),
('dft-row-635',635,'2025-12-31','DG Rail Services Group','Capital Subs To Tocs',20980000),
('dft-row-636',636,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',20977146),
('dft-row-653',653,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',20183684),
('dft-row-658',658,'2025-12-10','DG Road Transport Group','Research',20000000),
('dft-row-659',659,'2025-12-12','DG Public Transport and Local Group','Grt Aid to NDPBs',20000000),
('dft-row-663',663,'2025-12-24','DG Road Transport Group','Support Services',19803595),
('dft-row-671',671,'2025-12-04','DG Corporate Delivery Group','IT Ser Running Costs',19578500),
('dft-row-684',684,'2025-12-18','DG Public Transport and Local Group','CurrGrtPriSec-P&NPIS',19237500),
('dft-row-685',685,'2025-12-12','DG Road Transport Group','Cap Grt Pri Sec-Cos.',19200000),
('dft-row-688',688,'2025-12-16','DG Rail Reform and Strategy Group','Cap Grt Loc Auth',18860000),
('dft-row-689',689,'2025-12-11','DG Road Transport Group','Cap Grt Loc Auth',18800000),
('dft-row-694',694,'2025-12-04','DG Corporate Delivery Group','Agents Fees',18681125),
('dft-row-702',702,'2025-12-16','DG Aviation, Maritime & Security Group','Curr Grt Overseas',18549072),
('dft-row-704',704,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',18516591),
('dft-row-705',705,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',18480742),
('dft-row-710',710,'2025-12-29','DG Road Transport Group','CurrGrt LAs out AEF/',18409000),
('dft-row-711',711,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',18325410),
('dft-row-713',713,'2025-12-15','DG Road Transport Group','IT Ser Running Costs',18237500),
('dft-row-724',724,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',17927500),
('dft-row-730',730,'2025-12-24','DG Road Transport Group','Cap Grt Pri Sec-Cos.',17600000),
('dft-row-733',733,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',17519114),
('dft-row-735',735,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',17459064),
('dft-row-740',740,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',17374991),
('dft-row-741',741,'2025-12-18','DG Decarbonisation, Technology & Strategy','IT Ser Running Costs',17316000),
('dft-row-742',742,'2025-12-04','DG Corporate Delivery Group','Rent - L&B (non-PFI)',17281140),
('dft-row-743',743,'2025-12-15','DG Public Transport and Local Group','Research',17227700),
('dft-row-744',744,'2025-12-04','DG Rail Services Group','Capital Subs To Tocs',17214520),
('dft-row-746',746,'2025-12-24','DG Road Transport Group','Cap Grt Pri Sec-Cos.',17200000),
('dft-row-747',747,'2025-12-29','DG Road Transport Group','CurrGrt LAs out AEF/',17179000),
('dft-row-761',761,'2025-12-29','DG Road Transport Group','Cap Grt Loc Auth',16800000),
('dft-row-763',763,'2025-12-09','DG Public Transport and Local Group','CurrGrt Las in AEF/A',16700000),
('dft-row-769',769,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',16573061),
('dft-row-771',771,'2025-12-09','DG Public Transport and Local Group','IT Ser Running Costs',16541000),
('dft-row-772',772,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',16412330),
('dft-row-777',777,'2025-12-31','DG Rail Services Group','TOCSeasnTickts(Pub)',16252812),
('dft-row-790',790,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',16016262),
('dft-row-799',799,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',15840264),
('dft-row-807',807,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',15616080),
('dft-row-811',811,'2025-12-17','DG Road Transport Group','Grt Aid to NDPBs',15500000),
('dft-row-812',812,'2025-12-24','DG Road Transport Group','Support Services',15492804),
('dft-row-814',814,'2025-12-18','DG Aviation, Maritime & Security Group','Support Services',15457109),
('dft-row-815',815,'2025-12-29','DG Road Transport Group','CurrGrt LAs out AEF/',15457000),
('dft-row-828',828,'2025-12-16','DG Aviation, Maritime & Security Group','Support Services',15073274),
('dft-row-830',830,'2025-12-03','DG Public Transport and Local Group','CurrGrt Las in AEF/A',15041600),
('dft-row-839',839,'2025-12-04','DG Decarbonisation, Technology & Strategy','Cap Research-CG',14857869),
('dft-row-850',850,'2025-12-22','DG Aviation, Maritime & Security Group','Support Services',14579910),
('dft-row-854',854,'2025-12-29','DG Road Transport Group','Cap Grt Pri Sec-Cos.',14500000),
('dft-row-861',861,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',14348781),
('dft-row-862',862,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',14334038),
('dft-row-869',869,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',14243266),
('dft-row-873',873,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',14057652),
('dft-row-874',874,'2025-12-30','DG Public Transport and Local Group','IT Ser Running Costs',14031000),
('dft-row-877',877,'2025-12-11','DG Road Transport Group','Cap Grt Loc Auth',14000000),
('dft-row-879',879,'2025-12-04','DG Rail Services Group','TOCSeasnTickts(Pub)',13995811),
('dft-row-902',902,'2025-12-15','DG Public Transport and Local Group','Subsidies Private Se',13432396),
('dft-row-904',904,'2025-12-19','DG Aviation, Maritime & Security Group','Transport  Consult',13398498),
('dft-row-905',905,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',13369637),
('dft-row-907',907,'2025-12-15','DG Public Transport and Local Group','Subsidies Private Se',13359277),
('dft-row-913',913,'2025-12-10','DG Rail Reform and Strategy Group','Management Consultan',13222040),
('dft-row-938',938,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',12645351),
('dft-row-939',939,'2025-12-17','DG Corporate Delivery Group','Management Consultan',12634500),
('dft-row-941',941,'2025-12-30','DG Corporate Delivery Group','Property Consultancy',12619030),
('dft-row-950',950,'2025-12-15','DG Road Transport Group','Cap Grt Loc Auth',12500000),
('dft-row-951',951,'2025-12-18','DG Aviation, Maritime & Security Group','Financial Consultanc',12500000),
('dft-row-960',960,'2025-12-10','DG Corporate Delivery Group','Mobile Phone charges',12278008),
('dft-row-970',970,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',12040976),
('dft-row-985',985,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',11774759),
('dft-row-987',987,'2025-12-02','DG Road Transport Group','IT Ser Running Costs',11744833),
('dft-row-988',988,'2025-12-10','DG Road Transport Group','Support Services',11712200),
('dft-row-991',991,'2025-12-29','DG Rail Services Group','Financial Consultanc',11644001),
('dft-row-995',995,'2025-12-31','DG Rail Reform and Strategy Group','Pte Cost Of Servs Ch',11583125),
('dft-row-998',998,'2025-12-09','DG Road Transport Group','Cap Grt Pri Sec-Cos.',11500000),
('dft-row-999',999,'2025-12-15','DG Road Transport Group','Cap Grt Loc Auth',11500000),
('dft-row-1000',1000,'2025-12-19','DG Road Transport Group','Cap Grt Pri Sec-Cos.',11500000),
('dft-row-1004',1004,'2025-12-29','DG Road Transport Group','CurrGrt LAs out AEF/',11439000),
('dft-row-1006',1006,'2025-12-03','DG Road Transport Group','IT Ser Running Costs',11426605),
('dft-row-1011',1011,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',11319178),
('dft-row-1022',1022,'2025-12-01','DG Aviation, Maritime & Security Group','CurrGrtOth to NDPBs',11199301),
('dft-row-1029',1029,'2025-12-29','DG Road Transport Group','Cap Grt Loc Auth',11100000),
('dft-row-1031',1031,'2025-12-29','DG Public Transport and Local Group','Subsidies Private Se',11071158),
('dft-row-1038',1038,'2025-12-03','DG Road Transport Group','IT Ser Running Costs',10951375),
('dft-row-1041',1041,'2025-12-08','DG Road Transport Group','Research',10906356),
('dft-row-1043',1043,'2025-12-19','DG Aviation, Maritime & Security Group','Support Services',10886730),
('dft-row-1047',1047,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',10822594),
('dft-row-1055',1055,'2025-12-10','DG Road Transport Group','Support Services',10739400),
('dft-row-1074',1074,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',10479401),
('dft-row-1089',1089,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',10238372),
('dft-row-1104',1104,'2025-12-19','DG Road Transport Group','Research',10051747),
('dft-row-1107',1107,'2025-12-22','DG Road Transport Group','Support Services',10014395),
('dft-row-1108',1108,'2025-12-09','DG Public Transport and Local Group','CurrGrt Las in AEF/A',10000000),
('dft-row-1109',1109,'2025-12-11','DG Road Transport Group','CapGrtPriSec-P&NPISH',10000000),
('dft-row-1110',1110,'2025-12-22','DG Road Transport Group','Cap Grt Pri Sec-Cos.',10000000),
('dft-row-1117',1117,'2025-12-15','DG Public Transport and Local Group','Subsidies Private Se',9929009),
('dft-row-1119',1119,'2025-12-29','DG Road Transport Group','Cap Grt Loc Auth',9927500),
('dft-row-1120',1120,'2025-12-01','DG Aviation, Maritime & Security Group','CurrGrtOth to NDPBs',9923231),
('dft-row-1121',1121,'2025-12-11','DG Road Transport Group','Cap Grt Loc Auth',9900000),
('dft-row-1123',1123,'2025-12-12','DG Corporate Delivery Group','Prog&ProjMgmt Consul',9888780),
('dft-row-1126',1126,'2025-12-23','DG Corporate Delivery Group','Property Consultancy',9872244),
('dft-row-1128',1128,'2025-12-02','DG Road Transport Group','Research',9861000),
('dft-row-1134',1134,'2025-12-15','DG Public Transport and Local Group','Transport  Consult',9779381),
('dft-row-1138',1138,'2025-12-15','DG Decarbonisation, Technology & Strategy','Cap Grt Pri Sec-Cos.',9727765),
('dft-row-1148',1148,'2025-12-31','DG Rail Services Group','Capital Subs To Tocs',9588008),
('dft-row-1159',1159,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',9462951),
('dft-row-1166',1166,'2025-12-22','DG Aviation, Maritime & Security Group','Support Services',9405836),
('dft-row-1171',1171,'2025-12-22','DG Rail Services Group','Market&Comm Consul',9360263),
('dft-row-1172',1172,'2025-12-16','DG Road Transport Group','Cap Grt Loc Auth',9300000),
('dft-row-1176',1176,'2025-12-04','DG Road Transport Group','CapGrtPriSec-P&NPISH',9250000),
('dft-row-1184',1184,'2025-12-15','DG Road Transport Group','Cap Grt Pri Sec-Cos.',9100000),
('dft-row-1185',1185,'2025-12-24','DG Road Transport Group','Cap Grt Loc Auth',9100000),
('dft-row-1192',1192,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',9023834),
('dft-row-1193',1193,'2025-12-31','DG Aviation, Maritime & Security Group','Research',9018018),
('dft-row-1195',1195,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',8996944),
('dft-row-1197',1197,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',8991229),
('dft-row-1209',1209,'2025-12-03','DG Public Transport and Local Group','CurrGrt Las in AEF/A',8892300),
('dft-row-1216',1216,'2025-12-16','DG Corporate Delivery Group','Building Service Cha',8754520),
('dft-row-1235',1235,'2025-12-01','DG Aviation, Maritime & Security Group','CurrGrtOth to NDPBs',8547786),
('dft-row-1241',1241,'2025-12-15','DG Public Transport and Local Group','Subsidies Private Se',8516945),
('dft-row-1243',1243,'2025-12-18','DG Road Transport Group','CapGrtPriSec-P&NPISH',8500000),
('dft-row-1247',1247,'2025-12-29','DG Decarbonisation, Technology & Strategy','Research',8459525),
('dft-row-1252',1252,'2025-12-23','DG Corporate Delivery Group','Mobile Phone charges',8409956),
('dft-row-1258',1258,'2025-12-12','DG Public Transport and Local Group','CurrGrt Las in AEF/A',8333333),
('dft-row-1272',1272,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',8181709),
('dft-row-1273',1273,'2025-12-04','DG Corporate Delivery Group','Mobile Phone charges',8175751),
('dft-row-1281',1281,'2025-12-09','DG Decarbonisation, Technology & Strategy','Support Services',8080300),
('dft-row-1284',1284,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',8042540),
('dft-row-1292',1292,'2025-12-18','DG Road Transport Group','Research',7999824),
('dft-row-1295',1295,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',7982542),
('dft-row-1301',1301,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',7902136),
('dft-row-1302',1302,'2025-12-22','DG Road Transport Group','Cap Grt Pri Sec-Cos.',7900000),
('dft-row-1305',1305,'2025-12-09','DG Decarbonisation, Technology & Strategy','Support Services',7833400),
('dft-row-1307',1307,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',7824670),
('dft-row-1309',1309,'2025-12-04','DG Road Transport Group','Cap Grt Pri Sec-Cos.',7805000),
('dft-row-1312',1312,'2025-12-18','DG Corporate Delivery Group','IT Ser Running Costs',7772923),
('dft-row-1343',1343,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',7506539),
('dft-row-1350',1350,'2025-12-04','DG Decarbonisation, Technology & Strategy','IT Ser Running Costs',7425000),
('dft-row-1352',1352,'2025-12-29','DG Public Transport and Local Group','Subsidies Private Se',7418682),
('dft-row-1354',1354,'2025-12-15','DG Public Transport and Local Group','Subsidies Private Se',7404479),
('dft-row-1355',1355,'2025-12-15','DG Public Transport and Local Group','Subsidies Private Se',7395800),
('dft-row-1365',1365,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',7304979),
('dft-row-1373',1373,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',7157598),
('dft-row-1382',1382,'2025-12-02','DG Decarbonisation, Technology & Strategy','Support Services',7109554),
('dft-row-1385',1385,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',7095824),
('dft-row-1386',1386,'2025-12-10','DG Aviation, Maritime & Security Group','Support Services',7092663),
('dft-row-1390',1390,'2025-12-22','DG Corporate Delivery Group','Property Consultancy',7050000),
('dft-row-1394',1394,'2025-12-04','DG Public Transport and Local Group','IT Ser Running Costs',7022602),
('dft-row-1396',1396,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',7008413),
('dft-row-1398',1398,'2025-12-03','DG Road Transport Group','Cap Grt Loc Auth',7000000),
('dft-row-1406',1406,'2025-12-15','DG Public Transport and Local Group','Subsidies Private Se',6960079),
('dft-row-1413',1413,'2025-12-02','DG Road Transport Group','Research',6940689),
('dft-row-1416',1416,'2025-12-31','DG Aviation, Maritime & Security Group','Curr Grt Overseas',6926764),
('dft-row-1469',1469,'2025-12-15','DG Aviation, Maritime & Security Group','Support Services',6524306),
('dft-row-1488',1488,'2025-12-01','DG Decarbonisation, Technology & Strategy','Research Grant-PS',6400000),
('dft-row-1498',1498,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',6301229),
('dft-row-1503',1503,'2025-12-16','DG Road Transport Group','Transport  Consult',6273061),
('dft-row-1508',1508,'2025-12-02','DG Road Transport Group','IT Ser Running Costs',6257251),
('dft-row-1524',1524,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',6142338),
('dft-row-1528',1528,'2025-12-11','DG Road Transport Group','Cap Grt Pri Sec-Cos.',6125000),
('dft-row-1530',1530,'2025-12-15','DG Public Transport and Local Group','Subsidies Private Se',6118871),
('dft-row-1544',1544,'2025-12-15','DG Public Transport and Local Group','Subsidies Private Se',6037763),
('dft-row-1547',1547,'2025-12-23','DG Public Transport and Local Group','Research',6019852),
('dft-row-1552',1552,'2025-12-11','DG Road Transport Group','Support Services',6000000),
('dft-row-1565',1565,'2025-12-23','DG Road Transport Group','IT Ser Running Costs',5903200),
('dft-row-1570',1570,'2025-12-11','DG Rail Services Group','Transport  Consult',5875289),
('dft-row-1578',1578,'2025-12-10','DG Road Transport Group','Cap Grt Loc Auth',5800000),
('dft-row-1583',1583,'2025-12-12','DG Road Transport Group','Maintenance Other',5786000),
('dft-row-1584',1584,'2025-12-11','DG Corporate Delivery Group','Support Services',5783929),
('dft-row-1587',1587,'2025-12-17','DG Road Transport Group','CapGrtPriSec-P&NPISH',5750000),
('dft-row-1596',1596,'2025-12-29','DG Road Transport Group','Cap Grt Loc Auth',5700000),
('dft-row-1608',1608,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',5650054),
('dft-row-1617',1617,'2025-12-22','DG Public Transport and Local Group','Research',5597500),
('dft-row-1634',1634,'2025-12-22','DG Road Transport Group','Research',5526067),
('dft-row-1635',1635,'2025-12-19','DG Public Transport and Local Group','IT Ser Running Costs',5522500),
('dft-row-1638',1638,'2025-12-03','DG Road Transport Group','Cap Grt Loc Auth',5500000),
('dft-row-1639',1639,'2025-12-23','DG Corporate Delivery Group','Property Consultancy',5500000),
('dft-row-1651',1651,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',5456858),
('dft-row-1664',1664,'2025-12-12','DG Corporate Delivery Group','IT Ser Running Costs',5406000),
('dft-row-1669',1669,'2025-12-18','DG Decarbonisation, Technology & Strategy','Research',5388000),
('dft-row-1670',1670,'2025-12-15','DG Public Transport and Local Group','Subsidies Private Se',5383688),
('dft-row-1675',1675,'2025-12-18','DG Corporate Delivery Group','Computer equipment',5325000),
('dft-row-1678',1678,'2025-12-08','DG Rail Services Group','Legal Consultancy',5289550),
('dft-row-1682',1682,'2025-12-23','DG Rail Services Group','Transport  Consult',5268709),
('dft-row-1700',1700,'2025-12-17','DG Road Transport Group','Cap Grt Pri Sec-Cos.',5145000),
('dft-row-1705',1705,'2025-12-11','DG Aviation, Maritime & Security Group','Transport  Consult',5130962),
('dft-row-1724',1724,'2025-12-04','DG Aviation, Maritime & Security Group','IT Ser Running Costs',5049000),
('dft-row-1732',1732,'2025-12-03','DG Road Transport Group','Cap Grt Loc Auth',5000000),
('dft-row-1733',1733,'2025-12-18','DG Road Transport Group','Cap Grt Pri Sec-Cos.',5000000),
('dft-row-1734',1734,'2025-12-29','DG Rail Reform and Strategy Group','Research',5000000),
('dft-row-1736',1736,'2025-12-03','DG Road Transport Group','Cap Grt Loc Auth',4999992),
('dft-row-1745',1745,'2025-12-03','DG Public Transport and Local Group','Research',4975100),
('dft-row-1749',1749,'2025-12-31','DG Rail Services Group','Capital Subs To Tocs',4969235),
('dft-row-1753',1753,'2025-12-23','DG Public Transport and Local Group','Other Professional F',4937730),
('dft-row-1756',1756,'2025-12-22','DG Road Transport Group','Research',4920288),
('dft-row-1757',1757,'2025-12-01','DG Aviation, Maritime & Security Group','Cap Grt NDPBs & CG',4914027),
('dft-row-1761',1761,'2025-12-12','DG Public Transport and Local Group','Research',4899909),
('dft-row-1763',1763,'2025-12-19','DG Aviation, Maritime & Security Group','Curr Grt Other CG Bo',4889762),
('dft-row-1765',1765,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',4870352),
('dft-row-1769',1769,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',4841598),
('dft-row-1773',1773,'2025-12-22','DG Aviation, Maritime & Security Group','Transport  Consult',4820850),
('dft-row-1776',1776,'2025-12-02','DG Road Transport Group','IT Ser Running Costs',4804667),
('dft-row-1778',1778,'2025-12-10','DG Road Transport Group','Research',4800000),
('dft-row-1785',1785,'2025-12-18','DG Decarbonisation, Technology & Strategy','Research',4778300),
('dft-row-1786',1786,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',4774899),
('dft-row-1796',1796,'2025-12-29','DG Rail Services Group','Legal Consultancy',4744455),
('dft-row-1798',1798,'2025-12-19','DG Aviation, Maritime & Security Group','Curr Grt Other CG Bo',4741077),
('dft-row-1802',1802,'2025-12-10','DG Public Transport and Local Group','Other Professional F',4716000),
('dft-row-1817',1817,'2025-12-15','DG Public Transport and Local Group','Subsidies Private Se',4646123),
('dft-row-1843',1843,'2025-12-03','DG Aviation, Maritime & Security Group','Transport  Consult',4613250),
('dft-row-1845',1845,'2025-12-19','DG Decarbonisation, Technology & Strategy','Transport  Consult',4611568),
('dft-row-1847',1847,'2025-12-11','DG Rail Services Group','Transport  Consult',4602376),
('dft-row-1866',1866,'2025-12-15','DG Corporate Delivery Group','Publicity',4545909),
('dft-row-1875',1875,'2025-12-15','DG Public Transport and Local Group','Subsidies Private Se',4522443),
('dft-row-1878',1878,'2025-12-18','DG Aviation, Maritime & Security Group','Support Services',4502581),
('dft-row-1879',1879,'2025-12-23','DG Aviation, Maritime & Security Group','Support Services',4502581),
('dft-row-1886',1886,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',4464961),
('dft-row-1896',1896,'2025-12-18','DG Corporate Delivery Group','Publicity',4430524),
('dft-row-1898',1898,'2025-12-15','DG Aviation, Maritime & Security Group','Support Services',4417651),
('dft-row-1902',1902,'2025-12-24','DG Road Transport Group','Cap Grt Pri Sec-Cos.',4410000),
('dft-row-1903',1903,'2025-12-29','DG Road Transport Group','Cap Grt Loc Auth',4409750),
('dft-row-1906',1906,'2025-12-02','DG Road Transport Group','IT Ser Running Costs',4394375),
('dft-row-1907',1907,'2025-12-29','DG Public Transport and Local Group','Subsidies Private Se',4393208),
('dft-row-1910',1910,'2025-12-12','DG Public Transport and Local Group','Research',4375902),
('dft-row-1912',1912,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',4371456),
('dft-row-1913',1913,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',4370737),
('dft-row-1915',1915,'2025-12-23','DG Public Transport and Local Group','Other Professional F',4357516),
('dft-row-1924',1924,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',4325898),
('dft-row-1942',1942,'2025-12-19','DG Decarbonisation, Technology & Strategy','Legal Consultancy',4271131),
('dft-row-1944',1944,'2025-12-15','DG Public Transport and Local Group','Subsidies Private Se',4266836),
('dft-row-1945',1945,'2025-12-16','DG Aviation, Maritime & Security Group','Transport  Consult',4262489),
('dft-row-1950',1950,'2025-12-15','DG Road Transport Group','Cap Grt Pri Sec-Cos.',4250000),
('dft-row-1951',1951,'2025-12-22','DG Road Transport Group','CapGrtPriSec-P&NPISH',4250000),
('dft-row-1956',1956,'2025-12-04','DG Rail Services Group','TOCSeasnTickts(Pub)',4221759),
('dft-row-1957',1957,'2025-12-05','DG Aviation, Maritime & Security Group','Recruitment',4220500),
('dft-row-1958',1958,'2025-12-02','DG Road Transport Group','IT Ser Running Costs',4220000),
('dft-row-1964',1964,'2025-12-30','DG Road Transport Group','Research',4200000),
('dft-row-1966',1966,'2025-12-02','DG Rail Services Group','Financial Consultanc',4194688),
('dft-row-1972',1972,'2025-12-03','DG Rail Services Group','Legal Consultancy',4177560),
('dft-row-1982',1982,'2025-12-12','DG Decarbonisation, Technology & Strategy','Research',4140000),
('dft-row-1983',1983,'2025-12-01','DG Corporate Delivery Group','Childcare Voucher Co',4137500),
('dft-row-1990',1990,'2025-12-08','DG Corporate Delivery Group','Electricity',4112979),
('dft-row-1997',1997,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',4086263),
('dft-row-2002',2002,'2025-12-17','DG Rail Reform and Strategy Group','Legal Consultancy',4069080),
('dft-row-2008',2008,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',4048462),
('dft-row-2013',2013,'2025-12-29','DG Road Transport Group','Cap Grt Loc Auth',4032000),
('dft-row-2019',2019,'2025-12-02','DG Road Transport Group','CapGrtPriSec-P&NPISH',4000000),
('dft-row-2020',2020,'2025-12-08','DG Road Transport Group','CapGrtPriSec-P&NPISH',4000000),
('dft-row-2021',2021,'2025-12-10','DG Rail Reform and Strategy Group','Research',4000000),
('dft-row-2022',2022,'2025-12-11','DG Road Transport Group','CapGrtPriSec-P&NPISH',4000000),
('dft-row-2037',2037,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',3966163),
('dft-row-2038',2038,'2025-12-11','DG Corporate Delivery Group','Support Services',3960677),
('dft-row-2039',2039,'2025-12-11','DG Corporate Delivery Group','Support Services',3960677),
('dft-row-2040',2040,'2025-12-11','DG Corporate Delivery Group','Support Services',3960677),
('dft-row-2041',2041,'2025-12-12','DG Corporate Delivery Group','Support Services',3960677),
('dft-row-2065',2065,'2025-12-11','DG Corporate Delivery Group','Water',3910585),
('dft-row-2068',2068,'2025-12-19','DG Aviation, Maritime & Security Group','L&B Excl Dwellings',3896958),
('dft-row-2071',2071,'2025-12-30','DG Rail Services Group','Secondments',3890983),
('dft-row-2082',2082,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',3845650),
('dft-row-2083',2083,'2025-12-02','DG Road Transport Group','IT Ser Running Costs',3843000),
('dft-row-2086',2086,'2025-12-04','DG Corporate Delivery Group','Agency Staff Costs',3833405),
('dft-row-2092',2092,'2025-12-01','DG Rail Services Group','Transport  Consult',3816960),
('dft-row-2097',2097,'2025-12-19','DG Rail Reform and Strategy Group','Transport  Consult',3785600),
('dft-row-2112',2112,'2025-12-11','DG Rail Reform and Strategy Group','Translation Services',3745011),
('dft-row-2114',2114,'2025-12-18','DG Decarbonisation, Technology & Strategy','Legal Consultancy',3738133),
('dft-row-2115',2115,'2025-12-03','DG Corporate Delivery Group','Rent - L&B (non-PFI)',3725959),
('dft-row-2116',2116,'2025-12-04','DG Corporate Delivery Group','Rent - L&B (non-PFI)',3725959),
('dft-row-2117',2117,'2025-12-24','DG Corporate Delivery Group','Rent - L&B (non-PFI)',3725959),
('dft-row-2123',2123,'2025-12-23','DG Road Transport Group','IT Ser Running Costs',3695000),
('dft-row-2136',2136,'2025-12-03','DG Public Transport and Local Group','CurrGrt Las in AEF/A',3635400),
('dft-row-2156',2156,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',3598204),
('dft-row-2168',2168,'2025-12-16','DG Corporate Delivery Group','Building Service Cha',3568105),
('dft-row-2169',2169,'2025-12-03','DG Decarbonisation, Technology & Strategy','Research Grant-PS',3566400),
('dft-row-2182',2182,'2025-12-02','DG Road Transport Group','IT Ser Running Costs',3527500),
('dft-row-2188',2188,'2025-12-15','DG Corporate Delivery Group','Agency Staff Costs',3512818),
('dft-row-2191',2191,'2025-12-02','DG Road Transport Group','CapGrtPriSec-P&NPISH',3500000),
('dft-row-2192',2192,'2025-12-02','DG Road Transport Group','Services prov by OGD',3500000),
('dft-row-2193',2193,'2025-12-11','DG Road Transport Group','CapGrtPriSec-P&NPISH',3500000),
('dft-row-2194',2194,'2025-12-11','DG Road Transport Group','CapGrtPriSec-P&NPISH',3500000),
('dft-row-2195',2195,'2025-12-12','DG Road Transport Group','CapGrtPriSec-P&NPISH',3500000),
('dft-row-2196',2196,'2025-12-17','DG Road Transport Group','CapGrtPriSec-P&NPISH',3500000),
('dft-row-2204',2204,'2025-12-02','DG Road Transport Group','IT Ser Running Costs',3474485),
('dft-row-2210',2210,'2025-12-11','DG Road Transport Group','IT Consultancy',3457669),
('dft-row-2214',2214,'2025-12-11','DG Road Transport Group','IT Consultancy',3438906),
('dft-row-2218',2218,'2025-12-23','DG Corporate Delivery Group','Management Consultan',3420500),
('dft-row-2234',2234,'2025-12-04','DG Rail Services Group','TOCOpCosts(Pub)',3372225),
('dft-row-2244',2244,'2025-12-17','DG Road Transport Group','CapGrtPriSec-P&NPISH',3322002),
('dft-row-2247',2247,'2025-12-15','DG Public Transport and Local Group','Training',3315824),
('dft-row-2261',2261,'2025-12-19','DG Public Transport and Local Group','IT Ser Running Costs',3274750),
('dft-row-2269',2269,'2025-12-12','DG Corporate Delivery Group','Prog&ProjMgmt Consul',3259350),
('dft-row-2273',2273,'2025-12-09','DG Road Transport Group','Research',3251500),
('dft-row-2274',2274,'2025-12-17','DG Road Transport Group','Cap Grt Pri Sec-Cos.',3250000),
('dft-row-2293',2293,'2025-12-19','DG Public Transport and Local Group','Research',3194438),
('dft-row-2306',2306,'2025-12-16','DG Aviation, Maritime & Security Group','Research',3165329),
('dft-row-2309',2309,'2025-12-23','DG Corporate Delivery Group','Medical Advisory Ser',3160700),
('dft-row-2323',2323,'2025-12-24','DG Corporate Delivery Group','Car Hire and Leasing',3123508),
('dft-row-2337',2337,'2025-12-03','DG Decarbonisation, Technology & Strategy','Training',3095050),
('dft-row-2345',2345,'2025-12-04','DG Aviation, Maritime & Security Group','IT Ser Running Costs',3060000),
('dft-row-2351',2351,'2025-12-03','DG Decarbonisation, Technology & Strategy','Training',3050000),
('dft-row-2359',2359,'2025-12-12','DG Corporate Delivery Group','Prog&ProjMgmt Consul',3036168),
('dft-row-2364',2364,'2025-12-23','DG Rail Services Group','Management Consultan',3017599),
('dft-row-2372',2372,'2025-12-04','DG Road Transport Group','CapGrtPriSec-P&NPISH',3000000),
('dft-row-2373',2373,'2025-12-08','DG Road Transport Group','CapGrtPriSec-P&NPISH',3000000),
('dft-row-2374',2374,'2025-12-10','DG Rail Reform and Strategy Group','IT Ser Running Costs',3000000),
('dft-row-2375',2375,'2025-12-15','DG Road Transport Group','CurrGrtPriSec-P&NPIS',3000000),
('dft-row-2376',2376,'2025-12-24','DG Road Transport Group','CapGrtPriSec-P&NPISH',3000000),
('dft-row-2377',2377,'2025-12-29','DG Decarbonisation, Technology & Strategy','Research',3000000),
('dft-row-2383',2383,'2025-12-04','DG Corporate Delivery Group','Building Service Cha',2995780),
('dft-row-2397',2397,'2025-12-04','DG Road Transport Group','Cap Grt Pri Sec-Cos.',2975000),
('dft-row-2412',2412,'2025-12-12','DG Corporate Delivery Group','Prog&ProjMgmt Consul',2948400),
('dft-row-2425',2425,'2025-12-02','DG Rail Reform and Strategy Group','Transport  Consult',2923200),
('dft-row-2427',2427,'2025-12-11','DG Corporate Delivery Group','IT Ser Running Costs',2919300),
('dft-row-2435',2435,'2025-12-03','DG Decarbonisation, Technology & Strategy','Research',2891088),
('dft-row-2443',2443,'2025-12-29','DG Public Transport and Local Group','Subsidies Private Se',2865342),
('dft-row-2450',2450,'2025-12-03','DG Aviation, Maritime & Security Group','Travel Expenses UK',2836686),
('dft-row-2468',2468,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',2798609),
('dft-row-2470',2470,'2025-12-10','DG Rail Reform and Strategy Group','Research',2798300),
('dft-row-2502',2502,'2025-12-11','DG Corporate Delivery Group','IT Ser Running Costs',2744640),
('dft-row-2510',2510,'2025-12-15','DG Road Transport Group','Legal Consultancy',2729605),
('dft-row-2522',2522,'2025-12-19','DG Corporate Delivery Group','Agency Staff Costs',2713144),
('dft-row-2530',2530,'2025-12-03','DG Decarbonisation, Technology & Strategy','Minor Developments',2700000),
('dft-row-2538',2538,'2025-12-16','DG Aviation, Maritime & Security Group','Support Services',2684536),
('dft-row-2551',2551,'2025-12-29','DG Road Transport Group','CurrGrt LAs out AEF/',2666700),
('dft-row-2558',2558,'2025-12-12','DG Aviation, Maritime & Security Group','Support Services',2647773),
('dft-row-2563',2563,'2025-12-04','DG Rail Services Group','TOCSeasnTickts(Pub)',2637016),
('dft-row-2568',2568,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',2625026),
('dft-row-2569',2569,'2025-12-18','DG Decarbonisation, Technology & Strategy','Training',2619350),
('dft-row-2571',2571,'2025-12-02','DG Corporate Delivery Group','Agency Staff Costs',2617862),
('dft-row-2574',2574,'2025-12-22','DG Rail Services Group','Financial Consultanc',2609000),
('dft-row-2582',2582,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',2591375),
('dft-row-2615',2615,'2025-12-10','DG Rail Services Group','Financial Consultanc',2516500),
('dft-row-2623',2623,'2025-12-18','DG Rail Services Group','Research',2504625),
('dft-row-2626',2626,'2025-12-10','DG Public Transport and Local Group','Subsidies Private Se',2501982);
INSERT INTO portfolio_v3_chronos.batch VALUES(0,'dft-baseline-2025-12','3f7cc785878163a0d544127131f650427bd69e979dcaa631f596bd85a7b2c77b','PUBLIC_SOURCE_BASELINE','2026-04-30T00:00:00Z');
INSERT INTO portfolio_v3_chronos.head VALUES(true,0);
INSERT INTO portfolio_v3_chronos.revision SELECT event_id,0,NULL,source_ordinal,effective_on,account,amount_pence,false FROM portfolio_v3_chronos.source_row;
INSERT INTO portfolio_v3_chronos.daily_balance SELECT account,effective_on,count(*)::integer,sum(amount_pence)::bigint FROM portfolio_v3_chronos.source_row GROUP BY account,effective_on;
INSERT INTO portfolio_v3_chronos.account_digest SELECT 0,account,portfolio_v3_chronos.current_digest(account) FROM (SELECT DISTINCT account FROM portfolio_v3_chronos.source_row) q;
SELECT portfolio_v3_chronos.audit_head();
SELECT portfolio_v3_chronos.apply_batch('curated-overlay-001',0,'2026-05-01T00:00:00Z','[{"event_id":"dft-row-2","op":"update","effective_on":"2025-12-30","account":"DG Road Transport Group","amount_pence":47000001000},{"event_id":"dft-row-3","op":"update","effective_on":"2025-12-09","account":"DG Road Transport Group","amount_pence":26729500000},{"event_id":"dft-row-6","op":"delete"},{"event_id":"synthetic-late-one","op":"insert","effective_on":"2025-12-01","account":"DG Road Transport Group","amount_pence":2500123}]'::jsonb,'SYNTHETIC_RESTATEMENT');
SELECT portfolio_v3_chronos.audit_head();
