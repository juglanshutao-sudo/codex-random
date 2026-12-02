"use strict";
const assert=require("node:assert/strict");
const H=require("../engine.js"), levels=require("../levels.js");
for(const l of levels){
  const {wins,examined}=H.enumerate(l), best=wins[0];
  assert.equal(best.length,l.par);
  const shortest=wins.filter(w=>w.length===l.par).length;
  const states=H.trace(l,best);
  assert.ok(H.solved(states.at(-1)));
  assert.ok(states.slice(1).some(s=>s.exchanges.length));
  let failedPermutation=false;
  function perm(prefix,left) {
    if(!left.length) failedPermutation ||= !H.solved(H.trace(l,prefix).at(-1));
    else left.forEach((id,i)=>perm([...prefix,id],left.filter((_,j)=>j!==i)));
  }
  perm([],best);
  assert.ok(failedPermutation);
  console.log(l.name,JSON.stringify({states:examined,par:l.par,shortest,winningPrograms:wins.length,example:best.map(x=>String.fromCharCode(65+x)).join(""),orderMatters:true}));
}
assert.throws(()=>H.trace(levels[0],[1,1]));
assert.throws(()=>H.trace(levels[0],[5]));
const z={start:[0,2],routes:[[1],[1]],deck:[{move:[1,1]}]};
const end=H.trace(z,[0]).at(-1);
assert.ok(H.solved(end));
assert.equal(end.exchanges[0].time,1);
assert.deepEqual(end.stops.map(x=>x.cargo),[1,0]);
console.log("invalid/reused cards, exact endpoint exchange before simultaneous delivery: PASS");
