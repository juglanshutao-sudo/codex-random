'use strict';

const { test } = require('node:test');
const assert = require('node:assert/strict');
const { SIZE, LINE_WIDTH, LINE_OPACITY, pins, solve } = require('../src/solver.js');
const { checkPath, targetPortrait, evaluate } = require('./spike.cjs');

test('pin zero is at the top and numbering runs clockwise at all three ring sizes', () => {
  for (const count of [96, 144, 192]) {
    const ring = pins(count);
    assert.equal(ring.length, count);
    const cardinal = [[.5, .01], [.99, .5], [.5, .99], [.01, .5]];
    for (let i = 0; i < 4; i++) {
      const pin = ring[i * count / 4];
      assert.ok(Math.hypot(pin.x - cardinal[i][0], pin.y - cardinal[i][1]) < 1e-10);
    }
  }
});

test('a portrait path reproduces across runs, improves error, and can be replayed as a prefix', () => {
  const portrait = targetPortrait();
  const immutableSource = portrait.slice();
  const full = solve(portrait, 144, 1400).path;
  const short = solve(portrait, 144, 80).path;
  assert.deepEqual(short, full.slice(0, 81));
  assert.deepEqual(solve(portrait, 144, 1400).path, full);
  assert.deepEqual(portrait, immutableSource);
  checkPath(full, 144, 1400);
  const result = evaluate(portrait, full, pins(144), LINE_WIDTH, LINE_OPACITY);
  assert.ok(result.reduction >= .25, 'portrait must improve on a white board');
});

test('a blank board receives zero chords even with black corners outside the pin circle', () => {
  const gray = new Uint8ClampedArray(SIZE * SIZE).fill(255);
  assert.deepEqual(solve(gray, 96, 250).path, [0]);
  for (let y = 0; y < SIZE; y++) {
    for (let x = 0; x < SIZE; x++) {
      if (Math.hypot((x + .5) / SIZE - .5, (y + .5) / SIZE - .5) > .49) gray[y * SIZE + x] = 0;
    }
  }
  assert.deepEqual(solve(gray, 96, 250).path, [0]);
});

test('dark targets respect the budget and never backtrack or use neighboring pins', () => {
  const black = new Uint8Array(SIZE * SIZE);
  for (const count of [96, 144, 192]) {
    assert.deepEqual(solve(black, count, 0).path, [0]);
    const path = solve(black, count, 18).path;
    assert.equal(path.length, 19);
    checkPath(path, count, 18);
  }
  const longest = solve(black, 96, 1801).path;
  assert.equal(longest.length - 1, 1800);
  checkPath(longest, 96, 1800);
});

test('invalid raster lengths, ring sizes, and fractional budgets fail before solving', () => {
  const black = new Uint8Array(SIZE * SIZE);
  assert.throws(() => solve(black.subarray(1), 144, 10), RangeError);
  assert.throws(() => solve(black, 0, 10), RangeError);
  assert.throws(() => solve(black, 144, 1.5), RangeError);
});
