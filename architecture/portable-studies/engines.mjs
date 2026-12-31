// These narrow runners accept prevalidated public examples from export.py.
// No user uploads or server authorisation decisions. No remote calls or writes.
const day = 86400000;
function date(s) {
  const ms = Date.parse(s + 'T00:00:00Z');
  if (!Number.isFinite(ms) || new Date(ms).toISOString().slice(0,10) !== s)
    throw Error('Choose a valid date.');
  return ms;
}
const during = (t,a,b) => a <= t && (!b || t < b);
const review = reason => ({decision:'REVIEW',reason});
export function renewal(inventory,valid,known,today) {
  [valid,known,today].forEach(date);
  const docs = inventory.filter(d=>d.status==='executed' &&
    during(valid,d.valid_from,d.valid_to) && during(known,d.known_from,d.known_to));
  if (!docs.length || docs.some(d=>d.tenant!=='demo'||!d.groups.includes('procurement')))
    return review('No complete snapshot was available for the selected dates.');
  const lookup = new Map(docs.map(d=>[d.id,d]));
  const ancestry = new Map();
  for(const doc of docs) {
    const parents = new Set();
    let cursor = doc;
    while (cursor.supersedes) {
      const p = lookup.get(cursor.supersedes);
      if (!p || p.contract!==doc.contract || p.valid_from>=cursor.valid_from || parents.has(p.id))
        return review('The amendment has no valid parent in this snapshot.');
      parents.add(p.id);
      cursor = p;
    }
    ancestry.set(doc.id, parents);
  }
  const fields = {};
  for (const key of ['renewal','notice','owner']) {
    const entries = [];
    for(const doc of docs) {
      const lines = doc.text.split('\n').filter(s=>s.startsWith(key+': '));
      if (lines.length > 1) return review('Duplicate field in a clause.');
      if (lines.length) entries.push({id:doc.id,value:lines[0].slice(key.length+2)});
    }
    const controlling = entries.filter(x=>!entries.some(y=>ancestry.get(y.id).has(x.id)));
    if (!controlling.length) return review('A required clause is missing.');
    if (new Set(controlling.map(x=>x.value)).size!==1)
      return review('Competing amendments disagree about '+key+'.');
    fields[key] = controlling.sort((a,b)=>a.id.localeCompare(b.id))[0];
  }
  const offset = Number(/^(\d{1,3}) calendar days$/.exec(fields.notice.value)?.[1]);
  if (!(offset>=1 && offset<=365) || !/^[A-Za-z][A-Za-z -]{0,39}$/.test(fields.owner.value))
    return review('The notice wording or owner requires a person to interpret it.');
  const deadline = date(fields.renewal.value) - day*offset;
  const days = (deadline-date(today))/day;
  const decision = days<0?'NOTICE WINDOW PASSED':days===0?'NOTICE DUE TODAY':days<=30?'REVIEW UPCOMING':'MONITOR';
  return {decision,deadline:new Date(deadline).toISOString().slice(0,10),owner:fields.owner.value,
    days,fields,reason:'The controlling renewal date is '+fields.renewal.value+'. Allow '+offset+' calendar days for notice.'};
}
export function trace(c,hours) {
  if (!Number.isInteger(hours)||hours<1||hours>168) throw Error('Use a window between 1 and 168 hours.');
  const rows=[...c.events].sort((a,b)=>a.at.localeCompare(b.at)), p=c.policy;
  const byId=new Map(rows.map(e=>[e.id,e]));
  const types=(...kinds)=>rows.filter(e=>kinds.includes(e.kind));
  const last=(...kinds)=>types(...kinds).at(-1);
  const crm=last('crm_closed','crm_reopened')?.kind||'UNRECORDED';
  const verdict=(decision,reason,extra={})=>({decision,reason,crm,
    review:['CUSTOMER_CONFIRMED','HUMAN_REPORTED_RESOLVED'].includes(decision)?
      'EVIDENCE_SUPPORTS_RECORDED_RESOLUTION':'REVIEW',...extra});
  const gap=why=>verdict('INSUFFICIENT_EVIDENCE',why);
  if (rows[0].at<p.effective_from || rows.some(e=>e.at>=p.effective_until))return gap('The policy does not cover the full event history.');
  if (new Set(rows.map(e=>e.at)).size!==rows.length) return gap('Events share a timestamp. Their order is uncertain.');
  let open=true;
  for(const e of types('crm_closed','crm_reopened')) {
    if ((e.kind==='crm_closed')!==open) return gap('Closure history is incomplete.');
    open=!open;
  }
  const accepts=types('human_accepted'), routes=types('handoff_routed');
  if (routes.length>1 || accepts.some(a=>!routes.some(r=>a.ref===r.id)))return gap('No unique path to a human reviewer.');
  if (types('procedure_completed').some(e=>!routes.some(r=>r.ref===e.id)))return gap('A completed procedure has no linked route.');
  let handoff;
  for(const route of routes) {
    const t=byId.get(route.ref);
    if (!t || t.at>=route.at || !['procedure_completed','human_requested','followup','procedure_failed'].includes(t.kind))
      return gap('The handoff lacks a valid triggering event.');
    if (accepts.length!==1 || accepts[0].queue!==route.queue || accepts[0].at<=route.at)
      return gap('A single matching acceptance is required after routing.');
    const configured=t.kind==='procedure_completed';
    if(configured && (t.procedure!==p.handoff_procedure || route.queue!==p.handoff_queue))
      return gap('The procedure or queue differs from the agreed handoff.');
    handoff=configured?'CONFIGURED_HANDOFF':'ESCALATED_TO_HUMAN';
  }
  const help=last('followup','human_requested','crm_reopened','procedure_failed');
  const human=last('human_resolved'), answer=last('ai_answer'), confirmation=last('customer_confirmed');
  const unresolved=()=>verdict('UNRESOLVED','A later request for help or reopened case requires follow-up.');
  if (human) {
    if(help?.at>human.at)return unresolved();
    return handoff && human.at>accepts[0].at ?
      verdict('HUMAN_REPORTED_RESOLVED','The human disposition followed a confirmed handoff.') :
      gap('A human outcome lacks an earlier confirmed handoff.');
  }
  if(handoff)return help?.at>accepts[0].at ? unresolved() :
    verdict(handoff,'The handoff was accepted. The final resolution is still unknown.');
  if (!answer) return confirmation?gap('A confirmation has no answer to refer to.'):
    verdict('UNRESOLVED','There was no material answer or verified handoff.');
  if(last('human_requested'))return unresolved();
  if(confirmation?.at>answer.at && (!help || confirmation.at>help.at))
    return verdict('CUSTOMER_CONFIRMED','A customer confirmed the answer after any later requests for help.');
  if(help?.at>answer.at)return unresolved();
  const deadline=Date.parse(answer.at)+hours*3600000;
  if(deadline>=Date.parse(p.effective_until))return gap('This window crosses a policy boundary.');
  const elapsed=Date.parse(c.coverage_through)>=deadline;
  return verdict(elapsed?'ASSUMED_NO_FURTHER_HELP':'PENDING_WINDOW',
    elapsed?'The observation window elapsed in silence. Satisfaction remains unknown.':
    'The records end before the observation window closes.',
    {windowEnds:new Date(deadline).toISOString(),observedThrough:c.coverage_through});
}
