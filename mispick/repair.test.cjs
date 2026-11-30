const test = require('node:test');
const assert = require('node:assert/strict');
const { cases, setup, apply, compare } = require('./repair.js');

// Coordinates are zero based in the model. These golden repairs come from
// reading each reference threading, treadling, tie-up or yarn sequence.
const repairs = {
  'missed-end': [[5, 1]],
  'skipped-pick': [[7, 0]],
  'rogue-warp': [[2, 0]],
  'crossed-weft': [[10, 1]],
  'loose-cord': [[2, 3]],
  'twin-ends': [[4, 3], [12, 3]],
};

test('authored faults have real drawdown differences and each intended edit makes progress', () => {
  assert.equal(cases.length, 6);
  for (const { id, kind } of cases) {
    const { draft, target, palette } = setup(id);
    let { count, mask } = compare(target, draft, palette);
    assert.ok(count > 0, id);
    assert.equal(mask.length, 256);
    assert.equal(count, mask.filter(Boolean).length, id);
    for (const [index, value] of repairs[id]) {
      assert.strictEqual(apply(draft, kind, index, value), draft);
      const next = compare(target, draft, palette).count;
      assert.ok(next < count, id);
      count = next;
    }
    assert.equal(count, 0, id);
    assert.deepEqual(draft, target, id);
  }
});

test('only the intended edit solves each single-fault case; no one edit can solve the double fault', () => {
  for (const { id, kind } of cases) {
    const solutions = [];
    const indexRange = kind === 'tieup' ? 4 : 16;
    const valueRange = ['warp', 'weft'].includes(kind) ? 3 : 4;
    for (let i = 0; i < indexRange; i++) for (let v = 0; v < valueRange; v++) {
      const { target, draft, palette } = setup(id);
      apply(draft, kind, i, v);
      if (compare(target, draft, palette).count === 0) solutions.push([i, v]);
    }
    assert.deepEqual(solutions, id === 'twin-ends' ? [] : repairs[id], id);
  }
  const { draft, target, palette } = setup('twin-ends');
  let count = compare(target, draft, palette).count;
  for (const [i, v] of [...repairs['twin-ends']].reverse()) {
    apply(draft, 'threading', i, v);
    const next = compare(target, draft, palette).count;
    assert.ok(count > next);
    count = next;
  }
  assert.equal(count, 0);
});

test('mask uses face orientation and actual visible dye, ignoring hidden yarn and duplicate colours', () => {
  const { target, draft } = setup('rogue-warp');
  const palette = ['#AB0011', '#ab0011', '#00ff00'];
  draft.warp[2] = 1;
  assert.equal(compare(target, draft, palette).count, 0);
  draft.warp[2] = 2;
  const { mask, count } = compare(target, draft, palette);
  assert.equal(count, 8);
  for (let i = 0; i < mask.length; i++) {
    const x = i % 16, y = Math.floor(i / 16);
    assert.equal(mask[i], x === 2 && target.tieup[target.treadling[y]][target.threading[x]]);
  }
  draft.warp[2] = target.warp[2];
  draft.threading[2] = (target.threading[2] + 2) % 4;
  assert.equal(compare(target, draft, Array(3).fill('#ab0011')).count, 16);
});

test('reset is deterministic and independent; invalid edits cannot extend or damage a draft', () => {
  for (const { id } of cases) {
    const a = setup(id), b = setup(id);
    assert.deepEqual(a, b);
    a.draft.tieup[0][0] = !a.draft.tieup[0][0];
    a.palette[0] = 'changed';
    assert.deepEqual(a.target, b.target);
    assert.deepEqual(setup(id), b);
  }
  const { draft } = setup('loose-cord');
  const original = JSON.stringify(draft);
  for (const args of [['warp', 0, 3], ['weft', -1, 0], ['treadling', 16, 0],
    ['threading', 0, 4], ['tieup', 4, 0], ['tieup', 0.5, 0], ['prop', 0, 0]]) {
    assert.throws(() => apply(draft, ...args));
  }
  assert.equal(JSON.stringify(draft), original);
  assert.throws(() => setup('unknown'));
});
