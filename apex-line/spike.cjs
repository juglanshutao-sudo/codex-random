// Numerical feasibility gate. Run with "node spike.cjs" on a local machine.
const assert = require('node:assert/strict');
const {performance} = require('node:perf_hooks');
const M = require('./model.js');
const baseline = M.solve(M.zero);
let offsets = M.zero.slice();
for (let i = 0; i < offsets.length; i++) {
  let best = M.solve(offsets).lap;
  for (const candidate of [-8, 8]) {
    const trial = offsets.slice();
    trial[i] = candidate;
    const lap = M.solve(trial).lap;
    if (lap < best) { best = lap; offsets = trial; }
  }
}
const edited = M.solve(offsets);
const started = performance.now();
for (let i = 0; i < 100; i++) {
  const input = offsets.slice();
  input[i % input.length] = (i % 17)-8;
  M.solve(input);
}
const averageMs = (performance.now()-started)/100;
const gain = baseline.lap-edited.lap;
const maxOffset = Math.max(...edited.points.map((p, i) => Math.hypot(p.x-M.center[i].x, p.y-M.center[i].y)));
assert.ok(Number.isFinite(edited.lap) && gain >= 0.2);
assert.deepEqual(edited.times, M.solve(offsets).times);
assert.ok(averageMs < 16);
assert.ok(maxOffset <= M.maxOffset + 1e-8);
console.log(JSON.stringify({samples:M.center.length, trackMeters:M.trackLength, baseline:baseline.lap, edited:edited.lap, gain, offsets, averageMs, maxOffset}, null, 2));
