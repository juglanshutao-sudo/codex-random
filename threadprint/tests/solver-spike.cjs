'use strict';
const assert = require('node:assert/strict');
const {performance} = require('node:perf_hooks');
const {solve, pinPoint, INK} = require('../src/solver.js');
const size = 128, pins = 144, limit = 1400;
const gray = new Uint8Array(size * size);
for (let y = 0; y < size; y++) {
  for (let x = 0; x < size; x++) {
    const px = (x + 0.5) / size - 0.5;
    const py = (y + 0.5) / size - 0.5;
    const lobe = ((Math.abs(px) - 0.19) / 0.125) ** 2 + ((py + 0.04) / 0.24) ** 2;
    gray[y * size + x] = lobe <= 1 ? Math.round(35 + 75 * lobe) : 255;
  }
}
const start = performance.now();
const fit = solve(gray, {size, pins, limit});
const ms = performance.now() - start;
assert(fit.reduction > 0.15);
assert(ms < 2000, 'Exceeded the host-specific spike budget');
assert.deepEqual(fit, solve(gray, {size, pins, limit}));
assert.equal(fit.path[0], 0);
fit.path.slice(1).forEach((to, i) => {
  const gap = Math.abs(to - fit.path[i]);
  assert(Math.min(gap, pins - gap) >= Math.ceil(pins / 20));
  assert.notEqual(to, fit.path[i - 1]);
});
console.log(JSON.stringify({size, pins, limit, chords: fit.path.length-1, reason: fit.reason,
  ms: Math.round(ms), reduction: +fit.reduction.toFixed(4)}));

// Independent small raster replay: both lobe interiors should darken more
// than the pale center between them. Print a terminal proof of the shape.
const grid = 44;
const light = new Float64Array(grid * grid).fill(1);
for (let i = 1; i < fit.path.length; i++) {
  const a = pinPoint(fit.path[i - 1], pins), b = pinPoint(fit.path[i], pins);
  const dx = b.x-a.x, dy = b.y-a.y;
  const count = Math.ceil(Math.hypot(dx,dy)*grid*3);
  for (let k=0; k<count; k++) {
    const t = (k+0.5)/count;
    const x = Math.min(grid-1, Math.floor((a.x + dx*t)*grid));
    const y = Math.min(grid-1, Math.floor((a.y + dy*t)*grid));
    light[y*grid+x] *= 1 - INK * grid / size / 3;
  }
}
const read = (x,y) => light[y*grid+x];
function mean(x, y) {
  let sum = 0;
  for (let i = x-2; i <= x+2; i++)
    for (let j = y-2; j <= y+2; j++) sum += read(i, j);
  return sum / 25;
}
const contrasts = [14, 30].map(x => mean(22, 20) - mean(x, 20));
console.log('5×5 lobe contrast, relative to central gap:', contrasts.map(x => x.toFixed(3)));
assert(contrasts.every(x => x > 0.15));
const beforeDense = performance.now();
const dense = solve(new Uint8Array(size * size).fill(45), {size, pins, limit});
const denseMs = performance.now() - beforeDense;
assert.equal(dense.path.length - 1, limit);
assert(denseMs < 2000);
console.log('Dense target:', limit, 'chords in', Math.round(denseMs), 'ms');
const ramp = ' .:-=+*#%@';
for (let y=0;y<grid;y+=2) {
  console.log(Array.from({length:grid},(_,x)=>ramp[Math.min(9,Math.floor((1-read(x,y))*10))]).join(''));
}
