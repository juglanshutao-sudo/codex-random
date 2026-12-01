const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

function loadModel() {
  const file = path.join(__dirname, '../src/model.js');
  assert.ok(fs.existsSync(file), 'The weighing workshop needs its deduction model');
  return vm.runInNewContext(fs.readFileSync(file, 'utf8') + '\n;OddModel');
}

function pans(left, right) {
  return Array.from({ length: 12 }, (_, i) => {
    if (left.includes(i + 1)) return -1;
    if (right.includes(i + 1)) return 1;
    return 0;
  });
}

const rows = [
  pans([1, 2, 3, 4], [5, 6, 7, 8]),
  pans([1, 2, 5, 6], [4, 10, 11, 12]),
  pans([3, 5, 7, 10], [2, 6, 9, 12])
];

test('only nonempty equal-count pans with exactly twelve integer slots are legal', () => {
  const model = loadModel();
  for (let count = 1; count <= 6; count++) {
    const layout = Array(12).fill(0);
    layout.fill(-1, 0, count);
    layout.fill(1, count, 2 * count);
    assert.equal(model.validate(layout), '');
  }
  for (const invalid of [
    null, 'not an array', [], Array(12), Array(12).fill(0), pans([3], []),
    pans([1], [6]).slice(1), [...pans([1], [6]), 0], pans([1, 2], [3]),
    ...[2, '1', null, false, 0.3, NaN].map(value => [value, ...pans([1], [2]).slice(1)])
  ]) {
    assert.match(model.validate(invalid), /[\u3400-\u9fff]/);
  }
});

test('starts with each of the twelve dies occurring once as heavy and once as light', () => {
  const model = loadModel();
  const whole = model.hypotheses();
  assert.equal(whole.length, 24);
  for (let seal = 1; seal <= 12; seal++) {
    for (const sign of [-1, 1]) {
      assert.equal(whole.filter(h => h.seal === seal && h.sign === sign).length, 1);
    }
  }
  assert.deepEqual(model.remaining([]), whole);
});

test('a light die tilts toward the opposite pan and a shelved die always yields level', () => {
  const model = loadModel();
  const layout = pans([1, 3], [4, 6]);
  for (const [seal, heavyResult, lightResult] of [[3, -1, 1], [6, 1, -1], [8, 0, 0]]) {
    assert.equal(model.outcome(layout, { seal, sign: 1 }), heavyResult);
    assert.equal(model.outcome(layout, { seal, sign: -1 }), lightResult);
  }
});

test('arbitrary weighings filter the observed signed hypotheses cumulatively', () => {
  const model = loadModel();
  const history = [{ layout: pans([2, 7], [1, 5]), outcome: -1 }];
  const pairs = () => Array.from(model.remaining(history), h => [h.seal, h.sign]).sort((a, b) => a[0] - b[0]);
  assert.deepEqual(pairs(), [[1, -1], [2, 1], [5, -1], [7, 1]]);
  history.push({ layout: pans([2], [1]), outcome: 0 });
  assert.deepEqual(pairs(), [[5, -1], [7, 1]]);
  history.push({ layout: pans([3], [5]), outcome: -1 });
  assert.deepEqual(pairs(), [[5, -1]]);
});

test('the three legal layouts have 24 unique nonzero signed observation strings', () => {
  const model = loadModel();
  const signatures = new Set();
  for (const row of rows) assert.equal(model.validate(row), '');
  for (const hypothesis of model.hypotheses()) {
    const observations = rows.map(row => model.outcome(row, hypothesis));
    assert.ok(observations.some(value => value !== 0));
    signatures.add(observations.join(','));
  }
  assert.equal(signatures.size, 24);
});

test('recommendation uses minimax, then expected eliminations, then visible tilt', () => {
  const model = loadModel();
  // Compare complete outcome buckets for independently chosen one-die pan layouts.
  // Worst sizes: 8, 8, 7 for a tie between 01 and 02.
  // Squared bucket sizes: 144, 136, 136 for a tie between 10 and 12.
  // From 02-left / 09-right tilting left, R3 splits the two cases into opposite tilts.
  for (const [history, best] of [
    [[], 0],
    [[{ layout: pans([1], [2]), outcome: 0 }], 2],
    [[{ layout: pans([10], [12]), outcome: 0 }], 1],
    [[{ layout: pans([2], [9]), outcome: -1 }], 2]
  ]) {
    assert.deepEqual(Array.from(model.recommend(history)), rows[best]);
  }
});

test('pan-reversed previous trials are treated as the same measurement', () => {
  const model = loadModel();
  const reversed = row => row.map(side => side === 0 ? 0 : -side);
  const history = rows.slice(0, 2).map(row => ({ layout: reversed(row), outcome: 0 }));
  assert.deepEqual(Array.from(model.recommend(history)), rows[2]);
  history.push({ layout: rows[2], outcome: 1 });
  assert.equal(model.recommend(history), null);
});

test('following recommendations isolates each of the 24 possible truths in three turns', () => {
  const model = loadModel();
  for (let seal = 1; seal <= 12; seal++) {
    for (const sign of [-1, 1]) {
      const history = [];
      while (history.length < 3 && model.remaining(history).length > 1) {
        const layout = model.recommend(history);
        assert.equal(model.validate(layout), '');
        const position = layout[seal - 1];
        const observed = position === 0 ? 0 : sign * position;
        history.push({ layout, outcome: observed });
      }
      const survivors = model.remaining(history);
      assert.equal(survivors.length, 1);
      assert.deepEqual([survivors[0].seal, survivors[0].sign], [seal, sign]);
    }
  }
});

test('callers can edit suggested layouts and hypothesis lists without altering another case', () => {
  const model = loadModel();
  const first = model.recommend([]);
  first.fill(0);
  assert.deepEqual(Array.from(model.recommend([])), rows[0]);
  const candidates = model.hypotheses();
  candidates[0].seal = 99;
  assert.ok(model.hypotheses().every(h => h.seal <= 12));
  const history = [{ layout: pans([1], [2]), outcome: -1 }];
  const snapshot = JSON.stringify(history);
  model.remaining(history);
  model.recommend(history);
  assert.equal(JSON.stringify(history), snapshot);
});
