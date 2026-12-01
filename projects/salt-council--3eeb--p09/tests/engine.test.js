const assert=require("node:assert/strict");
const fs=require("node:fs");
const G=require("../engine.js");
const zero=[0,0,0,0], tie=G.settle([7,6,3,4],[[3,5,0,0],[3,0,5,0],[2,0,6,0]]);
assert.deepEqual(tie.districts[0],{counts:[3,3,2],winners:[0,1],award:3});
assert.equal(tie.districts[3].winners.length,0);
assert.deepEqual(tie.gain,[9,3,3]);
const ring=G.settle([3,4,5,6],[[4,0,0,4],[0,4,4,0],[2,2,2,2]]);
assert.deepEqual(ring.links,[2,2,0]);
assert.deepEqual(ring.gain,[11,11,0]);
const seed="白鹭湾",hs=[],a=G.play(seed,hs,[5,3,0,0]),b=G.play(seed,hs,[0,0,3,5]);
assert.deepEqual(a.orders.slice(1),b.orders.slice(1));
assert.throws(()=>G.play(seed,[],[2,3,0,0]));
assert.throws(()=>G.play(seed,[],[4,2,2,-1]));
assert.equal(new Set(G.season(seed).map(t=>t.name)).size,6);
for(const seed of ["probe-0","probe-3","probe-19","海湾","<盐>"]){
  const h=[];
  for(const t of G.season(seed)){
    const ranks=[0,1,2,3].sort((a,b)=>t.prices[b]-t.prices[a]),o=[0,0,0,0];
    [4,3,1,0].forEach((v,i)=>o[ranks[i]]=v);
    h.push(G.play(seed,h,o));
    const save=G.encode(seed,h,zero,"reveal");
    assert.deepEqual(G.decode(JSON.parse(JSON.stringify(save))).history,h);
  }
  assert.throws(()=>G.play(seed,h,[2,2,2,2]));
}
const base=G.encode(seed,[],zero,"plan");
for(const extra of [{draft:[8,1,0,0]},{stage:"reveal"},{moves:[null]},{seed:""},{version:2},{format:"other"},{draft:[0,0,0,-1]}])
  assert.throws(()=>G.decode({...base,...extra}));
const raw=JSON.parse(fs.readFileSync(__dirname+"/../evidence/v0-probe.json","utf8")).raw;
for(const kind of ["win","loss"]){
  const [seed]=raw.find(([,me,b,c])=>kind==="win"?me>Math.max(b,c):me<Math.max(b,c));
  const sample=JSON.parse(fs.readFileSync(__dirname+"/../samples/"+kind+".json","utf8"));
  assert.equal(sample.seed,seed);
  const scores=G.totals(G.decode(sample).history);
  assert(kind==="win"?scores[0]>Math.max(...scores.slice(1)):scores[0]<Math.max(...scores.slice(1)));
  console.log(kind,seed,scores.join(" / "));
}
console.log("PASS ties, empty field, ring adjacency, simultaneous forecasts, seed replay, invalid files and six-tide limit.");
const round={tide:{prices:[7,5,4,3]},orders:[[3,0,1,4],[1,4,3,0],[1,4,2,1]]};
const before=JSON.stringify(round);
const original=G.settle(round.tide.prices,round.orders);
assert.deepEqual(original.edges,[{from:3,to:0,house:0}]);
const alt=G.tryTransfer(round,0,2);
assert.deepEqual(alt.gain,[12,6,2]);
assert.equal(JSON.stringify(round),before);
assert.throws(()=>G.tryTransfer(round,1,2));
assert.throws(()=>G.tryTransfer(round,0,0));
assert.throws(()=>G.tryTransfer(round,0,4));
const swing={tide:{prices:[7,5,4,3]},orders:[[3,0,1,4],[2,4,2,0],[1,4,2,1]]};
const switched=G.tryTransfer(swing,0,2);
assert.deepEqual(switched.gain,[7,6,3]);
assert.equal(switched.links[0],0);
console.log("PASS ledger identifies D—A and computes immutable one-worker changes including majority ties and broken routes.");
