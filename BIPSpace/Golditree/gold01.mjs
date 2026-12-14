function gold01(){
 const W=2016,T=1916,S=13,A=26; let checks=0;
 const check=(v,label)=>{checks++;if(!v)throw Error(label)};
 function states(counts){
   const out=["STARTED"];let state="STARTED";
   for(let i=1;i<=A+1;i++){
     if(state==="STARTED"){
       if(counts[i-1]>=T)state="LOCKED_IN";
       else if(i>=S)state="FAILED";
     }else if(state==="LOCKED_IN"&&i>=A)state="ACTIVE";
     out.push(state);
   }
   return out;
 }
 let hist={},activated=0,failed=0;
 for(let mask=0;mask<(1<<S);mask++){
   const counts=Array.from({length:S},(_,i)=>T-1+((mask>>i)&1));
   const trace=states(counts);
   const first=counts.findIndex(c=>c>=T);
   const lock=trace.indexOf("LOCKED_IN"),active=trace.indexOf("ACTIVE"),fail=trace.indexOf("FAILED");
   check(lock===(first<0?-1:first+1),"lock-in");
   check(active===(first<0?-1:A),"activation height");
   check(fail===(first<0?S:-1),"failure boundary");
   check(!trace.includes("MUST_SIGNAL"),"no mandatory signaling");
   if(first<0){failed++;check(trace.slice(S).every(s=>s==="FAILED"),"failed terminal")}
   else{activated++;const g=active-lock;check(g>=13&&g<=25,"grace");check(trace.slice(lock,active).every(s=>s==="LOCKED_IN"),"continuous lock-in");hist[g]=(hist[g]||0)+1}
 }
 for(let count=0;count<=W;count++){
   const trace=states([count,...Array(S-1).fill(0)]);
   check(trace[1]===(count>=T?"LOCKED_IN":"STARTED"),"threshold count");
 }
 check(T===Math.ceil(W*95/100),"threshold arithmetic");
 const prefix=n=>n<253?1:n<=65535?3:5;
 function payload(n){
   const greedy=[];for(let left=n;left>0;left-=Math.min(left,520))greedy.push(Math.min(left,520));
   const prefixSum=greedy.reduce((s,k)=>s+prefix(k),0);
   const dp=Array(n+1).fill(Infinity),pieces=Array(n+1).fill(Infinity);dp[0]=0;pieces[0]=0;
   for(let i=1;i<=n;i++)for(let k=1;k<=Math.min(520,i);k++){
      const cost=dp[i-k]+prefix(k),count=pieces[i-k]+1;
      if(cost<dp[i]||(cost===dp[i]&&count<pieces[i])){dp[i]=cost;pieces[i]=count}
   }
   check(greedy.every(k=>k>0&&k<=520),"chunk bound");
   check(greedy.reduce((s,k)=>s+k,0)===n,"payload accounting");
   check(dp[n]<=prefixSum&&pieces[n]<253,"minimum framing");
   check(dp[n]>=Math.ceil(n/252),"prefix lower bound");
   check(dp[n]===Math.ceil(n/252),"prefix bound attained");
   return {payload_bytes:n,min_item_count:greedy.length,largest_item_first_prefix_bytes:prefixSum,min_prefix_bytes:dp[n],items_at_min_prefix:pieces[n],min_framed_payload_bytes:n+dp[n],count_field_if_standalone:prefix(pieces[n])};
 }
 const rows=[64,65,112,113,293,338,2000,2048,5000,5120].map(payload);
 const q=(1n<<446n)-13818066809895115352007386748515426880336692474882178609894547503885n;
 const N=1n<<896n,r=N%q,num=r*(q-r),den=N*q;
 check(q<(1n<<446n)&&q>(1n<<445n),"order magnitude");
 check((num<<452n)<den,"variation bound");
 let e=452;while((num<<BigInt(e+1))<den)e++;
 check((num<<BigInt(e+1))>=den,"tight integer exponent interval");
 return {experiment:"GOLD-01",model_version:1,checks,activation:{retarget_blocks:W,threshold:T,threshold_percent:100*T/W,signal_periods:S,activation_offset_blocks:A*W,grace_blocks_min:13*W,grace_blocks_max:25*W,threshold_patterns:1<<S,first_period_count_cases:W+1,activated,failed,grace_period_histogram:hist},payload_rows:rows,ideal_uniform_reduction:{group_order_decimal:q.toString(),draw_bits:896,remainder:r.toString(),tv_numerator:num.toString(),tv_denominator:den.toString(),strict_upper_power_of_two_exponent:e,lower_power_of_two_exponent:e+1},signature_payload_difference_bytes:112-64,signature_plus_explicit_pubkey_payload_difference_bytes:112+56-64-32};
}
console.log(JSON.stringify(gold01(), null, 2));
