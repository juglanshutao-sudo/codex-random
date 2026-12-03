const assert = require('node:assert/strict');
const {encode,candidates,sample,solve,ids} = require('../core.js');
for (let n = 0; n < 1000; n++) assert.deepEqual(candidates(encode(n)),[n]);
const r = sample(), joint = solve(r);
assert.equal(joint.count,9);
assert.equal(new Set(joint.witnesses.map(w => JSON.stringify(w))).size,2);
for (const w of joint.witnesses) {
  for (const id of ids) assert.ok(joint.domains[id].includes(w[id]));
  assert.equal(w.P1+w.P2,w.T1);
}
console.log("roundTrips",1000,"complete examples",JSON.stringify([101,100,1,209].map(v=>({v,knots:encode(v)}))));
console.log("two missing units",JSON.stringify(joint));
r.cords.P1[2] = {kind:"eight"};
assert.equal(solve(r).count,1);
console.log("one recovered",JSON.stringify(solve(r).witnesses));
assert.equal(solve(sample("conflict")).count,0);
console.log("conflict",JSON.stringify(solve(sample("conflict"))));
