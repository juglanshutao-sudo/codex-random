'use strict';
// A minimal hand-worked case. Stage evaluation adds its cost to the state.
// Pullbacks are omitted here: this spike only probes window replay and counts.
const assert = require('node:assert/strict');
const costs = [2, 7, 1, 4, 3];
function probe(starts, width) {
  const calls = [];
  for (let s = starts.length - 1; s >= 0; s--) {
    const start = starts[s];
    for (let end = starts[s + 1] ?? costs.length; end > start; end -= width) {
      for (let i = start; i < end - 1; i++) calls.push(i);
    }
  }
  return {starts, calls, terms: calls.reduce((v,i)=>v+costs[i],0)};
}
const even = probe([0,2], 2);
assert.deepEqual(even.calls, [2,3,0]);
assert.equal(even.terms, 7);
const trials = [1,2,3,4].map(cut => probe([0,cut],2));
console.log(JSON.stringify({costs,width:2,even,trials},null,2));
