'use strict';

const { test } = require('node:test');
const assert = require('node:assert/strict');
const { repair } = require('../src/repair.js');
const { routeCost, separated } = require('./repair-spike.cjs');

test('wraparound closure changes precisely the future blocked landings, including a final landing', () => {
  const base = Object.freeze([0, 11, 95, 27, 1, 75, 94]);
  const result = repair(base, 96, 2, 0);
  assert.deepEqual(result.blocked, [94, 95, 0, 1, 2]);
  assert.deepEqual(result.changed, [4, 6]);
  assert.notEqual(result.path, base);
  assert.deepEqual(result.path.slice(0, 3), [0, 11, 95]); // Last wound pin may be closed.
  assert.equal(result.path[3], 27);
  assert.equal(result.path[5], 75);
  assert.equal(result.path.length, 7);
  for (let i = 3; i < result.path.length; i++) {
    assert.ok(!result.blocked.includes(result.path[i]));
    assert.ok(separated(result.path[i - 1], result.path[i], 96));
  }
  assert.ok(Math.abs(result.cost - routeCost(base, result.path, 96)) < 1e-8);
  assert.deepEqual(repair(base, 96, 2, 0), result);
});

test('the closest feasible pair minimizes integrated displacement, including both unchanged anchors', () => {
  const base = [0, 38, 42, 51];
  const result = repair(base, 96, 0, 40);
  assert.deepEqual(result.path, [0, 37, 43, 51]);
  assert.deepEqual(result.changed, [1, 2]);
  const expected = 43.579046337718744; // Exhaustive result for all 6,529 feasible pairs.
  assert.ok(Math.abs(result.cost - expected) < 1e-8);
});

test('the outgoing anchor can make a farther first landing cheaper for the whole route', () => {
  const base = [0, 38, 42, 46];
  const greedy = [0, 37, 50, 46];
  const plan = repair(base, 96, 0, 40);
  assert.deepEqual(plan.path, [0, 43, 37, 46]);
  assert.ok(plan.cost < .65 * routeCost(base, greedy, 96));
  assert.ok(Math.abs(plan.cost - routeCost(base, plan.path, 96)) < 1e-8);
});

test('a tie between equally distant replacements consistently selects the lower numbered pin', () => {
  const original = [0, 48, 0];
  const result = repair(original, 96, 0, 48);
  assert.deepEqual(result.path, [0, 45, 0]); // An out-and-back remains physically possible.
});

test('a fully wound path, empty issue, and empty suffix have zero displacement', () => {
  for (const [base, prefix] of [[[], 0], [[3], 0], [[0, 38, 42, 51], 3], [[0, 13, 25], 0]]) {
    const plan = repair(base, 96, prefix, 40);
    assert.deepEqual(plan.path, base);
    assert.deepEqual(plan.changed, []);
    assert.equal(plan.cost, 0);
    assert.notEqual(plan.path, base);
  }
});

test('malformed plans and impossible control values are rejected before repair', () => {
  assert.throws(() => repair([], 80, 0, 0), RangeError);
  assert.throws(() => repair(null, 96, 0, 0), TypeError);
  assert.throws(() => repair([0, 20], 96, 2, 5), RangeError);
  assert.throws(() => repair([0, 20], 96, -.5, 5), RangeError);
  assert.throws(() => repair([0, 20], 96, 0, 96), RangeError);
  assert.throws(() => repair([0, 20], 96, 0, 5.1), RangeError);
  assert.throws(() => repair([0, 96], 96, 0, 40), RangeError);
  assert.throws(() => repair([0, 1], 96, 0, 40), RangeError);
});
