import assert from 'node:assert/strict';
import {test} from 'node:test';
import {requestTracker,validateEvidence} from '../ui/evidence-checks.mjs';

function ledger() {
  return {study:'DataChronos v3',view:'corrected',version:1,currency:'GBP',minor_unit:'pence',
    baseline_amount_pence:'9007199254740994',
    summary:{accounts:1,events:2,amount_pence:'9007199254740993',
      daily_totals:[{effective_on:'2025-12-01',events:1,amount_pence:'9007199254740995'},
        {effective_on:'2025-12-02',events:1,amount_pence:'-2'}],
      account_totals:[{account:'travel',events:2,amount_pence:'9007199254740993'}]}};
}
test('exact correction above safe integer precision',()=>{
  assert.equal(validateEvidence('chronos','corrected',ledger()).change,'-1');
});
test('different dates, missing events, rounded amounts and mismatched views are rejected',()=>{
  for(const alter of [d=>d.summary.events++,d=>d.summary.daily_totals[1].amount_pence='-1',
    d=>d.summary.account_totals[0].amount_pence=9007199254740992,
    d=>d.summary.daily_totals[0].effective_on='2025-12-02',d=>d.view='baseline',
    d=>d.version=0,d=>d.currency='USD',d=>d.summary.account_totals=[]]){
    const d=ledger();alter(d);assert.throws(()=>validateEvidence('chronos','corrected',d));
  }
});
test('a reviewed incident can have valid evidence without a diagnosis',()=>{
  const d={schema_version:'portfolio-v3-atlas/1',incident:{case:'missing-span'},
    health:{database_read:true,all_replay_checks_pass:true,audit_count:1},
    audit_outcomes:[{status:'REVIEW'}]};
  assert.equal(validateEvidence('atlas','missing-span',d).disposition,'REVIEW');
  assert.throws(()=>validateEvidence('atlas','masked-chain',d));
  d.health.all_replay_checks_pass=false;
  assert.throws(()=>validateEvidence('atlas','missing-span',d));
});
test('public register rejects duplicated cases and unexpected positive outcomes',()=>{
  const d={mode:'CURATED_PERSISTED_POSTGRES_PUBLIC_RESEARCH',status:'HOLD',
    anchors:Array(6).fill({}),cases:Array.from({length:11},(_,i)=>({id:'f'+i,status:'HOLD'}))};
  assert.equal(validateEvidence('register','',d).pending,11);
  d.cases[0].status='PASS';assert.throws(()=>validateEvidence('register','',d));
  d.cases[0]=d.cases[1];assert.throws(()=>validateEvidence('register','',d));
});
test('late responses after changing selection, switching back or retrying are discarded',()=>{
  const state=requestTracker(), first=state.begin('a');
  assert.ok(first('a'));assert.ok(!first('b'));state.invalidate();assert.ok(!first('a'));
  const retry=state.begin('a'), latest=state.begin('a');
  assert.ok(!retry('a'));assert.ok(latest('a'));
});
