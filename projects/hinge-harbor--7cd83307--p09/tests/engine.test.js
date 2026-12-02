'use strict';
const assert = require('node:assert/strict');
const E = require('../src/engine.js');
const levels = require('../src/levels.js');
const proofs = [];
// This verifier moves the four literal cell values, then searches forward from
// the start. It shares neither the search direction nor ring indexing code.
function independentMove(state,p,s) {
  const row = state.length/2, positions=[p,p+1,p+row,p+row+1];
  const values = positions.map(i=>state[i]);
  const next = [...state];
  (s === 1 ? [2,0,3,1] : [1,3,0,2]).forEach((v,i)=>next[positions[i]]=values[v]);
  return next.join('');
}
function forward(level) {
  const target = [...level.start].sort().join('');
  const pending = [[level.start,'']], seen = new Set([level.start]);
  for (let i = 0; i < pending.length; i++) {
    const [state,path] = pending[i];
    if (state === target) return {par:path.length,certificate:path,expanded:i+1};
    level.signs.forEach((sign,p)=>{
      const result = independentMove(state,p,sign);
      if (!seen.has(result)) {seen.add(result);pending.push([result,path+'ABC'[p]]);}
    });
  }
  return null;
}
for (const l of levels) {
  const proof = forward(l);
  assert.equal(proof.par,l.par);
  const answer = E.solution(l.start,l.signs);
  assert.equal(answer.length,proof.par);
  assert.equal(E.boardAfter(l,answer),E.goal(l.signs.length+1));
  assert(E.validRun(l,answer));
  assert.equal(E.validRun(l,[...answer,0]),false);
  for (const bad of [null,[-1],[l.signs.length],[0.5],['0'],Array(l.limit+1).fill(0)])
    assert.equal(E.validRun(l,bad),false);
  proofs.push({berth:l.name,...proof});
}
assert.equal(E.solution('213456',[1,-1]),null);
assert.deepEqual(E.solution('123456',[1,-1]),[]);
console.log(JSON.stringify(proofs,null,2));
