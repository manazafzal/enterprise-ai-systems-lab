"""Native PostgreSQL property test and independently signed checkpoint (local synthetic data only)."""
import base64,collections,hashlib,json,os,pathlib,random,subprocess,tempfile,time
import test_postgres as test
HERE=pathlib.Path(__file__).resolve().parent

def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode('utf-8')
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
def checkpoint_state():
    result=json.loads(test.run("""SELECT jsonb_build_object('head',h.version,'source_hash',(SELECT data->>'source_sha256' FROM portfolio_v3_chronos.manifest WHERE singleton),'accounts',(SELECT jsonb_agg(x ORDER BY x->>'account') FROM (SELECT DISTINCT ON(account) jsonb_build_object('account',account,'version',version,'digest',digest) x,account FROM portfolio_v3_chronos.account_digest WHERE version<=h.version ORDER BY account,version DESC) q),'batches',(SELECT jsonb_agg(jsonb_build_object('version',version,'request_hash',request_hash,'kind',kind,'recorded_at',recorded_at) ORDER BY version) FROM portfolio_v3_chronos.batch WHERE version<=h.version)) FROM portfolio_v3_chronos.head h WHERE singleton;"""))
    return {'format':'DATA_CHRONOS_EXTERNAL_CHECKPOINT_V1','head':result['head'],'source_hash':result['source_hash'],'rolling_account_root':digest(result['accounts']),'batch_chain_root':digest(result['batches']),'accounts':result['accounts'],'batch_count':len(result['batches']),'scope':'Local fixture checkpoint; public key must be pinned independently, not trusted from the database.'}
def command(*args):return subprocess.run(args,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE).stdout

def signature_checkpoint(work):
    private=work/'private.pem';public=work/'public.pem';msg=work/'checkpoint.json';sig=work/'checkpoint.sig'
    command('openssl','genpkey','-algorithm','ED25519','-out',str(private));command('openssl','pkey','-in',str(private),'-pubout','-out',str(public))
    msg.write_bytes(canonical(checkpoint_state()));command('openssl','pkeyutl','-sign','-rawin','-inkey',str(private),'-in',str(msg),'-out',str(sig));private.unlink()
    return msg,public,sig

def verify_signature(msg,pub,sig):
    return subprocess.run(['openssl','pkeyutl','-verify','-rawin','-pubin','-inkey',str(pub),'-in',str(msg),'-sigfile',str(sig)],capture_output=True).returncode==0

def model_daily(state):
    accum=collections.defaultdict(lambda:[0,0]);
    for e in state.values():
        k=(e['account'],e['effective_on']);accum[k][0]+=1;accum[k][1]+=e['amount_pence']
    return {k:tuple(v) for k,v in accum.items()}
def row_map(table):
    raw=test.run('SELECT coalesce(jsonb_agg(to_jsonb(q)),\'[]\') FROM (SELECT account,effective_on,event_count,amount_pence FROM '+table+' ORDER BY account,effective_on) q;')
    return {(x['account'],x['effective_on']):(int(x['event_count']),int(x['amount_pence'])) for x in json.loads(raw)}

def main():
    fixture=json.loads((HERE/'curated.json').read_text());overlay=json.loads((HERE/'synthetic-corrections.json').read_text()); state={r['event_id']:r.copy() for r in fixture['rows']}
    for e in overlay:
        if e['op']=='delete':state.pop(e['event_id'])
        else:state[e['event_id']]=e.copy()
    account_list=sorted({r['account'] for r in fixture['rows']});base_before=canonical(test.query('baseline'));corrected_before=canonical(test.query('corrected'))
    assert test.head()==1 and model_daily(state)==row_map('portfolio_v3_chronos.daily_balance')
    # Export and pin external proof independently of the DB. Restore older snapshot simulation uses separate DB.
    with tempfile.TemporaryDirectory(prefix='chronos-anchor-') as tmp:
        msg,pub,sig=signature_checkpoint(pathlib.Path(tmp));assert verify_signature(msg,pub,sig)
        anchor=json.loads(msg.read_bytes());assert anchor==checkpoint_state()
        # Test one byte change in a copy fails signature verification.
        changed=pathlib.Path(tmp)/'changed.json';changed.write_bytes(msg.read_bytes()+b' ');assert not verify_signature(changed,pub,sig)
        original=test.DB
        try:
            test.DB=os.environ['PGOLDERDB']; assert json.loads(test.run('SELECT portfolio_v3_chronos.audit_head();'))['status']=='PASS';old=checkpoint_state()
            assert old['head']==0 and anchor['head']==1 and anchor!=old and anchor['batch_chain_root']!=old['batch_chain_root']
        finally:test.DB=original
        (HERE/'checkpoint.json').write_bytes(msg.read_bytes())
        (HERE/'checkpoint-public.pem').write_bytes(pub.read_bytes())
        (HERE/'checkpoint-signature.b64').write_text(base64.b64encode(sig.read_bytes()).decode()+'\n')
        pubhash=hashlib.sha256(pub.read_bytes()).hexdigest()
    # Train no models; randomized model-based property test of actual SQL changes.
    rng=random.Random(71915);model_times=[];operations=0
    for step in range(10):
        # Fifty distinct existing IDs plus fifty newly invented synthetic IDs each batch.
        changed=rng.sample(sorted(state),50);batch=[]
        for eid in changed[:25]:
            batch.append({'event_id':eid,'op':'update','account':rng.choice(account_list),'effective_on':f'2025-12-{rng.randint(1,31):02}','amount_pence':rng.randint(-50000,50000)})
        for eid in changed[25:]:batch.append({'event_id':eid,'op':'delete'})
        for j in range(50):batch.append({'event_id':f'synthetic-prop-{step}-{j}','op':'insert','account':rng.choice(account_list),'effective_on':f'2025-12-{rng.randint(1,31):02}','amount_pence':rng.randint(-50000,50000)})
        rng.shuffle(batch); parent=1+step;known=f'2026-05-{2+step:02}T00:00:00Z';t=time.perf_counter()
        assert json.loads(test.run(test.apply(f'model-batch-{step:03}',parent,known,batch)))['version']==parent+1
        for e in batch:
            if e['op']=='delete':state.pop(e['event_id'])
            else:state[e['event_id']]=e.copy()
        operations+=len(batch);expected=model_daily(state)
        assert expected==row_map('portfolio_v3_chronos.daily_balance')
        assert expected==row_map(f"portfolio_v3_chronos.full_rebuild('{known}','2025-12-31')")
        audit=json.loads(test.run('SELECT portfolio_v3_chronos.audit_head();'));assert audit['status']=='PASS' and audit['mismatched_keys']==0 and audit['incorrect_digests']==0
        model_times.append(round((time.perf_counter()-t)*1000,3))
    assert operations==1000 and test.head()==11
    assert canonical(test.query('baseline'))==base_before and canonical(test.query('corrected'))==corrected_before
    assert test.run('SELECT count(*) FROM portfolio_v3_chronos.batch WHERE version>(SELECT version FROM portfolio_v3_chronos.head WHERE singleton);')=='0'
    assert test.run("SELECT count(*) FROM portfolio_v3_chronos.revision r WHERE r.version>1 AND r.event_id NOT LIKE 'synthetic-prop-%' AND r.supersedes_version IS NULL;")=='0'
    report={'scope':'Native local PostgreSQL property test over official public baseline plus synthetic restatements; no customer data and no hosted certification. Source archived immutable. Independent external Ed25519 checkpoint with ephemeral erased key; public key requires separate pin. Restored older DB simulation has passing internal audit but fails external signed checkpoint.','seed':71915,'operations':operations,'batches':10,'checks_per_batch':['independent Python fold vs incremental materialization','independent Python fold vs full SQL window reconstruction','native audit zero discrepancies'],'end_batch_version':test.head(),'batch_end_to_end_ms':model_times,'historical_views_byte_identical':True,'orphan_batches':0,'external_checkpoint':{'head':anchor['head'],'restored_older_head':old['head'],'signature_verified':True,'tampered_signature_rejected':True,'older_internal_audit':'PASS','older_anchor_match':False,'public_key_sha256':pubhash,'rolling_account_root':anchor['rolling_account_root'],'batch_chain_root':anchor['batch_chain_root']}}
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
