import assert from 'node:assert/strict';
// Physical experiment, stacks read from crown to root.
const moving = ['F','A'], crossed = ['A','F','A'];
moving.push(crossed.shift());
assert.deepEqual(moving,['F','A','A']);
assert.deepEqual(crossed,['F','A']);
assert.equal(moving.length+crossed.length,5);
console.log('PASS five discs conserved; attacker gains one bottom layer; crossed crown switches to F.');
