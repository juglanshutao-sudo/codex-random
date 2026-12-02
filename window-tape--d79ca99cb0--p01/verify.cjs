'use strict';
const A=require('node:assert/strict');
const T=require('./engine.js');

function cuts(n,k,prefix=[0]) {
  if (prefix.length===k) return [prefix];
  const out=[];
  for (let j=prefix.at(-1)+1;j<=n-(k-prefix.length)+1;j++) {
    if (j<n) out.push(...cuts(n,k,[...prefix,j]));
  }
  return out;
}
let tested=0, plans=0;
let state=39623;
function rnd(){state=(Math.imul(state,1664525)+1013904223)>>>0;return state;}
for(let n=1;n<=9;n++){
  for(let run=0;run<2;run++){
    const c=Array.from({length:n},()=>1+rnd()%17);
    const tape=T.fullTape(c);
    const fd=(T.evaluate(c,.370001)-T.evaluate(c,.369999))/2e-6;
    A.ok(Math.abs(fd-tape.gradient)<1e-7);
    for(let k=1;k<=n;k++) for(let w=1;w<=n;w++) {
      const got=T.execute(c,T.schedule(c,k,w,'optimal'),w);
      let best=Infinity;
      const candidates=cuts(n,k);
      for(const starts of candidates) {
        const r=T.execute(c,starts,w);
        A.equal(r.value,tape.value);A.equal(r.gradient,tape.gradient);
        A.equal(r.terms,r.calls.reduce((s,x,i)=>s+x*c[i],0));
        A.ok(r.peakSlots<=k+w);
        A.deepEqual(r.trace.flatMap(t=>Array.from({length:t.end-t.lo},(_,i)=>t.end-i-1)),
          Array.from({length:n},(_,i)=>n-i-1));
        best=Math.min(best,r.terms);plans++;
      }
      A.equal(got.terms,best);
      tested++;
    }
  }
}
A.throws(()=>T.schedule([0],1,1,'even'),RangeError);
A.throws(()=>T.execute([1,2,3],[0,0],1),RangeError);
const experiments=[];
for(const profile of ['cluster','spikes','uniform']) {
  const c=T.profile(profile);
  for(const shift of [0,1,4,8,16,32]) {
    const policies={};
    for(const p of ['even','quantile','optimal']){
      const starts=T.schedule(T.shifted(c,shift),4,4,p);
      const result=T.execute(c,starts,4);
      A.equal(result.gradient,T.fullTape(c).gradient);
      policies[p]={starts,terms:result.terms,peak:result.peakSlots};
    }
    experiments.push({profile,shift,policies,saving:1-policies.optimal.terms/policies.even.terms});
  }
}
console.log(JSON.stringify({seed:39623,dpCases:tested,executedPlans:plans,experiments},null,2));
