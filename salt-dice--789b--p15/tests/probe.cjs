'use strict';
const assert = require('node:assert/strict');
// An intentionally tiny bag can be fully enumerated. Compare keeping the
// current load with exactly one more draw followed immediately by banking.
const bag = [2, 2, 5, 0];
function oneStep(load, bag, sieve) {
  return bag.map(v => v || sieve ? load + v : 0);
}
const rows = [2, 9, 12].map(load => {
  const outcomes = oneStep(load, bag, false);
  return { load, canBank: load, nextBankOutcomes: outcomes, expected: outcomes.reduce((a,b)=>a+b,0)/bag.length };
});
assert.deepEqual(rows.map(x=>x.expected),[3.75,9,11.25]);
const remaining = bag.slice(1);
assert.deepEqual(oneStep(12,remaining,true),[14,17,12]);
console.log(JSON.stringify({bag, conditionalFault:['1/4','1/3 after a +2'], rows, protectedAfterTwo:oneStep(12,remaining,true), criterion:'continue at 2; indifferent at 9; bank at 12', passed:true},null,2));
