// This is a DOM-double test of actual app.js event handlers; not a browser run.
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
import assert from 'node:assert/strict';
const elements=new Map();
function element() {
 return {value:'',disabled:false,hidden:false,checked:false,children:[],dataset:{},
  textContent:'',className:'',append(...xs){this.children.push(...xs)},
  replaceChildren(...xs){this.children=xs},setAttribute(){},focus(){},
  addEventListener(type,callback){this[type]=callback}};
}
for(const id of ['#scenario','#events','#strategy','#run','#prepare','#review','#ack','#state',
 '#form','#result','#manifest','#versions','#load','#benchmark'])elements.set(id,element());
const $=id=>elements.get(id);
$('#scenario').value='late';$('#events').value='10000';$('#strategy').value='static';
function response() {return {ok:true,json:async()=>({plan_id:'1234',expires_seconds:180,
 plans:[{parent:0,scenario:'late',scope:{affected_features:30},chosen:'incremental',plan_sha256:'abcd'}]})}}
let resolve;
const context={document:{querySelector:$,createElement:()=>element()},fetch:()=>new Promise(r=>resolve=r)};
runInNewContext(readFileSync(new URL('./web/app.js',import.meta.url),'utf8'),context);
const pending=$('#prepare').click();
$('#scenario').value='boundary';
$('#scenario').change();
resolve(response());
await pending;
assert.equal($('#review').hidden,true,'stale plan must not reappear after change while awaiting response');
assert.equal($('#run').disabled,true);
assert.equal($('#prepare').disabled,false);
console.log('PASS delayed actual UI preview handler discards stale result and unlocks prepare');
const next=$('#prepare').click();
resolve({ok:true,json:async()=>({...await response().json(),plans:[{parent:0,scenario:'boundary',
 scope:{affected_features:1},chosen:'incremental',plan_sha256:'defg'}]})});
await next;
assert.equal($('#review').hidden,false);
$('#ack').checked=true;$('#ack').change();
assert.equal($('#run').disabled,false);
let count=0;
const originalFetch=context.fetch;
context.fetch=(...args)=>{count++;return originalFetch(...args)};
const execute=$('#form').submit({preventDefault(){}});
assert.equal($('#prepare').disabled,true);
assert.equal($('#scenario').disabled,true);
$('#ack').change();
assert.equal($('#run').disabled,true);
await $('#form').submit({preventDefault(){}});
assert.equal(count,1,'rapid duplicate submit must not send second request');
resolve({ok:false});
await execute;
assert.equal($('#run').disabled,true);
assert.equal($('#prepare').disabled,false);
assert.equal($('#scenario').disabled,false);
assert.equal($('#ack').checked,false);
assert.equal($('#state').textContent,'FAILED');
console.log('PASS acknowledgement cannot re-enable pending run; duplicate submit suppressed; failed run resets controls');
