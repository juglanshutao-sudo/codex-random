const assert = require('node:assert/strict');
const f = require('../engine.js');
const distances = [1,2,2,3,4];
for (const [i,l] of f.levels.entries()) {
  const route = f.solve(l);
  assert.equal(route.length,distances[i]);
  assert.equal(f.status(l,f.play(l,route)), 'won');
  assert.deepEqual(f.play(l,route),f.play(l,route));
  assert.equal(f.solve({...l,shots:l.shots-1}),null);
  console.log(l.title, route.map(([w,d]) => String.fromCharCode(65+w)+'·'+f.names[d]).join(' → '));
}
const [one,,three] = f.levels;
assert.equal(f.status(one,f.cast(one,f.initial(),0,1).state),'damage');
assert.equal(f.status(one,f.cast(one,f.initial(),0,3).state),'spent');
const bFirst=f.cast(three,f.initial(),1,4).state;
assert.equal(bFirst.awake,1);
assert.equal(bFirst.open,1);
assert.equal(f.status(three,f.play(three,[[0,0],[1,4]])), 'damage');
assert.equal(f.status(three,f.play(three,[[1,4],[0,0]])), 'won');
const cycle=f.compile({radius:1,wells:[[-1,0]],buds:[[-1,1]],reserves:[],shots:1,turns:[[0,0,0],[1,0,3]]});
const echo=f.cast(cycle,f.initial(),0,0);
assert.equal(echo.trace.length,3);
assert.equal(f.status(cycle,echo.state),'spent');
assert.throws(()=>f.cast(one,echo.state,0,0));
assert.throws(()=>f.cast(one,f.initial(),0,6));
const both=f.compile({radius:2,wells:[[-1,0]],buds:[[1,-1]],reserves:[[0,1]],forks:[[0,0]],shots:1});
assert.equal(f.status(both,f.cast(both,f.initial(),0,0).state),'damage');
console.log('PASS: minimum budgets, directional order, failure precedence, dead-end, cycle termination and illegal actions.');
