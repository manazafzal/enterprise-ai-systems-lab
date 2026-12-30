import test from 'node:test';
import assert from 'node:assert/strict';
import pg from 'pg';
import {digest} from '../contracts.mjs';
const pool=user=>new pg.Pool({user,host:'127.0.0.1',port:+process.env.PGPORT,database:'postgres',max:20});
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const reserve=async(db,k,d,ms=4000)=>(await db.query('SELECT plane_reservation.reserve($1,$2,$3) AS result',[k,d,ms])).rows[0].result;
const op=async(db,name,k,e)=>(await db.query('SELECT plane_reservation.'+name+'($1,$2) AS result',[k,e])).rows[0].result;
test('ADR-001 scoped synthetic reservation contracts',async t=>{
 const a=pool('fixture_actor_a'),reconnect=pool('fixture_actor_a'),b=pool('fixture_actor_b'),other=pool('fixture_actor_other_tenant');
 const d=digest({intent:'synthetic'});
 try{
 await t.test('stable authenticated identity reconnect returns same reservation',async()=>{const x=await reserve(a,'k1',d),y=await reserve(reconnect,'k1',d);assert.deepEqual(x,y)});
 await t.test('same key different digest conflicts',async()=>{await assert.rejects(reserve(a,'k1',digest({intent:'changed'})),/DIGEST_CONFLICT/)});
 await t.test('different actor isolated same logical idempotency key',async()=>{const x=await reserve(b,'k1',d);assert.equal(x.actor,'actor-b');assert.equal(x.epoch,1)});
 await t.test('ten independent concurrent claims one winner',async()=>{const r=await reserve(a,'race',d);const clients=await Promise.all(Array.from({length:10},()=>a.connect()));try{const results=await Promise.all(clients.map(c=>op(c,'claim','race',r.epoch)));assert.equal(results.filter(Boolean).length,1)}finally{clients.forEach(c=>c.release())}assert.equal(await op(a,'complete','race',r.epoch),true)});
 await t.test('unclaimed expired lease safely reacquired, old epoch denied',async()=>{const x=await reserve(a,'expire',d,30);await pause(65);const y=await reserve(a,'expire',d);assert.equal(y.epoch,x.epoch+1);assert.equal(await op(a,'claim','expire',x.epoch),false);assert.equal(await op(a,'complete','expire',x.epoch),false);assert.equal(await op(a,'claim','expire',y.epoch),true);assert.equal(await op(a,'complete','expire',y.epoch),true)});
 await t.test('tenant B cannot read or claim A; forged setting ignored',async()=>{await other.query("SET app.tenant='tenant-a'");assert.equal((await other.query("SELECT plane_reservation.inspect('k1') AS result")).rows[0].result,null);assert.equal(await op(other,'claim','k1',1),false);await assert.rejects(other.query('SELECT * FROM plane_reservation.items'));const y=await reserve(other,'k1',d);assert.equal(y.tenant,'tenant-b')});
 await t.test('expired executing is uncertain, no automatic reacquisition or completion',async()=>{const x=await reserve(a,'unknown',d,100);assert.equal(await op(a,'claim','unknown',x.epoch),true);await pause(140);assert.equal(await op(a,'complete','unknown',x.epoch),false);const y=await reserve(a,'unknown',d);assert.equal(y.state,'RECONCILING');assert.equal(y.epoch,x.epoch);assert.equal(await op(a,'claim','unknown',y.epoch),false)});
 }finally{await Promise.all([a,reconnect,b,other].map(p=>p.end()))}
});
