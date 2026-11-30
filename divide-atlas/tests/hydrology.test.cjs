'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const modulePath = path.join(__dirname, '../src/hydrology.js');

test('a one-row ridge partitions a known slope into two catchments', () => {
  const Hydro = require(modulePath);
  const result = Hydro.solve(6, 1, [0, 1, 3, 4, 2, 0], [0, 5]);
  assert.deepEqual(result.next, Int32Array.of(-1, 0, 1, 4, 5, -1));
  assert.deepEqual(result.basin, Uint8Array.of(0, 0, 0, 1, 1, 1));
  assert.deepEqual(result.accumulation, Uint32Array.of(3, 2, 1, 1, 2, 3));
  assert.deepEqual(result.totals, [3, 3]);
  assert.deepEqual(Hydro.trace(result.next, 2), [2, 1, 0]);
  assert.deepEqual(Hydro.trace(result.next, 5), [5]);
});

test('D8 compares slopes over the longer diagonal distance', () => {
  const Hydro = require(modulePath);
  // At the center, the eastern drop of 8 beats the diagonal drop of 10.
  const heights = [0, 15, 15, 15, 10, 2, 15, 15, 15];
  assert.equal(Hydro.solve(3, 3, heights, [0, 5]).next[4], 5);
  heights[5] = 4;
  assert.equal(Hydro.solve(3, 3, heights, [0, 5]).next[4], 0);
});

test('closed map edges and an enclosed depression drain across their lowest spill', () => {
  const Hydro = require(modulePath);
  const heights = Float32Array.of(
    0, 7, 7, 7, 0,
    7, 4, 7, 6, 7,
    7, 1, 1, 1, 7,
    7, 7, 1, 7, 7,
  );
  const result = Hydro.solve(5, 4, heights, [0, 4]);
  assert.deepEqual(result.filled, Float64Array.of(
    0, 7, 7, 7, 0,
    7, 4, 7, 6, 7,
    7, 4, 4, 4, 7,
    7, 7, 4, 7, 7,
  ));
  for (const cell of [11, 12, 13, 17]) {
    const route = Hydro.trace(result.next, cell);
    assert.equal(route.at(-1), 0);
    assert.ok(route.includes(6));
    assert.equal(heights[cell], 1, 'source terrain was mutated');
  }
});

test('level terrain drains reproducibly without cycles and conserves every cell', () => {
  const Hydro = require(modulePath);
  const w = 9;
  const h = 4;
  const heights = new Float64Array(w * h).fill(-2);
  const outlets = [7, 19];
  const result = Hydro.solve(w, h, heights, outlets);
  assert.deepEqual(result, Hydro.solve(w, h, heights, outlets));

  const independentlyCounted = new Uint32Array(w * h);
  for (let start = 0; start < w * h; start++) {
    let cell = start;
    const seen = new Set();
    while (cell !== -1) {
      assert.ok(!seen.has(cell), 'route contains a cycle');
      seen.add(cell);
      independentlyCounted[cell]++;
      const receiver = result.next[cell];
      if (receiver === -1) {
        assert.equal(cell, outlets[result.basin[start]]);
      } else {
        assert.ok(receiver >= 0 && receiver < w * h);
        assert.ok(Math.abs(cell % w - receiver % w) <= 1);
        assert.ok(Math.abs(Math.floor(cell / w) - Math.floor(receiver / w)) <= 1);
      }
      cell = receiver;
    }
  }
  assert.deepEqual(result.accumulation, independentlyCounted);
  assert.deepEqual(result.totals, outlets.map(i => independentlyCounted[i]));
  assert.equal(result.totals[0] + result.totals[1], w * h);
});

test('a classic browser script exposes the same API as the Node module', () => {
  const context = vm.createContext({});
  vm.runInContext(fs.readFileSync(modulePath, 'utf8'), context);
  const result = context.Hydro.solve(1, 3, [0, 2, 1], [0, 2]);
  assert.deepEqual(Array.from(result.totals), [2, 1]);
  assert.deepEqual(Array.from(context.Hydro.trace(result.next, 1)), [1, 0]);
});

test('invalid elevations, endpoints, and dimensions are rejected', () => {
  const Hydro = require(modulePath);
  for (const args of [
    [2, 1, [0, NaN], [0, 1]],
    [2, 1, [0, 1], [0, 0]],
    [2, 1, [0, 1], [0, 2]],
    [2, 1, [0], [0, 1]],
    [2.5, 1, [0, 1], [0, 1]],
  ]) {
    assert.throws(() => Hydro.solve(...args), RangeError);
  }
});
