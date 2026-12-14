function lifecycle02() {
 const slots=4, mask=(1<<slots)-1;
 const start={used:0,issued:0,pending:[0,0],retired:false};
 const key=s=>JSON.stringify(s);
 const seen=new Set([key(start)]), todo=[start];
 let edges=0, checks=0, retired=0, crashes=0, exhausted=0;
 const check=(b,msg)=>{checks++;if(!b)throw Error(msg)};
 const pop=x=>{let n=0;for(;x;x&=x-1)n++;return n};
 function invariant(s){
  check((s.used&~mask)===0,"capacity");
  check((s.issued&~s.used)===0,"issued subset");
  check((s.pending[0]&s.pending[1])===0,"exclusive pending");
  for(const p of s.pending){check(pop(p)<=1,"one pending per client");check((p&~s.used)===0&&(p&s.issued)===0,"pending subset")}
  if(s.retired)check(s.pending.every(x=>x===0),"retired quiescent");
 }
 while(todo.length){
  const s=todo.pop();invariant(s);
  if(s.retired){retired++;continue}
  if(s.used===mask)exhausted++;
  const next=[];
  for(let a=0;a<2;a++){
   if(s.pending[a]){
    const p=s.pending[a],pending=[...s.pending];pending[a]=0;
    next.push(["publish",{...s,issued:s.issued|p,pending}]);
    next.push(["crash",{...s,pending}]);
   } else for(let i=0;i<slots;i++){
    const bit=1<<i;if(s.used&bit)continue;
    const pending=[...s.pending];pending[a]=bit;
    next.push(["reserve",{...s,used:s.used|bit,pending}]);
   }
  }
  next.push(["retire",{...s,retired:true,pending:[0,0]}]);
  for(const [op,t] of next){
   edges++;invariant(t);
   check((s.used&~t.used)===0,"durable reservations monotone");
   check((s.issued&~t.issued)===0,"published history monotone");
   check(pop(t.issued)-pop(s.issued)===(op==="publish"?1:0),"publication uniqueness");
   if(op==="crash"){crashes++;check(t.used===s.used,"crash burns reservation")}
   const k=key(t);if(!seen.has(k)){seen.add(k);todo.push(t)}
  }
 }
 return {slots,clients:2,reachable_states:seen.size,transitions:edges,assertions:checks,retired_states:retired,exhausted_active_states:exhausted,crash_transitions:crashes};
}
console.log(JSON.stringify(lifecycle02(),null,2));
