const test = require('node:test');
const assert = require('node:assert/strict');

require('../model.js');
require('../studies.js');
const { initial, measure, setPivot, swap } = globalThis.MobileModel;
const studies = globalThis.MobileStudies;

const fork = {
  arms: [
    { id: 'top', mass: 20, span: 40, rise: 2, start: 55, loads: [
      { at: 20, arm: 'left' }, { at: 80, arm: 'right' }
    ] },
    { id: 'left', mass: 8, span: 20, rise: 2, start: 50, loads: [
      { at: 0, leaf: 'a' }, { at: 100, leaf: 'b' }
    ] },
    { id: 'right', mass: 6, span: 20, rise: 2, start: 38.8, loads: [
      { at: 25, leaf: 'c' }, { at: 75, leaf: 'd' }
    ] }
  ],
  leaves: { a: { mass: 12 }, b: { mass: 20 }, c: { mass: 26 }, d: { mass: 8 } }
};

function close(actual, expected) {
  assert.ok(Math.abs(actual - expected) < 1e-9, `expected ${expected}, got ${actual}`);
}

test('each rod contributes its own mass at its midpoint', () => {
  const result = measure(fork, initial(fork));
  const { top, left, right } = result.arms;
  // Both lower assemblies weigh 40 g. Their equal loads center the 20 g top rod.
  close(top.mass, 100);
  close(top.center, 50);
  close(top.torque, -200);
  close(top.angle, -45);
  close(left.mass, 40);
  close(left.center, 60);
  close(left.torque, 80);
  close(left.angle, 45);
  close(right.mass, 40);
  close(right.center, 38.75);
  assert.deepEqual([top.balanced, left.balanced, right.balanced], [false, false, true]);
  assert.deepEqual([result.balanced, result.total, result.complete], [1, 3, false]);
});

test('moving a child pivot levels the child and preserves the parent load', () => {
  const start = initial(fork);
  const snapshot = structuredClone(start);
  const before = measure(fork, start);
  const after = measure(fork, setPivot(fork, start, 'left', 60));
  assert.deepEqual(start, snapshot);
  assert.deepEqual(after.arms.top, before.arms.top);
  assert.deepEqual(after.arms.right, before.arms.right);
  close(after.arms.left.torque, 0);
  close(after.arms.left.angle, 0);
  assert.equal(after.balanced, 2);
  assert.equal(after.complete, false);
});

test('interchanging leaves across branches transfers load and reverses exactly', () => {
  const start = initial(fork);
  const snapshot = structuredClone(start);
  const changed = swap(fork, start, 'a', 'c');
  const { top, left, right } = measure(fork, changed).arms;
  assert.deepEqual(start, snapshot);
  assert.deepEqual(changed.pivots, snapshot.pivots);
  assert.deepEqual(changed.leaves, { a: 'c', b: 'b', c: 'a', d: 'd' });
  close(left.mass, 54);
  close(right.mass, 26);
  close(left.center, 2400 / 54);
  close(right.center, 1200 / 26);
  close(top.mass, 100);
  close(top.center, 41.6);
  close(top.torque, -536);
  const restored = swap(fork, changed, 'c', 'a');
  assert.deepEqual(restored, snapshot);
  assert.deepEqual(measure(fork, restored), measure(fork, snapshot));
});

test('pivot values stay within 10–90% and round to tenths', () => {
  const start = initial(fork);
  for (const [value, expected] of [[-50, 10], [100, 90], [62.34, 62.3], [62.36, 62.4]]) {
    const moved = setPivot(fork, start, 'left', value);
    assert.deepEqual(moved.pivots, { ...start.pivots, left: expected });
    assert.deepEqual(moved.leaves, start.leaves);
    assert.equal(start.pivots.left, 50);
  }
});

test('the 1.5° balance limit includes the boundary on both sides', () => {
  // The suspension is 1 cm from the center of mass along a 100 cm rod.
  for (const angle of [1.49999, 1.5, 1.50001]) {
    const rise = 1 / Math.tan(angle * Math.PI / 180);
    for (const direction of [-1, 1]) {
      const study = { arms: [{ id: 'rod', mass: 11, span: 100, rise,
        start: 50 - direction, loads: [] }], leaves: {} };
      const result = measure(study, initial(study));
      const expected = angle <= 1.5;
      close(result.arms.rod.angle, direction * angle);
      close(result.arms.rod.torque, direction * 11);
      assert.equal(result.arms.rod.balanced, expected);
      assert.equal(result.balanced, Number(expected));
      assert.equal(result.complete, expected);
    }
  }
});

test('there are three individually addressable studies', () => {
  assert.equal(studies.length, 3);
  assert.equal(new Set(studies.map(study => study.id)).size, studies.length);
});

for (const study of studies) {
  test(`${study.id} is one connected mobile with every leaf hung once`, () => {
    const arms = new Map(study.arms.map(arm => [arm.id, arm]));
    assert.equal(arms.size, study.arms.length);
    const children = new Set();
    const slots = [];
    for (const arm of arms.values()) {
      assert.ok(arm.span > 0 && arm.rise > 0 && arm.mass > 0);
      assert.ok(arm.start >= 10 && arm.start <= 90);
      for (const load of arm.loads) {
        assert.ok(load.at >= 0 && load.at <= 100);
        assert.notEqual(load.arm === undefined, load.leaf === undefined);
        if (load.leaf !== undefined) {
          slots.push(load.leaf);
        } else {
          assert.ok(arms.has(load.arm) && !children.has(load.arm), 'child requires one parent');
          children.add(load.arm);
        }
      }
    }
    const roots = study.arms.filter(arm => !children.has(arm.id));
    assert.equal(roots.length, 1);
    const reached = new Set();
    function visit(arm) {
      assert.ok(!reached.has(arm.id), 'cycle in mobile');
      reached.add(arm.id);
      for (const load of arm.loads) {
        if (load.arm !== undefined) visit(arms.get(load.arm));
      }
    }
    visit(roots[0]);
    assert.equal(reached.size, arms.size);
    const ids = Object.keys(study.leaves).sort();
    assert.deepEqual(slots.sort(), ids);
    const state = initial(study);
    assert.deepEqual(state.leaves, Object.fromEntries(ids.map(id => [id, id])));
    for (const id of ids) assert.ok(study.leaves[id].mass > 0);
    const rodMass = study.arms.reduce((sum, arm) => sum + arm.mass, 0);
    const totalMass = ids.reduce((sum, id) => sum + study.leaves[id].mass, rodMass);
    const weights = measure(study, state);
    close(weights.arms[roots[0].id].mass, totalMass);
    assert.equal(weights.total, arms.size);
  });

  test(`${study.id} can be balanced using the available pivot settings`, () => {
    let state = initial(study);
    assert.equal(measure(study, state).complete, false);
    // Use the same discrete pivot settings available to a player.
    for (const arm of study.arms) {
      let solved = false;
      for (let tenth = 100; tenth <= 900; tenth++) {
        const trial = setPivot(study, state, arm.id, tenth / 10);
        if (Math.abs(measure(study, trial).arms[arm.id].angle) <= 1.5) {
          state = trial;
          solved = true;
          break;
        }
      }
      assert.ok(solved, `no accessible suspension point for ${arm.id}`);
    }
    const result = measure(study, state);
    assert.equal(result.balanced, study.arms.length);
    assert.equal(result.complete, true);
  });

  test(`${study.id} permits every leaf arrangement and each can be leveled`, () => {
    const start = initial(study);
    const slots = Object.keys(start.leaves).sort();
    const signature = state => JSON.stringify(slots.map(slot => state.leaves[slot]));
    const seen = new Set([signature(start)]);
    const queue = [start];
    // Adjacent swaps generate every permutation of a finite list.
    for (const state of queue) {
      assert.deepEqual(Object.values(state.leaves).sort(), slots);
      let leveled = state;
      for (const [id, arm] of Object.entries(measure(study, state).arms)) {
        leveled = setPivot(study, leveled, id, arm.center);
      }
      assert.ok(measure(study, leveled).complete, signature(state));
      for (let i = 1; i < slots.length; i++) {
        const next = swap(study, state, slots[i - 1], slots[i]);
        const key = signature(next);
        if (!seen.has(key)) {
          seen.add(key);
          queue.push(next);
        }
      }
    }
    const permutations = slots.reduce((count, _, i) => count * (i + 1), 1);
    assert.equal(seen.size, permutations);
  });
}
