const { test } = require('node:test');
const assert = require('node:assert/strict');
const { fit, aspect, viewBox } = require('./lens.js');

test('meet, slice, none, and nonzero origin', () => {
  assert.deepEqual(fit([10,-5,100,50], 100,100,'xMaxYMax meet').matrix, [1,1,-10,55]);
  assert.deepEqual(fit([10,-5,100,50], 100,100,'xMidYMid slice').matrix, [2,2,-70,10]);
  assert.deepEqual(fit([10,-5,100,50], 100,100,'none').matrix, [1,2,-10,10]);
});
test('letterboxing and source crop use distinct units', () => {
  assert.deepEqual(fit([0,0,100,50], 100,100,'xMidYMid meet').padding,[0,25,0,25]);
  assert.deepEqual(fit([0,0,100,50], 100,100,'xMidYMid slice').crop,[25,0,25,0]);
});
test('reject syntax or dimensions outside the contract', () => {
  assert.throws(() => aspect('xMidYMid broken'));
  assert.throws(() => viewBox('0,0,0,10'));
  assert.throws(() => viewBox('0,,0,10,10'));
  assert.throws(() => fit([0,0,1,1],Infinity,10,'none'));
});
