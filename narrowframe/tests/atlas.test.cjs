const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const Atlas = require('../src/atlas.js');
const Seam = require('../src/seam.js');

const w = 11;
const h = 7;
const pixels = Uint8ClampedArray.from({ length: w * h * 4 }, (_, i) =>
  (i * i * 31 + i * 7 + Math.floor(i / (4 * w)) * 57) % 256
);
const mask = Uint8Array.from({ length: w * h }, (_, i) =>
  Math.abs((i % w) - 4 - Math.floor(i / w) / 3) < 2 ? 255 : 0
);

test('source rows contain exactly one occurrence of each removed rank', () => {
  const maxCuts = 6;
  const steps = [];
  const ranks = Atlas.build(pixels, w, h, mask, maxCuts, (done, total) => steps.push([done, total]));
  assert.ok(ranks instanceof Uint16Array);
  assert.equal(ranks.length, w * h);
  for (let y = 0; y < h; y++) {
    const row = ranks.slice(y * w, (y + 1) * w).sort();
    assert.deepEqual([...row], [0, 0, 0, 0, 0, 1, 2, 3, 4, 5, 6]);
  }
  assert.deepEqual(steps, [1, 2, 3, 4, 5, 6].map(i => [i, maxCuts]));
});

test('every cached width and source-space path agree with repeated direct removal', () => {
  const originalPixels = pixels.slice();
  const originalMask = mask.slice();
  for (const protection of [null, mask]) {
    const ranks = Atlas.build(pixels, w, h, protection, w - 1);
    const origins = Array.from({ length: h }, () => Array.from({ length: w }, (_, x) => x));
    let current = { pixels, mask: protection };
    let hasSourceJump = false;
    assert.deepEqual(Atlas.render(pixels, w, h, ranks, 0), pixels);
    for (let cut = 1; cut < w; cut++) {
      const width = w - cut + 1;
      const seam = Seam.findSeam(Seam.energy(current.pixels, width, h), width, h, current.mask);
      const expectedPath = origins.map((row, y) => row.splice(seam[y], 1)[0]);
      const cachedPath = Atlas.path(ranks, w, h, cut);
      assert.deepEqual(cachedPath, Int32Array.from(expectedPath));
      hasSourceJump ||= expectedPath.some((x, y) => y > 0 && Math.abs(x - expectedPath[y - 1]) > 1);
      current = Seam.removeSeam(current.pixels, current.mask, width, h, seam);
      assert.deepEqual(Atlas.render(pixels, w, h, ranks, cut), current.pixels);
    }
    assert.ok(hasSourceJump, 'fixture should exercise later paths crossing a removed column');
  }
  assert.deepEqual(pixels, originalPixels);
  assert.deepEqual(mask, originalMask);
});

test('empty cut range, minimum image width, and unavailable ranks', () => {
  const column = pixels.slice(0, h * 4);
  const ranks = Atlas.build(column, 1, h, null, 0);
  assert.deepEqual(ranks, new Uint16Array(h));
  assert.deepEqual(Atlas.render(column, 1, h, ranks, 0), column);
  assert.throws(() => Atlas.path(ranks, 1, h, 0), RangeError);
  assert.throws(() => Atlas.build(column, 1, h, null, 1), RangeError);
  assert.throws(() => Atlas.build(pixels, w, h, new Uint8Array(1), 0), RangeError);
  assert.throws(() => Atlas.build(pixels, w, h / 2, null, 0), RangeError);
  assert.throws(() => Atlas.build(pixels, w, h, null, 0.5), RangeError);
  const partial = Atlas.build(pixels, w, h, null, 1);
  assert.throws(() => Atlas.render(pixels, w, h, partial, 2), RangeError);
  assert.throws(() => Atlas.path(partial, w, h, 2), RangeError);
});

test('classic worker posts progress, transfers its result, and reports invalid input', () => {
  const messages = [];
  const context = vm.createContext({ postMessage: (data, transfer) => messages.push({ data, transfer }) });
  vm.runInContext('self = globalThis', context);
  const bundle = ['seam.js', 'atlas.js', 'worker.js'].map(name =>
    fs.readFileSync(path.join(__dirname, '../src', name), 'utf8')
  ).join('\n');
  vm.runInContext(bundle, context);
  context.onmessage({ data: { pixels, w, h, mask, maxCuts: 3 } });
  const { data, transfer } = messages.pop();
  assert.deepEqual([...data.ranks], [...Atlas.build(pixels, w, h, mask, 3)]);
  assert.equal(transfer.length, 1);
  assert.equal(transfer[0], data.ranks.buffer);
  assert.ok(messages.length >= 1);
  assert.equal(messages.at(-1).data.progress, 3);
  assert.ok(messages.every(({ data }) => data.progress > 0 && data.total === 3));
  context.onmessage({ data: { pixels, w, h, mask, maxCuts: w } });
  assert.equal(typeof messages.at(-1).data.error, 'string');
});
