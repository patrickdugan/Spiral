import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
function analyze10(prior,d){
 const check=(x,m)=>{if(!x)throw Error(m)};
 check(prior.source.lock_sha256===d.source.lock_sha256&&prior.source.public_fixtures_sha256===d.source.public_fixtures_sha256,"shared fixture and lock");
 check(d.source.lock_digest_result==="Cargo.lock: OK"&&d.source.fixture_digest_result==="public-fixtures.txt: OK"&&d.source.lock_unchanged,"digest and lock replay");
 check(prior.source.cpu!==d.source.cpu&&prior.source.architecture===d.source.architecture,"distinct x86 hosts");
 check(prior.source.rustc_commit===d.source.rustc_commit,"Rust pin");
 check(d.public_ci.conclusion==="success"&&d.public_ci.axioms.length===9,"Lean replay");
 for(const line of d.public_ci.axioms){const m=line.match(/\[([^\]]*)\]$/);check(m&&m[1].split(", ").filter(Boolean).every(x=>["propext","Classical.choice","Quot.sound"].includes(x)),"axioms")}
 const all=[prior,d],rows=[];
 for(const run of all){
  const f=run.native;
  check(f.generator_vectors===16&&f.invalid_vectors===21&&f.derivation_vectors===7&&f.schnorr448_vectors===2&&f.bip340_vectors===2,"known-answer counts");
  check(f.methods.join(",")==="libsecp256k1_bip340,crrl_decaf448_separate,crrl_decaf448_joint"&&f.samples_ns.length===2,"methods");
  for(const [i,cell] of f.samples_ns.entries()){
   check(cell.length===3,"three methods");
   const stats=cell.map(arr=>{check(arr.length===101&&arr.every(x=>Number.isSafeInteger(x)&&x>0),"timing samples");const s=[...arr].sort((x,y)=>x-y);return {n:s.length,min_ns:s[0],q1_ns:s[25],median_ns:s[50],q3_ns:s[75],max_ns:s[100]};});
   rows.push({cpu:run.source.cpu,run_id:run.source.run_id,fixture:i+1,libsecp256k1:stats[0],crrl_separate:stats[1],crrl_joint:stats[2],separate_ratio:stats[1].median_ns/stats[0].median_ns,joint_ratio:stats[2].median_ns/stats[0].median_ns,joint_time_reduction:1-stats[2].median_ns/stats[1].median_ns});
  }
 }
 return {distinct_x86_cpu_models:2,distinct_public_rfc_fixtures:44,distinct_positive_signature_fixtures:4,timed_calls_total:1212,quartiles:"sorted indices 25,50,75 of 101 samples, zero-based",rows,joint_ratio_range:[Math.min(...rows.map(x=>x.joint_ratio)),Math.max(...rows.map(x=>x.joint_ratio))],separate_ratio_range:[Math.min(...rows.map(x=>x.separate_ratio)),Math.max(...rows.map(x=>x.separate_ratio))]};
}
const prior=JSON.parse(readFileSync(new URL('./receipt09.json',import.meta.url),'utf8'));
const d=JSON.parse(readFileSync(new URL('./receipt10.json',import.meta.url),'utf8'));
assert.equal(createHash('sha256').update(readFileSync(new URL('./native08/Cargo.lock',import.meta.url))).digest('hex'),d.source.lock_sha256);
const actual=analyze10(prior,d);
assert.deepEqual(actual,d.analysis);
console.log(JSON.stringify(actual,null,2));
