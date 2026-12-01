// Risk: a sketched lift can be geometrically impossible for a flat follower.
// Budget: two implementations. Start with a polygon clipped by half-planes.
// Pass: flat cam exact at sample angles; independently rotated profile matches
// follower height within 1e-8 mm; an isolated peak loses >1 mm; median <50 ms.
// Stop on the first passing attempt. If the second misses the budget, shrink
// to fixed verified cam choices and show each measured motion before designing UI.
const assert = require('node:assert/strict');
const { performance } = require('node:perf_hooks');
const { solve, actual, BASE } = require('../src/mechanism.js');

const profiles = [
  Array(8).fill(8), [2, 5, 11, 15, 13, 8, 3, 1],
  [0, 20, 0, 0, 0, 0, 0, 0], [20, 0, 20, 0, 20, 0, 20, 0]
];
const times = [];
let flatError = 0;
let rotationError = 0;
let peakLoss = 0;
for (let run = 0; run < 16; run++) {
  const profile = run % profiles.length;
  const start = performance.now();
  const cam = solve(profiles[profile]);
  times.push(performance.now() - start);
  if (profile === 2) peakLoss = cam.maxLoss;
  for (let angle = 0; angle < 360; angle++) {
    if (profile === 0) flatError = Math.max(flatError, Math.abs(actual(cam, angle) - 8));
    const phase = (angle + 0.37) * Math.PI / 180;
    const highest = Math.min(...cam.points.map(({ x, y }) => x * Math.sin(phase) + y * Math.cos(phase)));
    rotationError = Math.max(rotationError, Math.abs(-highest - BASE - actual(cam, angle + 0.37)));
  }
}
times.sort((a, b) => a - b);
const medianMs = (times[7] + times[8]) / 2;
console.log(JSON.stringify({ flatError, rotationError, peakLoss, medianMs, slowestMs: times.at(-1) }, null, 2));
assert.ok(flatError < 1e-8 && rotationError < 1e-8 && peakLoss > 1 && medianMs < 50);
