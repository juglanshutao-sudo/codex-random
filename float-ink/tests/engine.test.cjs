const { test } = require('node:test');
const assert = require('node:assert/strict');
const engine = require('../src/engine.js');
const width = 150;
const height = 100;
const index = (x, y) => y * width + x;
const point = pixel => (pixel + 0.5) / width;
const source = Uint32Array.from({ length: width * height }, (_, i) => i + 1);
const drop = { type: 'drop', x: point(50), y: point(50), r: 12 / width, color: '#d78a27' };
const stroke = { type: 'stylus', x: point(30), y: point(50), dx: 55 / width, dy: 0, r: 9 / width };

test('a drop conserves annular area and fills its new disk with opaque RGBA ink', () => {
  const dst = engine.apply(source, width, height, drop);
  const bytes = new Uint8Array(dst.buffer, dst.byteOffset + index(50, 50) * 4, 4);
  assert.deepEqual(Array.from(bytes), [215, 138, 39, 255]);
  // A radius-12 drop expands an old radius of 16 to 20 (12–16–20 triangle).
  for (const [dx, dy] of [[1, 0], [0, -1], [-1, 0], [0, 1]]) {
    assert.equal(dst[index(50 + 20 * dx, 50 + 20 * dy)], source[index(50 + 16 * dx, 50 + 16 * dy)]);
    assert.equal(dst[index(50 + 10 * dx, 50 + 10 * dy)], dst[index(50, 50)]);
  }
  assert.equal(source[index(50, 50)], index(50, 50) + 1);
});

test('stylus stretches a local band in drag direction and follows stroke length', () => {
  const dst = engine.apply(source, width, height, stroke);
  const short = engine.apply(source, width, height, { ...stroke, dx: stroke.dx / 2 });
  const behind = index(12, 50);
  const beyond = index(110, 50);
  const along = index(75, 50);
  assert.ok(source[along] - dst[along] > 16, 'pigment near the tip travels down the stroke');
  assert.equal(short[along], source[along], 'a shorter stroke ends before this point');
  assert.equal(dst[behind], source[behind]);
  assert.equal(dst[beyond], source[beyond]);
  assert.equal(dst[index(65, 61)], source[index(65, 61)]);
  assert.ok(source[index(65, 50)] - dst[index(65, 50)] > source[index(65, 57)] - dst[index(65, 57)]);
  for (let x = 1; x < width; x++) {
    assert.ok(dst[index(x, 50)] >= dst[index(x - 1, 50)], 'the centerline never folds over itself');
  }
});

test('a comb pulls seven local bands with gaps between neighboring tines', () => {
  const dst = engine.apply(source, width, height, { ...stroke, type: 'comb', r: 10 / width });
  for (const y of [20, 30, 40, 50, 60, 70, 80]) {
    const i = index(65, y);
    assert.ok(source[i] - dst[i] > 12, `tine at row ${y}`);
  }
  for (const y of [10, 25, 35, 45, 55, 65, 75, 90]) {
    assert.equal(dst[index(65, y)], source[index(65, y)]);
  }
});

test('border strokes stay in bounds, replay deterministically and support overlapping destination buffers', () => {
  const ops = [
    { ...stroke, x: 0, y: 0, dx: 0.8, dy: 0.55 },
    { ...stroke, type: 'comb', x: 1, y: 2 / 3, dx: -0.85, dy: -0.58 },
    { ...drop, x: 0, y: 2 / 3 },
  ];
  const replay = () => ops.reduce((field, op) => engine.apply(field, width, height, op), source);
  const field = replay();
  assert.deepEqual(replay(), field);
  const colors = new Set(source);
  colors.add(engine.packColor(drop.color));
  assert.ok(field.every(word => colors.has(word)), 'no empty or undefined samples');
  const backing = new Uint32Array(source.length + 1);
  backing.set(source);
  const original = backing.subarray(0, source.length);
  const destination = backing.subarray(1);
  assert.equal(engine.apply(original, width, height, ops[0], destination), destination);
  assert.deepEqual(destination, engine.apply(source, width, height, ops[0]));
});

test('zero-length and zero-radius gestures preserve complete destination fields', () => {
  for (const op of [{ ...stroke, dx: 0, dy: 0 }, { ...drop, r: 0 }, { ...stroke, r: 0 }]) {
    const dst = new Uint32Array(source.length);
    engine.apply(source, width, height, op, dst);
    assert.deepEqual(dst, source);
  }
});

test('normalized operation geometry scales to a higher-resolution tray', () => {
  const large = engine.apply(new Uint32Array(300 * 200), 300, 200,
    { ...drop, x: 0.5, y: 1 / 3, r: 0.1 });
  const small = engine.apply(new Uint32Array(150 * 100), 150, 100,
    { ...drop, x: 0.5, y: 1 / 3, r: 0.1 });
  const inkCount = field => field.reduce((count, sample) => count + (sample !== 0), 0);
  assert.ok(Math.abs(inkCount(large) / 4 - inkCount(small)) < 12);
});
