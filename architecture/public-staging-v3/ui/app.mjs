import {validateEvidence, requestTracker} from './evidence-checks.mjs';
const PUBLIC_ANON = '__PUBLIC_ANON_KEY__';
const app=document.body.dataset.study;
const $=id=>document.getElementById(id);
const control=$('view'),run=$('run'),status=$('server-status'),result=$('result');
const node=(tag,text,cls)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=String(text);if(cls)e.className=cls;return e};
const counts=x=>typeof x==='number'?x.toLocaleString('en-AU'):String(x??'—');
function money(minor) {
  try {const n=BigInt(minor),v=n<0n?-n:n;return (n<0n?'−':'')+'£'+(v/100n).toLocaleString('en-AU')+'.'+(v%100n).toString().padStart(2,'0')} catch{return 'Unavailable'}
}
function metrics(rows) {
 const grid=node('div',undefined,'metric-grid');
 for(const [label,value] of rows){const card=node('div',undefined,'metric-card');card.append(node('strong',value),node('span',label));grid.append(card)}
 return grid;
}
function table(title,headers,rows) {
 const wrap=node('div',undefined,'table-wrap'),t=node('table',undefined,'rows'),head=node('thead'),row=node('tr');
 for(const v of headers)row.append(node('th',v));head.append(row);t.append(head);const body=node('tbody');
 for(const values of rows){const tr=node('tr');for(const v of values)tr.append(node('td',v??'—'));body.append(tr)}t.append(body);wrap.append(t);
 result.append(node('h3',title),wrap);
}
function raw(data){const d=node('details'),s=node('summary','Inspect exact server response'),p=node('pre',JSON.stringify(data,null,2));d.append(s,p);result.append(d)}
function text(v){return typeof v==='string'?v:v===null||v===undefined?'—':JSON.stringify(v)}
function chronos(data){
 if(data.study!=='DataChronos v3'||!data.summary||data.currency!=='GBP')throw Error('Unexpected server data');
 const s=data.summary;
 result.append(node('h2',data.view==='baseline'?'Published baseline':'Synthetic corrected view'),metrics([
 ['Total · exact integer pence',money(s.amount_pence)],['Events',counts(s.events)],['Effective days / account keys',counts(s.daily_keys)],['Source version',counts(data.version)]
 ]),node('p','Effective through '+data.effective_through+' · known at '+data.recorded_at,'muted'),node('p',data.scope));
 table('Daily ledger totals',['Effective date','Rows','Amount'],(s.daily_totals??[]).map(v=>[v.effective_on,counts(v.events),money(v.amount_pence)]));
 table('Rebuild and integrity audit',['Version','Mismatch keys','Incorrect digests','Disposition'],(data.audit??[]).map(v=>[v.version,v.mismatched_keys,v.incorrect_digests,text(v.result)]));
}
const atlasStatus={
 REPEATED_ONE_MINIMAL_LOCAL_FIXTURE:'Tested repair set where each repair mattered',
 REPEATED_ORDERED_SEQUENCE:'Tested recovery sequence',
 NO_FAILURE_OBSERVED:'No failure observed',
 REVIEW:'Review required',
 PROVIDER_FINAL_ATTRIBUTION:'Provider’s reported attribution',
 SUCCESS:'All repeated trials restored service',
 FAILURE:'All repeated trials failed',
 UNCERTAIN:'Mixed outcomes'
};
const atlasLabel=value=>atlasStatus[value]??'Review recorded evidence';
function atlas(data){
 if(data.schema_version!=='portfolio-v3-atlas/1'||data.health?.database_read!==true||data.health?.all_replay_checks_pass!==true)throw Error('Server evidence unavailable');
 const runs=data.audit_outcomes??[],last=runs.at(-1),r=last?.result??{};
 result.append(node('h2',data.incident.title),metrics([
 ['Persisted replay disposition',atlasLabel(last?.status??r.status??'REVIEW')],['Recorded outcomes',counts(data.health.audit_count)],['Observed signals',counts(data.health.observation_count)],['Independent database replay','PASS']
 ]),node('p',data.limits,'muted'));
 if(r.executions!==undefined)result.append(metrics([['Recorded local executions',counts(r.executions)],['Declared trial budget',counts(r.max_executions)],['Tested repair set',text(r.one_minimal??null)]]));
 if(data.incident.case==='masked-chain')result.append(node('p',
  'Two visible failures (s02 and s14) initially mask a third (s04). The recorded trial restores all four routes; each selected repair is needed relative to that tested set. No global minimum is claimed.'));
 table('Versioned audit outcomes',['As-of time','Disposition','Engine'],runs.map(x=>[x.as_of,atlasLabel(x.status),x.engine_version]));
 if(Array.isArray(r.trial_groups))table('Recorded intervention trials',['Repair or order','Successful / repeated','Outcome'],r.trial_groups.map(x=>[text(x.repairs??x.order),counts(x.successes)+' / '+counts(x.repeats),atlasLabel(x.state)]));
 result.append(node('p','The database rechecks persisted experiments. Live local service processes are not restarted by this public page.','muted'));
}
function register(data){
 if(data.mode!=='CURATED_PERSISTED_POSTGRES_PUBLIC_RESEARCH'||!Array.isArray(data.cases))throw Error('Unexpected server data');
 const cases=data.cases;result.append(node('h2','Evidence-first review'),metrics([['Curated records',counts(cases.length)],['Current disposition',data.status],['Official source excerpts',counts(data.anchors?.length)],['Actual independent reviewers','None recorded']]),node('p',data.scope,'muted'));
 for(const c of cases){const d=node('details'),name=node('summary',c.id+' · '+c.status);d.append(name,node('p',c.reason??'Review required'));
  const facts=node('div',undefined,'facts');for(const [field,f] of Object.entries(c.facts??{})){const card=node('article');card.append(node('strong',field),node('p','Proposed '+text(f.value??f.proposed_value)+' · '+text(f.confirmed_by??'unconfirmed'),'muted'));const leaf=c.proof_trace?.leaves?.find(x=>x.field===field);card.append(node('p','Truth: '+text(leaf?.truth)+' · UTF-8 byte range '+text(leaf?.byte_start)+'–'+text(leaf?.byte_end),'muted'));const span=f.text_span;card.append(node('p',text(span?.text??span??'No supporting quote'),'quote'));facts.append(card)}d.append(facts);result.append(d)}
 if(data.modelEvidence)result.append(node('h3','Recorded offline model evidence'),node('p','Open the exact response to inspect the immutable model report and source hashes. No live model inference is claimed.','muted'));
 result.append(node('p',data.confirmation??'No real adverse decision is permitted.','muted'));
}
const tracker = requestTracker();
control.addEventListener('change', () => {
  tracker.invalidate();
  run.disabled=false;
  result.replaceChildren();
  status.className='status';
  status.textContent='Selection changed. Run the review to see this case.';
});
async function load(){
 const selected=control.value, current=tracker.begin(selected);
 run.disabled=true;
 status.className='status';
 status.textContent='Checking the selected evidence…';
 result.replaceChildren();
 try{
 const params=new URLSearchParams();if(app==='chronos')params.set('view',control.value);if(app==='atlas')params.set('case',control.value);
 const path='https://cqxtkeflcmydwdtkkjwh.supabase.co/functions/v1/portfolio-v3/'+app+(params.size?'?'+params:'');
 const response=await fetch(path,{cache:'no-store',signal:AbortSignal.timeout(20000),headers:{Accept:'application/json',apikey:PUBLIC_ANON,Authorization:'Bearer '+PUBLIC_ANON}});
 if(!response.ok)throw Error('Staging backend returned '+response.status);
 const data=await response.json();
 if(!current(control.value))return;
 const check=validateEvidence(app,selected,data);
 if(app==='chronos')result.append(node('p','Change from published baseline · '+money(check.change),'muted'));
 if(app==='register')result.append(node('p',check.pending+' fictional examples await confirmation. Expand a case to inspect its source and missing facts.','muted'));
 if(app==='atlas' && check.disposition==='REVIEW')result.append(node('p','The replay was consistent. The evidence still falls short of a diagnosis.','muted'));
 ({chronos,atlas,register}[app])(data);
 raw(data);
 status.className='status pass';
 status.textContent='LIVE SERVER RESPONSE · persisted staging evidence';
 }catch(e){
  if(!current(control.value))return;
  status.className='status hold';
  status.textContent='Evidence unavailable or inconsistent. No decision shown.';
  result.replaceChildren(node('p',e.message,'muted'));
 }finally{if(current(control.value))run.disabled=false}
}
run.addEventListener('click',load);
