const test = require('node:test');
const assert = require('node:assert/strict');
const engine = require('../src/allocation.js');
const unlimited = () => Array(10).fill(null);
const photo = (...samples) => Uint8Array.from(samples.flat());
const white = [242, 235, 213];
const flax = [217, 202, 157];
const chestnut = [81, 68, 61];

test('grid dimensions preserve the long edge and keep panoramas printable', () => {
  assert.deepEqual(engine.gridSize(800, 400, 48), {cols: 48, rows: 24});
  assert.deepEqual(engine.gridSize(400, 800, 36), {cols: 18, rows: 36});
  assert.deepEqual(engine.gridSize(10000, 1, 24), {cols: 24, rows: 1});
  assert.deepEqual(engine.gridSize(60, 60, 60), {cols: 60, rows: 60});
});

test('an unrestricted plan uses perceptually nearest tiles and counts every tile', () => {
  const result = engine.solve(photo(white, [0, 255, 0], [0, 0, 255], [255, 200, 0], chestnut), unlimited());
  assert.deepEqual(result.base, [0, 2, 5, 1, 8]);
  assert.deepEqual(result.cells, result.base);
  assert.deepEqual(result.used, [1, 1, 1, 0, 0, 1, 0, 0, 1, 0]);
  assert.equal(result.reassigned, 0);
  assert.equal(result.missing, 0);
});

test('a scarce tile goes to the cell that would suffer most from its substitute', () => {
  const caps = [1, null, 0, 0, 0, 0, 0, 0, 0, 0];
  const result = engine.solve(photo([235, 222, 190], white, flax), caps);
  assert.deepEqual(result.base, [0, 0, 1]);
  assert.deepEqual(result.cells, [1, 0, 1]);
  assert.deepEqual(result.used, [1, 2, 0, 0, 0, 0, 0, 0, 0, 0]);
  assert.equal(result.reassigned, 1);
  assert.equal(result.missing, 0);
});

test('shortages leave the least suitable cell empty and exclude it from substitutions', () => {
  const caps = [1, 1, 0, 0, 0, 0, 0, 0, 0, 0];
  const result = engine.solve(photo(chestnut, flax, white), caps);
  assert.deepEqual(result.cells, [-1, 1, 0]);
  assert.equal(result.reassigned, 0);
  assert.equal(result.missing, 1);
  const empty = engine.solve(photo(chestnut, flax), Array(10).fill(0));
  assert.deepEqual(empty.cells, [-1, -1]);
  assert.equal(empty.missing, 2);
  assert.deepEqual(empty.used, Array(10).fill(0));
});

function seededBytes(count) {
  let state = 56;
  return Uint8Array.from({length: count}, () => {
    state = (Math.imul(1664525, state) + 1013904223) >>> 0;
    return state >>> 24;
  });
}

test('60 by 60 plans use exactly the available stock and are reproducible', () => {
  const rgb = seededBytes(3 * 3600);
  const initialPhoto = rgb.slice();
  for (const caps of [
    Array(10).fill(360),
    [0, 100, 0, 100, 190, 90, 0, 20, 0, 500],
    [0, 5, 0, 10, 8, 0, 0, null, 5, 0],
  ]) {
    const result = engine.solve(rgb, Object.freeze(caps));
    const counts = Array(10).fill(0);
    let missing = 0;
    let reassigned = 0;
    assert.equal(result.cells.length, 3600);
    assert.equal(result.base.length, 3600);
    for (const [index, color] of result.cells.entries()) {
      assert.ok(Number.isInteger(color) && color >= -1 && color < 10);
      assert.ok(Number.isInteger(result.base[index]) && result.base[index] >= 0 && result.base[index] < 10);
      if (color === -1) missing++;
      else {
        counts[color]++;
        if (color !== result.base[index]) reassigned++;
      }
    }
    assert.deepEqual(result.used, counts);
    assert.ok(counts.every((used, color) => caps[color] === null || used <= caps[color]));
    const capacity = caps.reduce((sum, value) => sum + (value ?? 3600), 0);
    assert.equal(missing, Math.max(0, 3600 - capacity));
    assert.equal(result.missing, missing);
    assert.equal(result.reassigned, reassigned);
    assert.deepEqual(engine.solve(rgb, caps), result);
  }
  assert.deepEqual(rgb, initialPhoto);
});

// Squared distances from a separately calculated OKLab reference for these four
// samples, limited to porcelain, flax and chestnut. An empty cell has flat cost.
const samples = [white, flax, chestnut, [235, 222, 190]];
const distances = [
  [0, 0.010910572018, 0.294039211332],
  [0.010910572018, 0, 0.197998411461],
  [0.294039211332, 0.197998411461, 0],
  [0.001582572207, 0.004219738253, 0.255926748855],
];

function exhaustiveMinimum(indices, capacities, position = 0) {
  if (position === indices.length) return 0;
  let best = Infinity;
  for (let color = 0; color < capacities.length; color++) {
    if (capacities[color] === 0) continue;
    capacities[color]--;
    const cost = color === 3 ? 1 : distances[indices[position]][color];
    best = Math.min(best, cost + exhaustiveMinimum(indices, capacities, position + 1));
    capacities[color]++;
  }
  return best;
}

test('small mixed-stock plans match an exhaustive assignment including empty cells', () => {
  const draws = seededBytes(200);
  for (let offset = 0; offset < draws.length - 8; offset += 8) {
    const indices = Array.from(draws.slice(offset, offset + 5), n => n % samples.length);
    const stock = Array.from(draws.slice(offset + 5, offset + 8), n => n % 4);
    const capacities = [stock[0], stock[1], 0, 0, 0, 0, 0, 0, stock[2], 0];
    const result = engine.solve(photo(...indices.map(index => samples[index])), capacities);
    const score = result.cells.reduce((sum, color, index) =>
      sum + (color === -1 ? 1 : distances[indices[index]][color === 8 ? 2 : color]), 0);
    const gaps = Math.max(0, indices.length - stock.reduce((a, b) => a + b, 0));
    assert.ok(Math.abs(score - exhaustiveMinimum(indices, [...stock, gaps])) < 1e-8);
  }
});
