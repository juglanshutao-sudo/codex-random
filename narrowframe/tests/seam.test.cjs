const test = require('node:test');
const assert = require('node:assert/strict');
const { energy, findSeam, removeSeam } = require('../src/seam.js');

function makePixels(width, height, colorAt) {
  const pixels = new Uint8ClampedArray(4 * width * height);
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      pixels.set(colorAt(x, y), 4 * (y * width + x));
    }
  }
  return pixels;
}

test('uniform RGB gives zero energy, including at borders and across alpha changes', () => {
  for (const [w, h] of [[1, 1], [1, 5], [4, 1], [4, 5]]) {
    const pixels = makePixels(w, h, (x, y) => [90, 120, 150, (x * 90 + y * 65) % 256]);
    const result = energy(pixels, w, h);
    assert.ok(result instanceof Float32Array);
    assert.deepEqual(Array.from(result), Array(w * h).fill(0));
  }
});

test('a color step has energy only on its two adjacent columns or rows', () => {
  for (const channel of [0, 1, 2]) {
    for (const vertical of [true, false]) {
      const w = 6;
      const h = 5;
      const pixels = makePixels(w, h, (x, y) => {
        const color = [0, 0, 0, 255];
        color[channel] = (vertical ? x : y) < 2 ? 0 : 140;
        return color;
      });
      const result = energy(pixels, w, h);
      for (let y = 0; y < h; y++) {
        for (let x = 0; x < w; x++) {
          const axis = vertical ? x : y;
          const value = result[y * w + x];
          assert.ok(Number.isFinite(value));
          if (axis === 1 || axis === 2) assert.ok(value > 0);
          else assert.equal(value, 0);
        }
      }
    }
  }
});

test('edge gradients use the boundary pixel as the out-of-bounds neighbor', () => {
  for (const [w, h] of [[5, 1], [1, 5]]) {
    const pixels = makePixels(w, h, (x, y) => [10 * (x + y), 0, 0, 255]);
    const values = Array.from(energy(pixels, w, h));
    assert.ok(values.every(Number.isFinite));
    assert.ok(values[0] > 0 && values[0] < values[1]);
    assert.equal(values[0], values[4]);
    assert.equal(values[1], values[2]);
    assert.equal(values[2], values[3]);
  }
});

// Enumerate complete row choices, independently of how the engine finds a path.
function legalPaths(width, height) {
  let paths = [[]];
  for (let row = 0; row < height; row++) {
    paths = paths.flatMap(path =>
      Array.from({ length: width }, (_, x) => [...path, x])
    );
  }
  return paths.filter(path => path.every((x, y) => y === 0 || Math.abs(x - path[y - 1]) <= 1));
}

function assertOptimal(fields, w, h, paths, mask) {
  // For these tiny fields, this exceeds any possible unmasked path cost.
  const penalty = 1 + h * Math.max(...fields);
  const score = path => path.reduce((sum, x, y) => {
    const index = y * w + x;
    return sum + fields[index] + (mask && mask[index] ? penalty : 0);
  }, 0);
  const seam = findSeam(fields, w, h, mask);
  assert.ok(seam instanceof Int32Array);
  assert.equal(seam.length, h);
  for (let y = 0; y < h; y++) {
    assert.ok(seam[y] >= 0 && seam[y] < w, 'column must belong to this row');
    if (y > 0) assert.ok(Math.abs(seam[y] - seam[y - 1]) <= 1, 'disconnected seam');
  }
  assert.equal(score(seam), Math.min(...paths.map(score)), 'seam must have minimum total cost');
}

test('every 3×3 binary energy field yields a globally optimal connected seam', () => {
  const paths = legalPaths(3, 3);
  for (let bits = 0; bits < 512; bits++) {
    const field = Float32Array.from({ length: 9 }, (_, i) => (bits >> i) & 1);
    assertOptimal(field, 3, 3, paths);
  }
});

test('every 3×3 protection pattern yields the least protected, then lowest energy seam', () => {
  const paths = legalPaths(3, 3);
  const field = Float32Array.of(2, 0, 5, 0, 6, 1, 7, 3, 0);
  for (let bits = 0; bits < 512; bits++) {
    const mask = Uint8Array.from({ length: 9 }, (_, i) => (bits >> i) & 1);
    assertOptimal(field, 3, 3, paths, mask);
  }
});

test('fractional energy differences select the minimum seam on a rectangular image', () => {
  const field = Float32Array.of(
    0.75, 0.5, 0.25, 0.125,
    0.75, 0.5, 0.125, 0.25,
    0.75, 0.125, 0.25, 0.5
  );
  assertOptimal(field, 4, 3, legalPaths(4, 3));
});

test('a single row or column yields a valid minimum seam', () => {
  const field = Float32Array.of(4, 8, 0, 1);
  assert.deepEqual(Array.from(findSeam(field, 4, 1)), [2]);
  assert.deepEqual(Array.from(findSeam(field, 1, 4)), [0, 0, 0, 0]);
  assert.deepEqual(Array.from(findSeam(field, 4, 1, Uint8Array.of(0, 0, 255, 0))), [3]);
});

test('removing a seam preserves all four bytes and mask values of surviving pixels in order', () => {
  const w = 3;
  const h = 4;
  const color = id => [id, id + 50, 200 - id, id * 17];
  const pixels = makePixels(w, h, (x, y) => color(y * w + x));
  const mask = Uint8Array.of(9, 8, 7, 6, 5, 4, 3, 2, 1, 0, 128, 255);
  const seam = Int32Array.of(0, 1, 2, 1);
  const result = removeSeam(pixels, mask, w, h, seam);
  assert.deepEqual(Array.from(result.pixels), [1, 2, 3, 5, 6, 7, 9, 11].flatMap(color));
  assert.deepEqual(Array.from(result.mask), [8, 7, 6, 4, 3, 2, 0, 255]);
});

test('removing a seam from a two-column image keeps one complete column per row', () => {
  const pixels = Uint8ClampedArray.from({ length: 16 }, (_, index) => index);
  const result = removeSeam(pixels, null, 2, 2, Int32Array.of(1, 0));
  assert.deepEqual(Array.from(result.pixels), [0, 1, 2, 3, 12, 13, 14, 15]);
  assert.equal(result.mask, null);
});

test('invalid dimensions and incomplete buffers are rejected', () => {
  assert.throws(() => energy(new Uint8ClampedArray(0), 0, 2));
  assert.throws(() => energy(new Uint8ClampedArray(12), 1.5, 2));
  assert.throws(() => energy(new Uint8ClampedArray(15), 2, 2));
  assert.throws(() => findSeam(new Float32Array(0), 2, 0));
  assert.throws(() => findSeam(new Float32Array(3), 2, 2));
  assert.throws(() => findSeam(new Float32Array(4), 2, 2, new Uint8Array(3)));
});

test('removal rejects malformed paths and preserves a minimum width of one', () => {
  const pixels = new Uint8ClampedArray(3 * 2 * 4);
  for (const seam of [[0], [0, 3], [-1, 0], [0, 2]]) {
    assert.throws(() => removeSeam(pixels, null, 3, 2, Int32Array.from(seam)));
  }
  assert.throws(() => removeSeam(pixels, new Uint8Array(5), 3, 2, Int32Array.of(0, 1)));
  assert.throws(() => removeSeam(new Uint8ClampedArray(8), null, 1, 2, Int32Array.of(0, 0)));
});
