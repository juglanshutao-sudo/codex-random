'use strict';

const assert = require('node:assert/strict');
const { performance } = require('node:perf_hooks');
const SIZE = 144;

// Synthetic portrait with a tilted hairline, eyes, nose, mouth, neck and shoulders.
function targetPortrait() {
  const pixels = new Uint8Array(SIZE * SIZE);
  for (let y = 0; y < SIZE; y++) {
    for (let x = 0; x < SIZE; x++) {
      const u = (x + 0.5) / SIZE;
      const v = (y + 0.5) / SIZE;
      const ellipse = (cx, cy, rx, ry) => ((u - cx) / rx) ** 2 + ((v - cy) / ry) ** 2 < 1;
      let light = 246;
      if (ellipse(.50, .96, .37, .24)) light = 78;
      if (ellipse(.50, .68, .085, .13)) light = 151;
      if (ellipse(.48, .42, .215, .29)) light = 45;
      if (ellipse(.51, .44, .17, .245) && v > .26 + .09 * Math.cos(u * 10)) {
        light = 118 + 78 * (1 - Math.min(1, Math.abs(u - .55) / .18));
        if (ellipse(.445, .422, .04, .013) || ellipse(.56, .422, .04, .013)) light = 43;
        if (ellipse(.5, .49, .013, .045)) light = 111;
        if (ellipse(.505, .557, .05, .012)) light = 74;
      }
      pixels[y * SIZE + x] = light;
    }
  }
  return pixels;
}

// Independently estimate the visible light of the path by sampling uniform arc
// length, distributing absorption bilinearly, and compositing strokes on white.
function evaluate(target, path, pins, width, opacity) {
  const rendered = new Float32Array(SIZE * SIZE).fill(255);
  const absorb = new Float32Array(rendered.length);
  const touched = [];
  for (let i = 1; i < path.length; i++) {
    const a = pins[path[i - 1]];
    const b = pins[path[i]];
    const dx = SIZE * (b.x - a.x);
    const dy = SIZE * (b.y - a.y);
    const length = Math.hypot(dx, dy);
    const samples = Math.ceil(length * 3);
    const dose = length * width * SIZE * opacity / samples;
    for (let t = 0; t < samples; t++) {
      const f = (t + .5) / samples;
      const x = a.x * SIZE - .5 + f * dx;
      const y = a.y * SIZE - .5 + f * dy;
      const left = Math.floor(x);
      const top = Math.floor(y);
      for (let j = 0; j < 2; j++) {
        for (let k = 0; k < 2; k++) {
          const w = (1 - Math.abs(x - left - k)) * (1 - Math.abs(y - top - j));
          if (w <= 0) continue;
          const offset = (top + j) * SIZE + left + k;
          if (absorb[offset] === 0) touched.push(offset);
          absorb[offset] += dose * w;
        }
      }
    }
    for (const p of touched) {
      rendered[p] *= 1 - absorb[p];
      absorb[p] = 0;
    }
    touched.length = 0;
  }
  let baseline = 0;
  let fitted = 0;
  for (let y = 0; y < SIZE; y++) {
    for (let x = 0; x < SIZE; x++) {
      if (Math.hypot((x + .5) / SIZE - .5, (y + .5) / SIZE - .5) > .49) continue;
      const p = y * SIZE + x;
      baseline += (255 - target[p]) ** 2;
      fitted += (rendered[p] - target[p]) ** 2;
    }
  }
  return { baselineSSE: Math.round(baseline), pathSSE: Math.round(fitted), reduction: 1 - fitted / baseline };
}

function checkPath(path, count, budget) {
  assert.equal(path[0], 0);
  assert.ok(path.length <= budget + 1);
  const used = new Set();
  for (let i = 1; i < path.length; i++) {
    assert.ok(Number.isInteger(path[i]) && path[i] >= 0 && path[i] < count);
    const delta = Math.abs(path[i] - path[i - 1]);
    assert.ok(Math.min(delta, count - delta) > 1);
    assert.notEqual(path[i], path[i - 2]);
    const edge = Math.min(path[i - 1], path[i]) * count + Math.max(path[i - 1], path[i]);
    assert.ok(!used.has(edge), 'the same pin pair must not be wound twice');
    used.add(edge);
  }
}

function benchmark(solver) {
  const target = targetPortrait();
  const start = performance.now();
  const first = solver.solve(target, 144, 1400);
  const elapsedMs = performance.now() - start;
  const second = solver.solve(target, 144, 1400);
  assert.deepEqual(first.path, second.path);
  checkPath(first.path, 144, 1400);
  const errors = evaluate(target, first.path, solver.pins(144), solver.LINE_WIDTH, solver.LINE_OPACITY);
  console.log(JSON.stringify({ raster: SIZE, pins: 144, steps: first.path.length - 1, elapsedMs: Math.round(elapsedMs), ...errors, deterministic: true, validPath: true }));
  assert.ok(errors.reduction >= .25);
  assert.ok(elapsedMs < 2000);
}

module.exports = { targetPortrait, evaluate, checkPath, benchmark };

if (require.main === module) benchmark(require('../src/solver.js'));
