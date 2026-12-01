// CBM-LIGHTINGER-01: dependency-free synthetic reference experiment.
function campaign(){
 const assert=(x,m)=>{if(!x)throw Error(m)};
 const triples=Array.from({length:8},(_,i)=>[i>>2,(i>>1)&1,i&1]);
 const pair=(a,b)=>a.every((x,j)=>x!==b[j]);
 const exact=(ts)=>ts.length===0?0:ts.some(a=>ts.some(b=>pair(a,b)))?2:1;
 function halfGrid(ts){
   let best=0;const left=Array(6).fill(2);
   function walk(i,sum){if(i===ts.length){best=Math.max(best,sum);return}
    const [g,v,j]=ts[i],ix=[g,2+v,4+j],max=Math.min(...ix.map(k=>left[k]));
    for(let n=0;n<=max;n++){for(const k of ix)left[k]-=n;walk(i+1,sum+n);for(const k of ix)left[k]+=n;}
   }walk(0,0);return best;
 }
 const counts={supports:0,layeredOverstates:0,pairwiseOverstates:0,halfGridOverstates:0,layeredInventsTriples:0,allThreePairwiseInventsTriples:0,exactValue:[0,0,0],maxLayeredGap:0,maxHalfGridGap:0};let example=null;
 for(let mask=0;mask<256;mask++){
  const ts=triples.filter((_,i)=>mask>>i&1);
  const proj=(a,b,x,y)=>ts.some(t=>t[a]===x&&t[b]===y);
  const layered=triples.filter(([g,v,j])=>proj(0,1,g,v)&&proj(1,2,v,j));
  const pairwise=layered.filter(([g,v,j])=>proj(0,2,g,j));
  const x=exact(ts), y=exact(layered), z=exact(pairwise), h=halfGrid(ts);
  assert(2*x<=h&&h<=2*y&&x<=z&&z<=y,"relaxation order");
  counts.supports++;counts.exactValue[x]++;counts.layeredOverstates+=+(y>x);counts.pairwiseOverstates+=+(z>x);counts.halfGridOverstates+=+(h>2*x);counts.layeredInventsTriples+=+(layered.length>ts.length);counts.allThreePairwiseInventsTriples+=+(pairwise.length>ts.length);counts.maxLayeredGap=Math.max(counts.maxLayeredGap,y-x);counts.maxHalfGridGap=Math.max(counts.maxHalfGridGap,h/2-x);
  if(mask===105)example={support:ts,integer:x,halfGrid:h/2,layered:y,allPairwise:z};
 }
 assert(example.integer===1&&example.halfGrid===2,"parity witness");
 let seed=20261202>>>0;
 const rng=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 const n=128,T=64,baseHold=4,maxHold=12,H=T+maxHold;
 const peak=(d,hold)=>{
  const max=Array(4).fill(0);let agg=0;
  for(let t=0;t<H;t++){const v=Array(4).fill(0);for(let u=Math.max(0,t-hold+1);u<=Math.min(t,T-1);u++)for(let k=0;k<4;k++)v[k]+=d[u][k];for(let k=0;k<4;k++)max[k]=Math.max(max[k],v[k]);agg=Math.max(agg,v.reduce((s,x)=>s+x,0));}
  return {partition:max.reduce((s,x)=>s+x,0),pool:agg};
 };
 const avg=(x)=>x.reduce((a,b)=>a+b,0)/x.length;
 const rows=[];
 for(const regime of ["rotating","independent","synchronized"]){
  const traces=[];
  for(let i=0;i<n;i++){
   const d=Array.from({length:T},(_,t)=>{
    const common=rng()<0.18, hot=(Math.floor(t/8)+i)%4;
    return Array.from({length:4},(_,k)=>{
     if(regime==="rotating")return k===hot?2+Math.floor(rng()*3):+(rng()<0.15);
     if(regime==="independent")return rng()<0.18?3:1;
     return common?3:1;
    });
   });traces.push(d);
  }
  const baseline=traces.map(d=>peak(d,baseHold).partition);
  for(const extra of [0,2,4,8]){
   const pool=traces.map(d=>peak(d,baseHold+extra).pool);
   const occ=traces.map(d=>d.flat().reduce((s,x)=>s+x,0)*(baseHold+extra));
   for(const bondPct of [0,25,50]){
    const total=pool.map(x=>x+Math.ceil(x*bondPct/100));const diff=baseline.map((x,i)=>x-total[i]);
    rows.push({regime,extra_hold_ticks:extra,bond_pct_of_pool:bondPct,trace_count:n,mean_partition_stock:avg(baseline),mean_pool_stock:avg(pool),mean_total_pool_plus_bond:avg(total),mean_saved_stock:avg(diff),capital_time_ratio:avg(total)/avg(baseline),strictly_cheaper:diff.filter(x=>x>0).length,tied:diff.filter(x=>x===0).length,mean_pool_occupation_unit_ticks:avg(occ),mean_partition_funded_unit_ticks:avg(baseline)*H,mean_pooled_funded_unit_ticks:avg(total)*H});
   }
  }
 }
 // State-fencing miniature: two valid proofs over the same root are individually
 // feasible, but accepting both without a unique successor double-reserves stock.
 const old={epoch:0,free:1}; const p={parent:0,amount:1,id:"A"},q={parent:0,amount:1,id:"B"};
 const valid=(state,proposal)=>proposal.parent===state.epoch&&proposal.amount<=state.free;
 const unsafe=+valid(old,p)+ +valid(old,q);
 const next={epoch:1,free:old.free-p.amount};
 assert(unsafe===2&&!valid(next,q),"fork witness");
 return {schema:"CBM-LIGHTINGER-01/v1",scope:"exact finite routing relaxations and synthetic full-service advance stock; no cryptography, live networks, fees, or external data",joint:counts,parity_example:example,stale_root_example:{individually_valid:unsafe,available_units:1,accepted_with_single_successor:1},pooling:{seed:20261202,requests_per_trace_ticks:T,common_funded_horizon_ticks:H,baseline_hold_ticks:baseHold,unit:"one synthetic principal unit",method:"tracewise minimum fixed per-destination provisioning (hindsight) vs fully fungible pool with immediate delivery and deterministic delayed reuse; bond independently funded for full horizon; no proof of enforceability",rows}};
}
console.log(JSON.stringify(campaign(), null, 2));
