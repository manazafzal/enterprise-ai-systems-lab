import './evidence-checks.test.mjs';
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
// A small DOM double for text rendering only; not a browser or hosted request.
class Element {
  constructor(){this.children=[];this.textContent='';}
  append(...items){this.children.push(...items);}
  replaceChildren(...items){this.children=items;}
  addEventListener(_,fn){this.load=fn;}
  rendered(){return this.textContent+' '+this.children.map(c=>c.rendered()).join(' ');}
}
const els=new Map(['view','run','server-status','result'].map(k=>[k,new Element()]));
const document={body:{dataset:{study:'atlas'}},createElement:()=>new Element(),
  getElementById:k=>els.get(k)};
globalThis.document=document;
const saved=JSON.parse(readFileSync(new URL('../../../products-stage/incident-atlas/v3/evidence/observed.json',
  import.meta.url),'utf8')).local_cases;
let payload;
globalThis.fetch=async()=>Response.json(payload);
await import('../ui/app.mjs');
test('curated result renders plain copy and retains exact raw status', async()=>{
  for(const caseId of ['masked-chain','missing-span','order-sensitive']){
    const result=saved[caseId];
    els.get('view').value=caseId;
    payload={schema_version:'portfolio-v3-atlas/1',incident:{case:caseId,title:caseId},
      health:{database_read:true,all_replay_checks_pass:true,audit_count:1,observation_count:10},
      audit_outcomes:[{status:result.status,result}],limits:'Fixture only'};
    await els.get('run').load();
    const out=els.get('result').rendered();
    assert.match(out,/Inspect exact server response/);
    assert.ok(out.includes(result.status));
    if(caseId==='masked-chain'){
      assert.match(out,/Tested repair set where each repair mattered/);
      assert.match(out,/Two visible failures \(s02 and s14\) initially mask a third \(s04\)/);
      assert.match(out,/84\s+Recorded local executions/);
    }
    if(caseId==='missing-span')assert.match(out,/Review required/);
  }
});
