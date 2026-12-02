import assert from "node:assert/strict";
import { valid, equalScore, renderScore, solutions, EMPTY } from "../engine.mjs";
import { wildGrove, validSeed } from "../wild.mjs";
const keys=new Set(),sizes=new Set();
for(const seed of [...Array.from({length:512},(_,i)=>i+1),999999]){
  const a=wildGrove(seed),b=wildGrove(seed);
  assert.deepEqual(a,b);sizes.add(a.n);keys.add(JSON.stringify(a.target));
  assert(a.target.some(row=>row.some(count=>count>1)));
  const answers=solutions(a.target);
  assert(answers.length>0);
  for(const s of answers) {
    assert(valid(s,a.n) && equalScore(renderScore(s),a.target));
    assert.equal(s.filter(id=>id!==EMPTY).length,a.rings);
    assert([0,1,2].every(id=>s.includes(id)));
  }
}
assert.equal(sizes.size,4);
for(const invalid of [0,-1,1.5,1000000,"123",NaN]) {
  assert.equal(validSeed(invalid),false);
  assert.throws(()=>wildGrove(invalid),RangeError);
}
assert.deepEqual(wildGrove(412).target,[[0,1,0,2,1,0,0],[0,0,1,0,0,1,0],[0,0,0,1,0,0,1]]);
console.log("513 reproducible seeds generated; "+keys.size+" distinct target scores in sample; 7, 8, 9, 10 beats all present. Exact solutions, instrument mix, doubled notes, invalid seeds and frozen seed-412 score passed.");

// Enumerate complete legal score programs without the engine's column pruning.
// Compare complete solution sets for one generated score at every supported size.
const kernels=[[0,2,2,3],[1,0,1,2],[0,1,2,2]];
for(const n of [7,8,9,10]){
  let seed=1,g;
  do {g=wildGrove(seed++);}while(g.n!==n);
  const slots=Array(n).fill(-1),last=[-10,-10,-10],answers=[];
  let checked=0;
  function brute(t){
    if(t===n){
      checked++;
      const out=Array.from({length:3},()=>Array(n).fill(0));
      for(let i=0;i<n;i++)if(slots[i]>=0){
        const [direct,echo,delay]=kernels[slots[i]];
        out[direct][i]++;out[echo][i+delay]++;
      }
      if(out.every((row,p)=>row.every((x,i)=>x===g.target[p][i])))answers.push(slots.join(","));
      return;
    }
    slots[t]=-1;brute(t+1);
    for(let id=0;id<3;id++){
      const [, ,delay,gap]=kernels[id];
      if(t+delay>=n || t-last[id]<gap)continue;
      const prev=last[id];last[id]=t;slots[t]=id;brute(t+1);last[id]=prev;
    }
  }
  brute(0);
  assert.deepEqual(answers.sort(),solutions(g.target).map(s=>s.join(",")).sort());
  console.log(n+" beats, seed "+g.seed+": independent full-schedule enumeration checked "+checked+" legal schedules and matched the exact solver.");
}
