import test from 'node:test';
import assert from 'node:assert/strict';
import pg from 'pg';
import {generateKeyPairSync} from 'node:crypto';
import {signPolicy,verified,evaluate,digest,admission} from '../contracts.mjs';
const {Pool}=pg;
const pool=user=>new Pool({user,host:'127.0.0.1',port:+process.env.PGPORT,database:'postgres'});
test('strict plane reference on disposable PostgreSQL',async t=>{
 const roles=['plane_admin','control_publisher','execution_operator','audit_consumer','shadow_ro','shadow_writer'];
 const pools=roles.map(pool);const [admin,control,exec,audit,shadow,writer]=pools;
 try {
 const {publicKey,privateKey}=generateKeyPairSync('ed25519');const now=Date.now();
 await admin.query('INSERT INTO plane_control.keys VALUES($1,$2,$3,$4,NULL)',['key1',publicKey.export({type:'spki',format:'pem'}),now-1000,now+300000]);
 const policy={version:1,kid:'key1',issued:now,expires:now+120000,rules:{inspect:'ALLOW',stage:'REVIEW'}};
 const publish=async p=>control.query('SELECT plane_control.publish($1,$2,$3,$4,$5,$6)',[p.version,digest(p),signPolicy(p,privateKey),p.kid,p.issued,p.expires]);
 await publish(policy);
 const current=async()=>(await exec.query('SELECT * FROM plane_control.current_policy()')).rows[0];
 await t.test('role permissions deny cross-plane mutation; shadow defaults read-only',async()=>{
  for(const [client,sql] of [[control,'SELECT * FROM plane_execution.requests'],[exec,'UPDATE plane_control.head SET version=NULL'],[audit,'SELECT * FROM plane_execution.requests'],[shadow,'DELETE FROM plane_execution.requests'],[writer,'SELECT * FROM plane_execution.requests'],[shadow,"SELECT plane_shadow.record_diff('x',1,'d','ALLOW','DENY','note')"]])await assert.rejects(client.query(sql));
  assert.equal((await shadow.query('SHOW transaction_read_only')).rows[0].transaction_read_only,'on');
 });
 await t.test('signed version pinned; tamper and stale expiry rejected',async()=>{
  const row=await current();assert.deepEqual(verified(row),policy);const bad=structuredClone(row);bad.envelope.policy.rules.inspect='DENY';assert.throws(()=>verified(bad));assert.throws(()=>verified(row,policy.expires+1),/STALE/);
 });
 const inp={intent:'inspect',synthetic:true};
 await t.test('admission and ledger atomic rollback; deterministic replay',async()=>{
  const c=await exec.connect();try{await c.query('BEGIN');await admission(c,'abort',inp);await c.query('ROLLBACK');}finally{c.release()}
  assert.equal((await admin.query('SELECT count(*) FROM plane_execution.requests')).rows[0].count,'0');
  const one=await admission(exec,'r1',inp),two=await admission(exec,'r1',inp);assert.deepEqual(one,two);assert.equal(one.version,1);assert.deepEqual(evaluate(policy,inp),one.result);
  await assert.rejects(admission(exec,'r1',{intent:'stage',synthetic:true}),/IDEMPOTENCY_CONFLICT/);
 });
 await t.test('shadow evaluation writes only structured separate disagreements',async()=>{
  const before=(await admin.query('SELECT count(*) FROM plane_execution.outbox')).rows[0].count;
  const historical=(await shadow.query('SELECT * FROM plane_execution.requests WHERE id=$1',['r1'])).rows[0];
  const proposal={...policy,rules:{...policy.rules,inspect:'DENY'}};
  const observed=historical.result.decision,proposed=evaluate(proposal,inp).decision;
  await writer.query('SELECT plane_shadow.record_diff($1,$2,$3,$4,$5,$6)',['diff1',1,digest(inp),observed,proposed,'fixture-only comparison']);
  assert.equal((await admin.query('SELECT count(*) FROM plane_execution.outbox')).rows[0].count,before);
  assert.equal((await admin.query('SELECT count(*) FROM plane_shadow.disagreements')).rows[0].count,'1');
 });
 await t.test('head changes prevent stale admissions and superseded completion; cancellation survives',async()=>{
  await publish({...policy,version:2});
  await assert.rejects(exec.query('SELECT plane_execution.admit($1,$2,$3,$4,$5)',['r2',digest(inp),1,digest(policy),evaluate(policy,inp)]),/STALE_POLICY/);
  await assert.rejects(exec.query("SELECT plane_execution.disposition('r1','COMPLETED')"),/SUPERSEDED_POLICY/);
  await exec.query("SELECT plane_execution.disposition('r1','CANCELLED')");
 });
 await t.test('audit crash rollback and restart checkpoint',async()=>{
  const c=await audit.connect();try{await c.query('BEGIN');await c.query('SELECT plane_audit.consume(1)');await c.query('ROLLBACK')}finally{c.release()}
  assert.equal((await audit.query('SELECT high_water FROM plane_audit.cursor')).rows[0].high_water,'0');
  await audit.query('SELECT plane_audit.consume(1)');await audit.query('SELECT plane_audit.consume(100)');
  const count=(await audit.query('SELECT count(*) FROM plane_audit.events')).rows[0].count;
  await audit.query('SELECT plane_audit.consume(100)');assert.equal((await audit.query('SELECT count(*) FROM plane_audit.events')).rows[0].count,count);assert.equal(count,'2');
 });
 await t.test('bounded queue blocks new admissions; cancellation still commits',async()=>{
  for(let i=0;i<4;i++)await admission(exec,'q'+i,inp);
  await assert.rejects(admission(exec,'q4',inp),/BACKPRESSURE/);
  for(let i=0;i<4;i++)await exec.query('SELECT plane_execution.disposition($1,$2)',['q'+i,'CANCELLED']);
  assert.equal((await admin.query('SELECT count(*) FROM plane_execution.outbox WHERE seq>(SELECT high_water FROM plane_audit.cursor)')).rows[0].count,'8');
 });
 await t.test('revoked issuer fails closed',async()=>{
  await control.query('SELECT plane_control.revoke($1,$2)',['key1',Date.now()]);
  await assert.rejects(admission(exec,'revoked',inp),/STALE_POLICY/);
 });
 }finally{await Promise.all(pools.map(p=>p.end()))}
});
