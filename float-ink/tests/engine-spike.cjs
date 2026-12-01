// Run with node tests/engine-spike.cjs before committing to raster inverse mapping.
const assert = require('node:assert/strict');
const { performance } = require('node:perf_hooks');

const width = 600;
const height = 400;
const cx = 299.5;
const cy = 199.5;
const radius = 36;
const radius2 = radius * radius;
const ringRadius = 72;
const ground = 0xff404040;
const ring = 0xffeab491;
const ink = 0xffa44f85;
const source = new Uint32Array(width * height);
const result = new Uint32Array(source.length);
for (let y = 0; y < height; y++) {
  for (let x = 0; x < width; x++) {
    const d = Math.hypot(x - cx, y - cy);
    source[y * width + x] = Math.abs(d - ringRadius) <= 1.5 ? ring : ground;
  }
}

let minSample = Infinity;
let maxSample = -Infinity;
let maxError = 0;
const start = performance.now();
for (let y = 0; y < height; y++) {
  for (let x = 0; x < width; x++) {
    const dx = x - cx;
    const dy = y - cy;
    const d2 = dx * dx + dy * dy;
    const i = y * width + x;
    if (d2 <= radius2) {
      result[i] = ink;
      continue;
    }
    const shrink = Math.sqrt(1 - radius2 / d2);
    const sx = cx + dx * shrink;
    const sy = cy + dy * shrink;
    const ix = Math.round(sx);
    const iy = Math.round(sy);
    assert.ok(ix >= 0 && ix < width && iy >= 0 && iy < height);
    const index = iy * width + ix;
    minSample = Math.min(minSample, index);
    maxSample = Math.max(maxSample, index);
    result[i] = source[index];

    // Re-expand the actual source vector and compare it to the destination.
    const vx = sx - cx;
    const vy = sy - cy;
    const grow = Math.sqrt(1 + radius2 / (vx * vx + vy * vy));
    maxError = Math.max(maxError, Math.abs(dx - vx * grow), Math.abs(dy - vy * grow));
  }
}
const milliseconds = performance.now() - start;
const expectedRingX = Math.round(cx + Math.hypot(ringRadius, radius));
assert.equal(result[Math.round(cy) * width + expectedRingX], ring);
assert.equal(result[Math.round(cy) * width + Math.round(cx + ringRadius)], ground);
assert.equal(result[Math.round(cy) * width + Math.round(cx)], ink);
assert.ok(result.every(pixel => pixel === ink || pixel === ring || pixel === ground));
assert.ok(maxError < 1e-9);
assert.ok(milliseconds < 100, `600 × 400 exceeded 100 ms: ${milliseconds}`);
console.log(`600 × 400: ${milliseconds.toFixed(1)} ms; complete coverage; sample indices ${minSample}–${maxSample}; round-trip error ${maxError.toExponential(2)} px; ring at x=${expectedRingX}.`);
