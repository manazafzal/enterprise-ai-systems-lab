// Constrained integer allocation on pre-parsed, synthetic lines. Stop at a
// second assignment. A work bound cannot certify that a solution is unique.
const key=x=>x.doc+'/'+x.line;
const same=(a,b)=>['vendor','currency','sku','unit'].every(k=>a[k]===b[k]);
class Hold extends Error {}
function requireThat(v,msg){if(!v)throw new Hold(msg);}
export function allocate(lines,limit=100000) {
  let nodes=0;
  const tick=()=>requireThat(++nodes<=limit,'SEARCH_BUDGET_EXHAUSTED');
  if(!Number.isInteger(limit)||limit<1||limit>100000)throw Error('Use a search limit from 1 to 100,000.');
  try{
    requireThat(lines.length>0 && lines.length<=40,'LINE_LIMIT');
    requireThat(new Set(lines.map(key)).size===lines.length,'DUPLICATE_LINE_ID');
    const of=k=>lines.filter(x=>x.kind===k), orders=new Map(of('PO').map(x=>[key(x),x]));
    const receipts=of('RECEIPT'),invoices=of('INVOICE');
    requireThat(orders.size && receipts.length && invoices.length,'MISSING_DOCUMENT');
    const net=new Map(invoices.map(x=>[key(x),x.total_cents]));
    for(const c of of('CREDIT')){
      const i=invoices.find(x=>key(x)===c.refs[0]);
      requireThat(i && same(c,i),'CREDIT_REFERENCE_OR_SCOPE');
      net.set(key(i),net.get(key(i))+c.total_cents);
    }
    const remaining=new Map(of('PO').map(p=>[key(p),p.qty]));
    const cap=new Map(receipts.map(r=>[key(r),r.qty]));
    for(const r of receipts){
      const p=orders.get(r.refs[0]);
      requireThat(r.refs.length===1 && p,'RECEIPT_PO_REFERENCE');
      requireThat(same(r,p) && r.unit_cents===p.unit_cents,'RECEIPT_PO_SCOPE_PRICE');
      remaining.set(key(p),remaining.get(key(p))-r.qty);
      requireThat(remaining.get(key(p))>=0,'RECEIPT_EXCEEDS_PO');
    }
    const requests=invoices.map(i=>{
      const total=net.get(key(i));
      requireThat(total>=0,'CREDIT_EXCEEDS_INVOICE');
      requireThat(i.refs.length,'MISSING_PO_REFERENCE');
      requireThat(i.refs.every(id=>orders.has(id)),'UNVERIFIED_ASSERTED_PO_REFERENCE');
      requireThat(i.refs.every(id=>same(i,orders.get(id))),'ASSERTED_PO_SCOPE_MISMATCH');
      const choices=receipts.filter(r=>same(i,r)&&i.refs.includes(r.refs[0])&&total===i.qty*r.unit_cents).map(key).sort();
      requireThat(choices.length,'NO_ELIGIBLE_RECEIPT');
      return {id:key(i),qty:i.qty,choices};
    }).sort((a,b)=>a.choices.length-b.choices.length||a.id.localeCompare(b.id));
    const solutions=[], plan={};
    function solve(idx) {
      tick();
      if (idx===requests.length){solutions.push(structuredClone(plan));return;}
      const {id,qty,choices}=requests[idx], row={};
      function split(j,left) {
        tick();
        if(j===choices.length) {
          if(left===0){plan[id]=row;solve(idx+1);delete plan[id];}
          return;
        }
        const receipt=choices[j], max=cap.get(receipt);
        const min=Math.max(0,left-choices.slice(j+1).reduce((s,k)=>s+cap.get(k),0));
        for(let take=Math.min(left,max);take>=min;take--){
          if(take)row[receipt]=take;
          cap.set(receipt,max-take);
          split(j+1,left-take);
          cap.set(receipt,max);
          delete row[receipt];
          if(solutions.length>=2)return;
        }
      }
      split(0,qty);
    }
    solve(0);
    requireThat(solutions.length,'INSUFFICIENT_GLOBAL_CAPACITY');
    if(solutions.length===2)return {decision:'HOLD',reason:'AMBIGUOUS_ALLOCATION',alternatives:solutions,nodes};
    return {decision:'PROPOSE_REVIEW',reason:'UNIQUE_EXACT_ALLOCATION',allocation:solutions[0],nodes};
  }catch(e){
    if(!(e instanceof Hold))throw e;
    return {decision:'HOLD',reason:e.message,nodes};
  }
}
