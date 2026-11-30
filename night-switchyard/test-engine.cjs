'use strict';

const { test } = require('node:test');
const assert = require('node:assert/strict');
const E = require('./engine.js');

function play(state, route) {
  for (const move of route) {
    state = E.apply(state, move);
    assert.ok(state, 'solver suggested an illegal move');
  }
  return state;
}

test('a consist keeps its left-to-right order through pull and push', () => {
  const state = { head: [6], tracks: [[3], [1, 2], [4]] };
  const pull = { dir: 'pull', track: 1, count: 2 };
  const pulled = E.apply(state, pull);
  assert.deepEqual(pulled, { head: [6, 1, 2], tracks: [[3], [], [4]] });
  const pushed = E.apply(pulled, { dir: 'push', track: 0, count: 2 });
  assert.deepEqual(pushed, { head: [6], tracks: [[1, 2, 3], [], [4]] });
  assert.deepEqual(state, { head: [6], tracks: [[3], [1, 2], [4]] });
  assert.deepEqual(E.apply(pulled, { ...pull, dir: 'push' }), state);
});

test('track length, head capacity and cargo identities are enforced', () => {
  const state = { head: [6, 7], tracks: [[1, 2, 3, 4, 5], [8], []] };
  assert.deepEqual(E.CAPS, [5, 3, 3]);
  assert.equal(E.HEAD_CAP, 3);
  assert.equal(E.isState(state), true);
  assert.equal(E.isState({ head: [1], tracks: [[1], [], []] }), false);
  assert.equal(E.isState({ head: [], tracks: [[], [1, 2, 3, 4], []] }), false);
  assert.equal(E.isState({ head: [8, 9], tracks: [[], [], []] }), false);
  for (const move of E.legalMoves(state)) {
    const after = E.apply(state, move);
    assert.ok(E.isState(after));
    assert.deepEqual(E.apply(after, {
      ...move, dir: move.dir === 'pull' ? 'push' : 'pull'
    }), state);
  }
  for (const move of [
    {dir:'push', track:0, count:1}, {dir:'pull', track:0, count:2},
    {dir:'pull', track:2, count:1}, {dir:'swap', track:1, count:1},
    {dir:'push', track:1, count:0}, {dir:'push', track:1, count:1.5},
    {dir:'pull', track:3, count:1}, null
  ]) assert.equal(E.apply(state, move), null);
});

test('a departure requires exactly the manifest and an empty lead', () => {
  assert.equal(E.won({ head: [], tracks: [[8, 4], [3], []] }, [8, 4]), true);
  assert.equal(E.won({ head: [], tracks: [[4, 8], [3], []] }, [8, 4]), false);
  assert.equal(E.won({ head: [], tracks: [[8, 4, 2], [3], []] }, [8, 4]), false);
  assert.equal(E.won({ head: [1], tracks: [[8, 4], [3], []] }, [8, 4]), false);
});

test('hints handle completed and impossible manifests', () => {
  const start = { head: [], tracks: [[4], [8, 2], [1]] };
  assert.deepEqual(E.solve(start, [4]), []);
  assert.deepEqual(E.solve(start, [8, 2, 4]), [
    { track: 1, dir: 'pull', count: 2 }, { track: 0, dir: 'push', count: 2 }
  ]);
  for (const target of [[1,1], [6], [], [, 8], [4,2,8,1,3,5]]) {
    assert.equal(E.solve(start, target), null);
  }
  const eight = { head: [1,2,3], tracks: [[4,5,6,7,8], [], []] };
  assert.equal(E.solve(eight, [4]), null);  // Seven cars cannot fit the two storage tracks.
});

test('every authored shift solves in increasing difficulty', () => {
  assert.ok(E.levels.length >= 5);
  assert.equal(new Set(E.levels.map(level => level.id)).size, E.levels.length);
  let previous = 0;
  for (const level of E.levels) {
    assert.ok(E.isState(level.start));
    assert.ok(level.name && level.brief);
    const route = E.solve(level.start, level.target);
    assert.ok(route.length > previous, level.name);
    assert.ok(E.won(play(level.start, route), level.target), level.name);
    previous = route.length;
  }
});

test('shortest routes agree with a full labeled reference search for a small yard', () => {
  // Two distinct cars are irrelevant to this manifest. Seed all fully labeled goals.
  const target = [8, 3];
  const queue = [];
  const distances = new Map();
  const key = state => JSON.stringify(state);
  function discover(state, distance) {
    if (distances.has(key(state))) return;
    distances.set(key(state), distance);
    queue.push(state);
  }
  for (const remainder of [[1, 2], [2, 1]]) {
    for (let split = 0; split <= 2; split++) {
      discover({head: [], tracks: [target, remainder.slice(0,split), remainder.slice(split)]}, 0);
    }
  }
  for (let i = 0; i < queue.length; i++) {
    const state = queue[i];
    const distance = distances.get(key(state));
    for (const move of E.legalMoves(state)) discover(E.apply(state, move), distance + 1);
  }
  assert.ok(queue.length > 200);
  for (let i = 0; i < queue.length; i += 11) {
    const state = queue[i];
    const route = E.solve(state, target);
    assert.equal(route.length, distances.get(key(state)));
    assert.ok(E.won(play(state, route), target));
  }
});
