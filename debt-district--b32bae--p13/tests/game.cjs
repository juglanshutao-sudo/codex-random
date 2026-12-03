const assert=require("node:assert/strict");
const G=require("../game.js"), M=require("../engine.js");
const apply=G.apply;
let s=G.initial();
const original=G.balance(s);
s=apply(s,["move",0,-1]);
assert.equal(M.total(original),M.total(G.balance(s)));
assert.deepEqual(G.balance(apply(s,["undo"])),original);
assert.throws(()=>apply(s,["move",-1,1]));
assert.throws(()=>apply(s,["prove"]));
s=apply(s,["level",1]);
for(const attempt of [1,2,3]){
  assert.equal(s.attempt,attempt);
  s=apply(s,["dispatch"]);s=apply(s,["prove"]);
  assert.equal(s.outcome,"bankrupt");s=apply(s,["retry"]);
}
assert.equal(s.attempt,1);
s=apply(s,["level",3]);assert.throws(()=>apply(s,["judge"]));
s=apply(s,["take",5]);s=apply(s,["take",5]);assert.throws(()=>apply(s,["take",5]));
assert.equal(apply(s,["judge"]).outcome,"found");
assert.throws(()=>G.replay({format:"debt-district/1",events:[["move",5,1]]}));
assert.throws(()=>G.replay({format:"debt-district/1",events:Array(20001).fill(["select",0])}));
for(const d of G.levels) for(const i of d.graph.keys()) {
  const b=d.base;assert.deepEqual(M.move(d.graph,M.move(d.graph,b,i,1),i,-1),b);
}
console.log("Round retries, full three-attempt reset, reversibility, incomplete/overfull withdrawal and invalid archive checks passed.");
const analyze=require("../analyze.cjs");
const input=require("../examples/bridge-market.json");
assert.deepEqual(analyze(input).map(r=>[r.covered,r.count]),[[2,4],[4,4]]);
for(const patch of [{balances:[0,0]},{edges:[[0,1]]},{edges:[[0,0]]},{edges:[[0,1],[1,0]]},{withdrawals:-1},{grant_sites:[4]}]) {
  assert.throws(()=>analyze({...input,...patch}));
}
console.log("Custom graph input, exact coverage, malformed/disconnected/repeated edge rejection passed.");
