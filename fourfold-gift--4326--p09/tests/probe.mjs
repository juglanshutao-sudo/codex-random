import assert from 'node:assert/strict';

const opening = [0, 2, 4];
const legal = Array.from({length: 16}, (_, i) => i).filter(i => !opening.includes(i));
const common = values => {
  const allOne = values.reduce((a, b) => a & b, 15);
  const allZero = values.reduce((a, b) => a & ~b, 15);
  return allOne | allZero;
};
const dangerous = legal.filter(i => common([...opening, i]) !== 0);
const safe = legal.filter(i => !dangerous.includes(i));
assert(dangerous.includes(6));
assert(safe.includes(9));
assert.equal(dangerous.length + safe.length, 13);
console.log('A1 A2 A3 have pieces 0,2,4. If offered 6, A4 wins (shared bits ' + common([0,2,4,6]).toString(2).padStart(4,'0') + ').');
console.log('Immediately losing gifts:', dangerous.join(','), '| Other gifts:', safe.join(','));
