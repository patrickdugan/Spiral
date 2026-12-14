import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
function analyze09(d){
 const check=(x,m)=>{if(!x)throw Error(m)};
 check(d.generator_vectors===16&&d.invalid_vectors===21&&d.derivation_vectors===7&&d.schnorr448_vectors===2&&d.bip340_vectors===2,"fixtures");
 check(d.methods.join(",")==="libsecp256k1_bip340,crrl_decaf448_separate,crrl_decaf448_joint","method list");
 check(d.samples_ns.length===2,"fixture count");
 const stats=d.samples_ns.map((row,i)=>{
   check(row.length===3,"method count");
   const m=row.map(arr=>{check(arr.length===101&&arr.every(x=>Number.isSafeInteger(x)&&x>0),"samples");const s=[...arr].sort((a,b)=>a-b);return {n:s.length,min_ns:s[0],q1_ns:s[25],median_ns:s[50],q3_ns:s[75],max_ns:s[100]};});
   return {fixture:i+1,libsecp256k1:m[0],crrl_separate:m[1],crrl_joint:m[2],separate_ratio:m[1].median_ns/m[0].median_ns,joint_ratio:m[2].median_ns/m[0].median_ns,joint_speedup:m[1].median_ns/m[2].median_ns};
 });
 return {distinct_rfc_fixtures:44,distinct_positive_signature_fixtures:4,timed_calls:606,warmups_per_method_fixture:8,quartiles:"sorted indices 25, 50, 75 of 101 samples, zero-based",stats};
}
const d=JSON.parse(readFileSync(new URL('./receipt09.json',import.meta.url),'utf8'));
const lock=readFileSync(new URL('./native08/Cargo.lock',import.meta.url));
assert.equal(createHash('sha256').update(lock).digest('hex'),d.source.lock_sha256);
assert.equal(lock.length,d.source.lock_bytes);
const actual=analyze09(d.native);
assert.deepEqual(actual,d.analysis);
console.log(JSON.stringify(actual,null,2));
