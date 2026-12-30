"""Fresh exact same fixture profile; no claim about old historical measurements."""
import importlib.util,json,pathlib,statistics,sys,time,tempfile
HERE=pathlib.Path(__file__).parent

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
old=load('baseline',HERE/'engine.original.py');new=load('patched',HERE.parent/'engine.py')
N=100_000; SEED=812; RUNS=3
row={'op':'insert','id':N+1000,'account':3,'day':0,'amount_cents':12345};results={}
for mode,module in [('original',old),('patched_full',new),('patched_deferred',new),('patched_affected',new)]:
    runs=[]
    for _ in range(RUNS):
        tmp=tempfile.TemporaryDirectory();w=module.Warehouse(str(pathlib.Path(tmp.name)/"warehouse.sqlite3"),n=N,seed=SEED)
        mode_actual=w.db.execute("PRAGMA journal_mode=WAL").fetchone()[0];w.db.execute("PRAGMA synchronous=FULL");assert mode_actual=="wal" and w.db.execute("PRAGMA synchronous").fetchone()[0]==2
        t=time.perf_counter()
        rec=w.apply([row],strategy='incremental',**({'verify_mode':'affected' if mode.endswith('affected') else 'deferred' if mode.endswith('deferred') else 'full'} if mode.startswith('patched') else {}))
        end=round((time.perf_counter()-t)*1000,3)
        out={'end_to_end_ms':end,'candidate_ms':rec['candidate']['wall_ms'],'full_oracle_candidate_measure_ms':rec['full'].get('wall_ms'),'source_sha256':rec['source_sha256'],'feature_sha256':rec['feature_sha256'],'oracle_sha256':rec['oracle_sha256'],'verified_at_commit':rec['equal'],'profile':rec.get('profile')}
        if mode.endswith(('deferred','affected')):
            t=time.perf_counter();audit=w.audit();out['separate_audit_ms']=round((time.perf_counter()-t)*1000,3);out['audit_result']=audit['result'];assert audit['result']=='PASS'
            if mode.endswith('affected'):
                assert rec['source_sha256'] is None and rec['feature_sha256'] is None;out['global_sha_omitted_at_commit']=True;out['source_sha256']=audit['source_sha256'];out['feature_sha256']=audit['feature_sha256'];out['ordered_source_root']=rec['source_account_root'];out['ordered_feature_root']=rec['feature_account_root']
        else: assert rec['equal']
        runs.append(out);w.close();tmp.cleanup()
    results[mode]=runs
assert len({r['source_sha256'] for x in results.values() for r in x})==1
assert len({r['feature_sha256'] for x in results.values() for r in x})==1
medians={k:{field:round(statistics.median(x[field] for x in rs if x.get(field) is not None),3) for field in ('end_to_end_ms','candidate_ms','full_oracle_candidate_measure_ms','separate_audit_ms') if any(x.get(field) is not None for x in rs)} for k,rs in results.items()}
for k,rs in results.items():
    if rs[0]['profile']:medians[k]['stages']={f:round(statistics.median(x['profile'][f] for x in rs),3) for f in rs[0]['profile']}
print(json.dumps({'scope':'Python/SQLite file-backed WAL synchronous=FULL local 100k synthetic events, one late insert, 3 fresh repeats per mode, excludes initialization; candidate/oracle measure uses existing tracemalloc. No hosted throughput or historical performance claim. Deferred and touched-account verification are not equivalent to immediate whole-ledger detection; affected mode obtains legacy global SHA only after timed commit during independent audit.','events':N,'seed':SEED,'operation':row,'medians_ms':medians,'runs':results},indent=2))
