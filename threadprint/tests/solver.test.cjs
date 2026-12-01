'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const {solve, pinPoint, chordLength, INK} = require('../src/solver.js');

test('ring starts at twelve and increases clockwise; chord units are diameters', () => {
  assert.deepEqual(pinPoint(0, 96), {x: 0.5, y: 0});
  for (const [a, b, expected] of [[0, 48, 1], [5, 21, 0.5], [12, 12, 0]]) {
    const p = pinPoint(a, 96), q = pinPoint(b, 96);
    assert(Math.abs(chordLength(a, b, 96) - expected) < 1e-12);
    assert(Math.abs(Math.hypot(p.x-q.x, p.y-q.y) - expected) < 1e-12);
  }
});

test('blank board and out-of-ring marks do not fabricate windings', () => {
  const gray = new Uint8Array(32 ** 2).fill(255);
  gray[0] = 0;
  const result = solve(gray, {size: 32, pins: 96, limit: 2400});
  assert.equal(result.reason, 'blank');
  assert.deepEqual(result.path, [0]);
  assert.equal(result.reduction, 0);
  assert.equal(result.diameterLengths, 0);
});

test('longer budgets reproduce shorter prefixes, legal jumps and length sums', () => {
  const size = 64;
  const gray = Uint8Array.from({length: size ** 2}, (_, i) => (i % size) * 2);
  for (const pins of [96, 144, 192]) {
    const short = solve(gray, {size, pins, limit: 20});
    const long = solve(gray, {size, pins, limit: 80});
    assert.equal(short.reason, 'limit');
    assert.equal(long.reason, 'limit');
    assert.deepEqual(short.path, long.path.slice(0, 21));
    assert(long.reduction > short.reduction && long.reduction <= 1);
    let length = 0;
    for (let i = 1; i < long.path.length; i++) {
      const a = long.path[i-1], b = long.path[i];
      assert(b >= 0 && b < pins && Number.isInteger(b));
      const gap = Math.abs(a-b);
      assert(Math.min(gap, pins-gap) >= Math.ceil(pins/20));
      assert.notEqual(b, long.path[i-2]);
      length += chordLength(a, b, pins);
    }
    assert(Math.abs(length - long.diameterLengths) < 1e-12);
  }
});

test('reported signed SSE improvement agrees with an independent optical replay', () => {
  const size = 48, pins = 48;
  const gray = Uint8Array.from({length: size ** 2}, (_, i) => {
    return Math.floor(50 + 140 * ((i % size) / size));
  });
  const light = new Float64Array(size ** 2).fill(255);
  const result = solve(gray, {size, pins, limit: 120});
  for (let step = 1; step < result.path.length; step++) {
    const a = pinPoint(result.path[step-1], pins);
    const b = pinPoint(result.path[step], pins);
    const major = Math.abs(a.x-b.x) >= Math.abs(a.y-b.y) ? 'x' : 'y';
    const minor = major === 'x' ? 'y' : 'x';
    const start = a[major] < b[major] ? a : b;
    const finish = start === a ? b : a;
    const slope = (finish[minor]-start[minor]) / (finish[major]-start[major]);
    for (let m=Math.ceil(start[major]*(size-1)); m<=finish[major]*(size-1); m++) {
      const v = start[minor]*(size-1) + slope*(m-start[major]*(size-1));
      for (const n of [Math.floor(v), Math.floor(v)+1]) {
        if (n < 0 || n >= size) continue;
        const index = major === 'x' ? n*size+m : m*size+n;
        light[index] *= 1-INK*Math.hypot(1,slope)*(1-Math.abs(n-v));
      }
    }
  }
  let initial = 0, finished = 0;
  for (let i=0; i<light.length; i++) {
    const x = i%size/(size-1)-0.5, y = Math.floor(i/size)/(size-1)-0.5;
    if (x*x + y*y <= 0.25) {
      initial += (255-gray[i])**2;
      finished += (light[i]-gray[i])**2;
    }
  }
  assert(Math.abs(result.reduction - (1 - finished/initial)) < 1e-6);
});

test('rejects malformed sizes, pixels and winding budgets', () => {
  const gray = new Uint8Array(32 ** 2);
  assert.throws(() => solve(gray, {size: 64}), RangeError);
  assert.throws(() => solve(gray, {size: 32, pins: 1}), RangeError);
  assert.throws(() => solve(gray, {size: 32, limit: 2401}), RangeError);
  const invalid = Float32Array.from(gray);
  invalid[31] = NaN;
  assert.throws(() => solve(invalid, {size: 32}), RangeError);
});
