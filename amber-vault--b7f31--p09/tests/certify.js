const assert = require('node:assert/strict');
const engine = require('../engine.js');
const specs = require('../chambers.js');
const proofs = specs.map(spec => {
  const room = engine.build(spec);
  const proof = engine.solve(room);
  assert.ok(proof.path, spec.name + ' has no solution');
  let state = engine.initial(room);
  for (const action of proof.path) state = engine.step(room,state,action);
  assert.equal(state.status,'won');
  assert.equal(state.turn,proof.path.length);
  return {chamber:spec.name,period:spec.period,budget:spec.limit,shortest:state.turn,route:proof.path,visited:proof.inspected};
});
if(require.main===module)console.log(JSON.stringify(proofs,null,2));
module.exports=proofs;
