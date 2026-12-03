'use strict';
const A=require('node:assert/strict');
const T=require('./engine.js');
const checks=[];
for (const [label,run,pattern] of [
  ['sparse costs',()=>T.schedule([8,,,2],2,2,'even'),/阶段/],
  ['sparse executed costs',()=>T.execute([8,,,2],[0,2],2),/阶段/],
  ['sparse reference',()=>T.fullTape([1,,2]),/阶段/],
  ['sparse forward',()=>T.evaluate([1,,2],0.37),/阶段/],
  ['sparse forecast',()=>T.shifted([1,,2],0),/阶段/],
  ['sparse cuts',()=>T.execute([1,1,1,1],[0,,3],2),/快照/],
  ['empty cuts',()=>T.execute([1],[],1),/快照/],
  ['non-array cuts',()=>T.execute([1],null,1),/快照/],
  ['invalid allocation',()=>T.budgetSweep([1],[1],3),/槽数/],
]){
  A.throws(run,e=>e instanceof RangeError && pattern.test(e.message));
  checks.push(label);
}

// Count the windows in which a stage occurs. This oracle never simulates a replay.
function closed(cost,starts,w){
  let total=0;
  for (let s=0;s<starts.length;s++) {
    const a=starts[s], b=starts[s+1]??cost.length;
    for (let i=a;i<b;i++) total+=cost[i]*Math.ceil((b-1-i)/w);
  }
  return total;
}
let checked=0;
const budgets=[];
for (const p of ['cluster','spikes','uniform','terminal']) {
  const cost=T.profile(p), reference=T.fullTape(cost);
  for (const shift of [0,8,16]) for (const budget of [4,6,8,12]) {
    const forecast=T.shifted(cost,shift);
    const rows=T.budgetSweep(cost,forecast,budget);
    A.equal(rows.length,budget-1);
    for (const [s,r] of rows.entries()){
      A.equal(r.k,s+1);A.equal(r.k+r.w,budget);A.ok(r.peak<=budget);
      A.equal(r.expected,closed(forecast,r.starts,r.w));
      A.equal(r.observed,closed(cost,r.starts,r.w));
      const executed=T.execute(cost,r.starts,r.w);
      A.equal(executed.gradient,reference.gradient);
      A.equal(executed.value,reference.value);
      A.equal(executed.calls.at(-1),0);
      // Independently reconstruct exact per-window calls from the two endpoint arrays.
      for(const window of executed.trace){
        const terms=cost.slice(window.start,window.end-1).reduce((a,b)=>a+b,0);
        A.equal(window.terms,terms);
      }
      checked++;
    }
    const minExpected=Math.min(...rows.map(r=>r.expected));
    const minObserved=Math.min(...rows.map(r=>r.observed));
    budgets.push({profile:p,shift,budget,rows,
      predicted:rows.filter(r=>r.expected===minExpected).map(r=>r.k),
      observed:rows.filter(r=>r.observed===minObserved).map(r=>r.k)});
  }
}
// Independent across both axes: every allowed allocation and every partition.
let shortBudgetQueries=0, shortPlans=0;
for (let n=2;n<=10;n++){
  const cost=Array.from({length:n},(_,i)=>1+((i+2)*(i+11)*7)%32);
  for (let budget=2;budget<=2*n;budget++){
    let best=Infinity;
    for (let mask=0;mask<(1<<(n-1));mask++) {
      const starts=[0];
      for(let i=1;i<n;i++) if(mask & (1<<(i-1))) starts.push(i);
      const w=budget-starts.length;
      if (w<1 || w>n) continue;
      best=Math.min(best,closed(cost,starts,w));
      shortPlans++;
    }
    const rows=T.budgetSweep(cost,cost,budget);
    A.equal(best,Math.min(...rows.map(r=>r.observed)));
    shortBudgetQueries++;
  }
}
const terminal=T.profile('terminal');
let min=Infinity, ties=0, partitions=0;
for(let a=1;a<62;a++) for(let b=a+1;b<63;b++) for(let c=b+1;c<64;c++){
  const score=closed(terminal,[0,a,b,c],4);
  if(score<min) {min=score;ties=0;}
  if(score===min) ties++;
  partitions++;
}
const terminalPolicies={};
for (const policy of ['even','quantile','optimal']){
  const starts=T.schedule(terminal,4,4,policy), r=T.execute(terminal,starts,4);
  terminalPolicies[policy]={starts,terms:r.terms,terminalStageCalls:r.calls.at(-1)};
}
A.deepEqual([partitions,min,ties],[39711,144,35]);
A.deepEqual(Object.values(terminalPolicies).map(p=>p.terms),[144,328,144]);
console.log(JSON.stringify({checks,checkedAllocations:checked,shortBudgetQueries,shortPlans,terminalOracle:{partitions,min,ties,terminalPolicies},budgets},null,2));
