const assert = require('node:assert/strict');
const {levels, begin, flight, run, choices} = require('../flock.js');
for (const level of levels) {
  const first = begin(level);
  const snapshot = JSON.stringify(first);
  for (const a of choices(first)) {
    const next = flight(level, first, a);
    assert.equal(JSON.stringify(first), snapshot);
    assert.deepEqual(next, run(level, [a]));
    assert.equal(next.turn, 1);
  }
}
const {count}=require('../flock.js');
const survey=require('../evidence/v0-routes.json');
levels.forEach((l,i)=>{
  const row=survey[i], end=run(l,row.witness), empty=run(l,l.winds.map(()=>0));
  assert.equal(count(end),l.birds.length); assert.ok(count(empty)<l.goal);
  assert.throws(()=>flight(l,end,0));
  let state=begin(l);
  for (const a of row.witness) {
    const next=flight(l,state,a);
    assert.ok(count(next)>=count(state));
    assert.equal(next.birds.length,l.birds.length);
    assert.ok(next.birds.every(b=>Number.isInteger(b.y)&&b.y>=0&&b.y<=12));
    assert.equal(next.flags,state.flags-Number(Boolean(a)));
    state=next;
  }
  const exhausted=run(l,Array(l.flags).fill(2));
  assert.deepEqual(choices(exhausted),[0]);
  assert.throws(()=>flight(l,exhausted,1));
  console.log(l.name+': all birds home '+count(end)+'; no flags '+count(empty)+'; winning routes '+row.wins);
});
