const assert = require('node:assert/strict');
const { performance } = require('node:perf_hooks');
const { transmission, color } = require('../optics.js');

const stacks = Array.from({length: 300}, (_, i) =>
  Array.from({length: 3}, (_, j) => ({
    axis: (i * 11 + j * 23) % 180,
    opd: 200 + i * 5 + j * 75
  }))
);
function frame(angle) {
  return stacks.map(layers => color(layers, angle));
}
for (let i = 0; i < 4; i++) frame(i * 13);
const start = performance.now();
const colors = frame(90);
const elapsed = performance.now() - start;
const empty = transmission([], 90, 550);
const diagonal = transmission([], 45, 550);
const halfWave = transmission([{axis: 45, opd: 275}], 90, 550);
const distinctColors = new Set(colors.map(rgb => rgb.join(','))).size;
console.log(JSON.stringify({
  empty, diagonal, halfWave, distinctColors, stacks: stacks.length, layersPerStack: 3,
  milliseconds: Number(elapsed.toFixed(3)), budgetMilliseconds: 50
}, null, 2));
assert.ok(Math.abs(empty) < 1e-10 && Math.abs(diagonal - 0.5) < 1e-10 && Math.abs(halfWave - 1) < 1e-10);
assert.ok(distinctColors > 100);
assert.ok(elapsed < 50);
