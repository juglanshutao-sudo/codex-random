const assert=require("node:assert/strict");
const R=require("../engine"), levels=require("../levels");
const corridor={map:[".1."],period:3,start:[0,0],flood:{"1":[1]},mail:[{from:[1,0],to:[2,0]}]};
assert.equal(R.step(corridor,R.initial(corridor),"E"),null);
assert.deepEqual(R.solve(corridor).witness,["WAIT","E","E"]);
assert.deepEqual(R.solve(corridor).exhaustedLayers,[1,1,2]);
assert.equal(R.solve({...corridor,flood:{"1":[0,1,2]}}),null);
const order={...corridor,map:["..."],mail:[{from:[2,0],to:[1,0]}]};
assert.equal(R.replay(order,["E"]).delivered,0);
assert.equal(R.solve(order).minimum,3);
assert.throws(()=>R.replay(order,["E","E","W","WAIT"]),/turn 4/);
assert.throws(()=>R.replay(order,["__proto__"]),/turn 1/);
for (const [i,l] of levels.entries()){
  const proof=R.solve(l);assert.equal(proof.minimum,[7,8,15,14,26,17][i]);
  assert(R.done(l,R.replay(l,proof.witness)));assert.equal(proof.exhaustedLayers.length,proof.minimum);
  console.log(l.id,proof.minimum,proof.exhaustedLayers.reduce((a,b)=>a+b,0),"states exhausted before goal depth");
}
console.log("Passed forced wait, impassable gate, pre-collection drop, post-completion and illegal input checks.");
const last=levels.at(-1), approach=["SE","SE","WAIT","WAIT","WAIT","E"];
assert(R.solve(last,R.replay(last,approach)));
assert.equal(R.solve(last,R.replay(last,[...approach,"E"])),null);
console.log("Last Post Strait: returning from the first shoal is possible; the next step strands uncollected mail.");
