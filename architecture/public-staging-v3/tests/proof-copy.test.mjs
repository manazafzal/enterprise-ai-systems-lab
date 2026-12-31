import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {createHandler} from '../backend/modules/proof/handler.mjs';
import {solve,verify} from '../backend/modules/proof/solver.mjs';
const path='../backend/modules/proof/';
const read=p=>readFileSync(new URL(p,import.meta.url));
const pin=JSON.parse(read(path+'solver-pin.json'));
const fixtureBytes=read('./proof-curated-fixtures.json');
const data=JSON.parse(fixtureBytes);
const digest=bytes=>createHash('sha256').update(bytes).digest('hex');
test('vendored authoritative ProofWeave solver and frozen signed fixtures match release pin',()=>{
 assert.equal(digest(read(path+'solver.mjs')),pin.solverSha256);
 assert.equal(digest(fixtureBytes),pin.fixtureSha256);
 assert.equal(pin.sourcePath,'v3/engine/solver.mjs');
});
test('Lab handler recomputes every frozen signed curated fixture without changing result hashes',async()=>{
 const h=createHandler({supabaseUrl:'https://fixture.invalid',anonKey:'test-only',fetcher:async(_url,opts)=>{
 const id=JSON.parse(opts.body).p_fixture;
 return new Response(JSON.stringify(id===null?{fixtures:data.rows.map(r=>r.fixtureId)}:data.rows.find(r=>r.fixtureId===id)));}});
 const address='https://api.invalid/functions/v1/proofweave-v3';
 assert.equal((await h(new Request(address))).status,200);
 for(const row of data.rows){
   const res=await h(new Request(address+'?fixture='+row.fixtureId));
   const body=await res.json();
   assert.equal(res.status,200,JSON.stringify(body));
   assert.equal(body.computedResultHash,row.receipt.payload.resultHash);
 }
});
test('Lab solver separates uncertain availability from complete verified decisions',()=>{
 const c=data.rows[0].receipt.payload.case;
 const rejected=solve(c,1250000,0);
 assert.equal(rejected.status,'COMPUTE_WITHHELD');
 assert.equal(rejected.reason,'TIME_BUDGET');
 assert.equal(verify(c,rejected).ok,false);
 assert.ok(verify(c,solve(c)).ok);
});
