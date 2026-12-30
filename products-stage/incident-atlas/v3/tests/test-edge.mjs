import test from 'node:test';
import assert from 'node:assert/strict';
let handler, calls=[];
globalThis.Deno={env:{get(name){return {'SUPABASE_URL':'https://local-fixture.supabase.co',
  'SUPABASE_SERVICE_ROLE_KEY':'synthetic-server-only-test-key'}[name]}},serve(fn){handler=fn}};
let outcome='valid';
globalThis.fetch=async (url,options)=>{
  calls.push({url:url.href,method:options.method,body:JSON.parse(options.body)});
  assert.equal(options.headers.Authorization,'Bearer synthetic-server-only-test-key');
  if(outcome==='down')return new Response('not exposed',{status:500});
  return Response.json({schema_version:'portfolio-v3-atlas/1',incident:{case:'masked-chain'},
    health:{database_read:true,all_replay_checks_pass:outcome!=='bad-check'}});
};
await import('../backend/index.ts');
const route='https://fixture.invalid/functions/v1/portfolio-atlas-v3';
test('fixed GET, no arbitrary SQL or URL, no key in response',async()=>{
 calls=[];outcome='valid';const r=await handler(new Request(route+'?case=masked-chain',{headers:{Origin:'https://manazafzal.com.au'}}));
 assert.equal(r.status,200);assert.equal(r.headers.get('Access-Control-Allow-Origin'),'https://manazafzal.com.au');
 assert.deepEqual(calls,[{url:'https://local-fixture.supabase.co/rest/v1/rpc/portfolio_v3_atlas_demo',method:'POST',body:{p_case:'masked-chain'}}]);
 assert.ok(!(await r.text()).includes('synthetic-server-only-test-key'));
});
test('malformed and unauthorized method/origin fail before database call',async()=>{
 calls=[];
 for(const req of [new Request(route+'?case=unknown'),new Request(route+'?case=masked-chain&extra=1'),
 new Request(route,{method:'POST',body:'{}'}),new Request(route,{headers:{Origin:'https://other.invalid'}})]){
  assert.ok([400,403,405].includes((await handler(req)).status));
 }
 assert.equal(calls.length,0);
});
test('database unavailable and failed replay fail closed, no internal error exposed',async()=>{
 outcome='down';const down=await handler(new Request(route));assert.equal(down.status,503);
 assert.ok(!(await down.text()).includes('not exposed'));
 outcome='bad-check';const bad=await handler(new Request(route));assert.equal(bad.status,503);
});
