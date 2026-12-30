import { createHash, sign, verify, createPublicKey } from 'node:crypto';
export const canonical = x=>{
 if(x===null||typeof x==='boolean')return JSON.stringify(x);
 if(typeof x==='string'&&/^[\x20-\x7e]*$/.test(x))return JSON.stringify(x);
 if(Number.isSafeInteger(x)&&!Object.is(x,-0))return String(x);
 if(Array.isArray(x))return '['+x.map(canonical).join(',')+']';
 if(x&&typeof x==='object'&&Object.getPrototypeOf(x)===Object.prototype)return '{'+Object.keys(x).sort().map(k=>canonical(k)+':'+canonical(x[k])).join(',')+'}';
 throw Error('NON_CANONICAL');
};
export const digest=x=>createHash('sha256').update(canonical(x)).digest('hex');
const signedBytes=x=>Buffer.from('plane-policy-v1\n'+canonical(x));
const decision=x=>['ALLOW','REVIEW','DENY'].includes(x);
function checkPolicy(p){
 if(Object.keys(p).sort().join()!=='expires,issued,kid,rules,version'||!Number.isSafeInteger(p.version)||p.version<1||!Number.isSafeInteger(p.issued)||!Number.isSafeInteger(p.expires)||p.expires<=p.issued||p.expires-p.issued>300000||!/^\w{1,40}$/.test(p.kid)||Object.keys(p.rules).sort().join()!=='inspect,stage'||!Object.values(p.rules).every(decision))throw Error('INVALID_POLICY');
}
export function signPolicy(p,key){checkPolicy(p);return {policy:p,signature:sign(null,signedBytes(p),key).toString('base64url')}}
export function verified(row,now=Date.now()){
 if(!row)throw Error('MISSING_POLICY');
 const {policy:p,signature:s}=row.envelope;
 checkPolicy(p);
 if(String(p.version)!==row.version||p.kid!==row.kid||String(p.issued)!==row.issued||String(p.expires)!==row.expires||digest(p)!==row.hash||p.issued>now||p.expires<=now||now<Number(row.valid_from)||now>=Number(row.valid_to)||p.expires>Number(row.valid_to)||(row.revoked_at!==null&&now>=Number(row.revoked_at)))throw Error('STALE_POLICY');
 const key=createPublicKey(row.public_key);
 if(key.asymmetricKeyType!=='ed25519'||!verify(null,signedBytes(p),key,Buffer.from(s,'base64url')))throw Error('INVALID_SIGNATURE');
 return p;
}
export function evaluate(p,input){
 if(Object.keys(input).sort().join()!=='intent,synthetic'||input.synthetic!==true||!['inspect','stage'].includes(input.intent))throw Error('INVALID_INPUT');
 return {decision:p.rules[input.intent],scope:'SYNTHETIC_NO_EXTERNAL_EFFECT'};
}
export async function admission(db,id,input){
 const row=(await db.query('SELECT * FROM plane_control.current_policy()')).rows[0];
 const p=verified(row);const result=evaluate(p,input);
 return (await db.query('SELECT plane_execution.admit($1,$2,$3,$4,$5) AS result',[id,digest(input),p.version,row.hash,result])).rows[0].result;
}
