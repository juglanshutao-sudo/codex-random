"use strict";
const assert=require("node:assert/strict");
const E=require("../engine.js");
// A tiny separate model. Each parcel is a list of (x,y,price) trees.
// Enumerate literal allocations to both players, then back up terminal scores.
function brute(trees,cutter,remaining,owner,banked=[0,0]){
  const outcomes=[];
  for(const axis of [0,1]) {
    const ticks=[...new Set(trees.map(t=>t[axis]))].sort((a,b)=>a-b).slice(1);
    for(const k of ticks) {
      const halves=[trees.filter(t=>t[axis]<k),trees.filter(t=>t[axis]>=k)];
      const picks=[];
      for(const pick of [0,1]) {
        const copy=[...banked], other=1-cutter, seat=halves[1-pick];
        copy[other]+=halves[pick].reduce((n,t)=>n+t[2],0);
        if(remaining===1 || seat.length===1){
          copy[cutter]+=seat.reduce((n,t)=>n+t[2],0); picks.push(copy[owner]);
        } else picks.push(brute(seat,other,remaining-1,owner,copy));
      }
      outcomes.push((1-cutter===owner?Math.max:Math.min)(...picks));
    }
  }
  return (cutter===owner?Math.max:Math.min)(...outcomes);
}
let checked=0;
for(const [w,h] of [[1,2],[2,1],[2,2],[3,2]]){
  for(let mask=0;mask<2**(w*h);mask++) {
    const trees=Array.from({length:w*h},(_,i)=>[i%w,Math.floor(i/w),(mask>>i)&1]);
    const rows=Array.from({length:h},(_,i)=>trees.slice(i*w,(i+1)*w).map(t=>t[2]).join(""));
    const o={rows,prices:[[0,1],[0,1]]};
    for(const owner of [0,1]) for(const cutter of [0,1]) for(const depth of [1,2,3]){
      const wanted=brute(trees,cutter,depth,owner);
      const got=E.solver(o,owner).value([0,0,w,h],cutter,depth);
      assert.equal(got,wanted);checked++;
    }
  }
}
console.log(JSON.stringify({oraclePositions:checked,matched:checked}));
for(const o of E.orchards){
  const seen=new Set(), mill=E.solver(o,1);
  function walk(s){
    if(!s.rect){
      assert.equal(s.plots.reduce((n,p)=>n+E.area(p.r),0),o.rows.length*o.rows[0].length);
      for(let y=0;y<o.rows.length;y++)for(let x=0;x<o.rows[0].length;x++)assert.equal(s.plots.filter(p=>E.contains(p.r,x,y)).length,1);
      seen.add(s.scores[0]);return;
    }
    for(const c of s.cutter?[mill.cut(s)]:E.cuts(s.rect)){
      for(const pick of s.cutter?[0,1]:[mill.pick(s,c)])walk(E.apply(o,s,{...c,pick}));
    }
  }
  walk(E.initial(o));
  const scores=[...seen].sort((a,b)=>a-b);
  console.log(JSON.stringify({orchard:o.name,scores,goal:o.goal}));
  assert.ok(scores.at(-1)>=o.goal && scores[0]<o.goal, "The contract needs both completion and failure routes");
}
