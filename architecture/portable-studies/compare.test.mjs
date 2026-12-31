import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import data from './inputs.mjs';
import {renewal,trace} from './engines.mjs';
import {allocate} from './allocation.mjs';
const oracle=JSON.parse(readFileSync(new URL('oracle.json',import.meta.url)));
assert.deepEqual([oracle.contracts.length,oracle.revenue.length,oracle.traces.length],[832,19,126]);
for(const [id,v,k,now,decision,deadline,owner] of oracle.contracts)
  test('renewal '+id+' '+v+' '+k,()=>{
    const r=renewal(data.contractops[id],v,k,now);
    assert.deepEqual([r.decision,r.deadline??null,r.owner??null],[decision,deadline,owner]);
  });
for(const [id,h,state,review] of oracle.traces)
  test('trace '+id+' '+h,()=>{
    const r=trace(data['dispute-trace'][id],h);
    assert.deepEqual([r.decision,r.review],[state,review]);
  });
for(const [id,status,reason,allocation] of oracle.revenue)
  test('allocation '+id,()=>{
    const r=allocate(data['revenue-reconcile'][id]);
    assert.deepEqual([r.decision,r.reason,r.allocation??null],[status,reason,allocation]);
  });
test('search may run out of work before finding a unique assignment',()=>{
  assert.equal(allocate(data['revenue-reconcile'].exact_single,1).reason,'SEARCH_BUDGET_EXHAUSTED');
});
test('reject invalid parameters',()=>{
  assert.throws(()=>renewal(data.contractops.basic,'2026-02-29','2026-12-31','2026-12-31'));
  assert.throws(()=>trace(data['dispute-trace'].silence,0));
  assert.throws(()=>allocate(data['revenue-reconcile'].exact_single,100001));
});
