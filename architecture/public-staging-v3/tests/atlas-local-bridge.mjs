import {createServer} from 'node:http';
import {execFileSync} from 'node:child_process';
import assert from 'node:assert/strict';
const allowed=new Set(['gcp-2025-06-12','gcp-2026-08-20','masked-chain','missing-span',
 'unstable-repeat','healthy-complete','budget-review','order-sensitive']);
const port=process.env.ATLAS_PG_PORT;
assert.match(port,/^\d+$/);
const psql=process.env.PG_BIN_DIR+'/psql';
const psqlArgs=['-X','-qAt','-h','127.0.0.1','-p',port,'-U','atlas_fixture_admin',
 '-d','atlas_v3_fixture','-v','ON_ERROR_STOP=1'];
let handler,down=false;
const key='local-only-service-test';
globalThis.Deno={env:{get(name){return ({
 SUPABASE_URL:'https://local-fixture.supabase.co',SUPABASE_SERVICE_ROLE_KEY:key,
 SUPABASE_ANON_KEY:'local-only-anon-test'})[name];}},serve(fn){handler=fn;}};
globalThis.fetch=async(url,opts)=>{
 assert.equal(url.href,'https://local-fixture.supabase.co/rest/v1/rpc/portfolio_v3_atlas_demo');
 assert.equal(opts.method,'POST');
 const {p_case:selected}=JSON.parse(opts.body);
 assert.ok(allowed.has(selected));
 if(down)return new Response('local fixture outage',{status:503});
 // Emulate PostgREST credential-to-role mapping. Actual SQL GRANT is exercised.
 const role=opts.headers.Authorization==='Bearer '+key?'service_role':'anon';
 try{
  const out=execFileSync(psql,[...psqlArgs,'-c',
   `SET ROLE ${role}; SELECT public.portfolio_v3_atlas_demo('${selected}');`],
   {encoding:'utf8',stdio:['ignore','pipe','pipe'],maxBuffer:2*1024*1024});
  return new Response(out,{headers:{'content-type':'application/json'}});
 }catch{return new Response('local RPC denied',{status:403});}
};
await import('../backend/index.ts');
const server=createServer(async(req,res)=>{
 if(req.url==='/__fixture/down'){down=true;res.writeHead(204);res.end();return;}
 const r=await handler(new Request('http://127.0.0.1'+req.url,{headers:{Origin:'https://manazafzal.com.au'}}));
 res.writeHead(r.status,Object.fromEntries(r.headers));
 res.end(await r.text());
});
server.listen(0,'127.0.0.1',()=>console.log(server.address().port));
