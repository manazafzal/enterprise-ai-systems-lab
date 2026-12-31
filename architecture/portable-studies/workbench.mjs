import examples from './inputs.mjs';
import {renewal,trace} from './engines.mjs';
import {allocate} from './allocation.mjs';
const $=id=>document.getElementById(id);
const id=document.body.dataset.app, form=$('form'), list=$('case'), result=$('result');
const choices=examples[id], defaults={contractops:'retro','dispute-trace':'window-open','revenue-reconcile':'split_receipts'};
const descriptions={
  'retro':'Late correction','basic':'Original contract','partial':'Notice amended','draft':'Unsigned draft',
  'scopewrong':'Parent from another contract','conflict':'Conflicting notices','expired':'Expired amendment',
  'ownertransfer':'Owner changed','unsupported':'Unclear notice period','orphan':'Missing parent',
  'revoked':'Owner amendment','leap':'Leap year','future':'Future renewal',
  'audit-route-missing':'Missing procedure route','audit-after-handoff':'New request after handoff',
  'audit-latest-boundary':'Exact window boundary','audit-late-reply':'Late reply resets the clock',
};
const readable=s=>s.replaceAll('_',' ').replaceAll('-',' ').toLowerCase().replace(/^./,c=>c.toUpperCase());
function add(parent,tag,text,cls='') {
  const el=document.createElement(tag);
  el.textContent=text;
  if(cls)el.className=cls;
  parent.append(el);
  return el;
}
for(const name of Object.keys(choices)){
  const opt=add(list,'option',descriptions[name]||readable(name));
  opt.value=name;
  opt.defaultSelected=name===defaults[id];
}
function reset() {
  result.replaceChildren();
  add(result,'h2','Ready to compare');
  add(result,'p','Choose an example and run the check. Changes clear the previous result.');
  $('inputs').textContent=JSON.stringify(choices[list.value],null,2);
}
function row(label,value){
  const p=add(result,'div','','fact');
  add(p,'span',label);add(p,'strong',String(value));
}
function output(summary,details) {
  const d=add(result,'details','');
  add(d,'summary',summary);
  add(d,'pre',JSON.stringify(details,null,2));
}
function explain(r) {
  const safe=r.decision==='PROPOSE_REVIEW'||r.decision==='MONITOR'||r.decision==='CUSTOMER_CONFIRMED';
  add(result,'p','Result · '+list.selectedOptions[0].textContent,'label');
  add(result,'h2',readable(r.decision),safe?'success':'check');
  if(id==='contractops'){
    add(result,'p',r.reason);
    if(r.deadline){
      row('Notice deadline',r.deadline);row('Days to notice',r.days);row('Owner',r.owner);
      for (const [field,x] of Object.entries(r.fields))row(readable(field)+' source',x.id+' · '+x.value);
    }
  }else if(id==='revenue-reconcile'){
    const reasons={AMBIGUOUS_ALLOCATION:'Two different assignments fit the same records. A reviewer must resolve the ambiguity.',
      UNIQUE_EXACT_ALLOCATION:'One allocation fits all the quantities, prices and references. It still needs review.',
      SEARCH_BUDGET_EXHAUSTED:'The search stopped before it could establish a unique answer. Increase the search limit to compare.',
      INSUFFICIENT_GLOBAL_CAPACITY:'Together the invoices demand more than the eligible receipts can cover.',
      NO_ELIGIBLE_RECEIPT:'No linked receipt meets the invoice scope and net unit price.'};
    add(result,'p',reasons[r.reason]||readable(r.reason)+'. Check the source lines before proceeding.');
    row('Search nodes visited',r.reason==='SEARCH_BUDGET_EXHAUSTED'?r.nodes-1:r.nodes);
    if(r.allocation)for(const [invoice,receipts] of Object.entries(r.allocation))
      for(const [receipt,units] of Object.entries(receipts))row(invoice+' ← '+receipt,units+' units');
    if(r.alternatives)output('Compare two feasible allocations',r.alternatives);
  }else{
    add(result,'p',r.reason);
    row('Recorded CRM state',readable(r.crm));
    row('Review outcome',readable(r.review));
    if(r.windowEnds){row('Window closes',r.windowEnds);row('Observed through',r.observedThrough);}
    const timeline=add(result,'ol','','timeline');
    for(const e of choices[list.value].events)add(timeline,'li',readable(e.kind)+' · '+e.at.replace('T',' ').replace('Z',' UTC'));
  }
  output('Inspect calculation',r);
  add(result,'p','Computed in this browser · fictional inputs · no receipt stored or signed','scope');
}
function run() {
  const data=choices[list.value];
  if(id==='contractops')return renewal(data,$('effective').value,$('known').value,$('today').value);
  if(id==='dispute-trace')return trace(data,Number($('hours').value));
  return allocate(data,Number($('limit').value));
}
form.addEventListener('input',reset);
form.addEventListener('change',reset);
form.addEventListener('reset',()=>queueMicrotask(reset));
form.addEventListener('submit',e=>{
  e.preventDefault();
  result.replaceChildren();
  try{explain(run());}catch(err){
    result.replaceChildren();
    add(result,'h2','Check the inputs');add(result,'p',err.message);
  }
  if(matchMedia('(max-width: 760px)').matches)result.scrollIntoView({block:'start'});
});
list.disabled=false;
$('run').disabled=false;
reset();
