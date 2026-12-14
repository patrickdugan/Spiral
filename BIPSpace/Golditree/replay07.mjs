import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
function audit07(d){
 const check=(x,msg)=>{if(!x)throw Error(msg)};
 check(d.source.jobs.length===2&&d.source.jobs.every(x=>x.status==="completed"&&x.conclusion==="success"),"jobs");
 check(d.lean.release_digest_check==="lean.tar.zst: OK","digest");
 const names=["activation_fixed","grace_bounds","single_item_bound","partition_bound","residue_deviation_numerator"];
 check(d.lean.axiom_output.length===names.length,"axiom count");
 for(const name of names){const l=d.lean.axiom_output.find(x=>x.startsWith("'Golditree."+name+"' depends on axioms: ["));check(!!l,"theorem");check(l.match(/\[([^\]]*)\]$/)[1].split(", ").filter(Boolean).every(x=>["propext","Classical.choice","Quot.sound"].includes(x)),"axioms")}
 const f=d.independent;
 check(f.generator_vectors===16&&f.invalid_vectors===21&&f.derivation_vectors===7&&f.schnorr448_vectors===2&&f.bip340_vectors===2,"fixture counts");
 check(f.methods.join(",")==="noble_bip340,noble_decaf448_adapter"&&f.samples_ns.length===2,"methods");
 const stats=f.samples_ns.map((row,i)=>{check(row.length===2,"method count");const m=row.map(arr=>{check(arr.length===31&&arr.every(x=>Number.isSafeInteger(x)&&x>0),"samples");const s=[...arr].sort((a,b)=>a-b);return {n:s.length,min_ns:s[0],q1_ns:s[7],median_ns:s[15],q3_ns:s[23],max_ns:s[30]}});return {fixture:i+1,bip340:m[0],decaf448:m[1],ratio_of_medians:m[1].median_ns/m[0].median_ns}});
 let rounding=0,capacity=0;
 const v=w=>Math.floor((w+3)/4);
 for(let w=0;w<64;w++)for(let delta=0;delta<=4096;delta++){const dv=v(w+delta)-v(w);check(Math.floor(delta/4)<=dv&&dv<=Math.ceil(delta/4),"rounding bounds");if(delta%4===0)check(dv===delta/4,"multiple");rounding++;}
 for(let k=0;k<=1000;k++){const limit=520*(1000-k);check(limit>=0&&limit+520*k===520000,"capacity");capacity++;}
 return {verified_historical_theorems:5,distinct_rfc_fixtures:44,measured_calls:124,quartile_definition:"sorted 31 samples, indices 7, 15, 23 (zero-based)",stats,finite_rounding_cases:rounding,finite_capacity_cases:capacity};
}
const d=JSON.parse(readFileSync(new URL('./receipt07.json',import.meta.url),'utf8'));
const actual=audit07(d);
assert.deepEqual(actual,d.analysis);
console.log(JSON.stringify(actual,null,2));
