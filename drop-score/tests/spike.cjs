// Run with node tests/spike.cjs. The dense fixture spans the board and keeps
// the ball in motion or in contact for the full eight-second simulation budget.
const assert = require('node:assert/strict');
const { performance } = require('node:perf_hooks');
const { simulate, constants } = require('../src/physics.js');
const layouts = require('../src/layouts.js');

const original = layouts[0].score;
const rawTrack = simulate(original);
assert.deepEqual(rawTrack, simulate(original));
const tilted = {
  ...original,
  bars: original.bars.map((b, i) => i ? b : { ...b, angle: b.angle + 12 })
};
const editedTrack = simulate(tilted);
const order = track => track.hits.map(h => h.barId);
assert.ok(new Set(order(rawTrack)).size >= 4);
assert.notDeepEqual(order(rawTrack).slice(1), order(editedTrack).slice(1));
const { gravity } = constants;
const reference = { sourceX: 160, bars: [
  { id: 'ref', x: 345, y: 160, length: 340, angle: 0, pitch: 1 }
] };
const expectedHorizontal = Math.sqrt(2 * (160 - 17 - 32) / gravity);
const expectedEnd = Math.sqrt(2 * (468 - 32) / gravity);
const horizontalImpactError = Math.abs(simulate(reference).hits[0].t - expectedHorizontal);
const freeFallError = Math.abs(simulate({ sourceX: 100, bars: [] }).duration - expectedEnd);
assert.ok(horizontalImpactError < 0.025 && freeFallError < 0.025);

const dense = {
  sourceX: 80,
  bars: Array.from({ length: 12 }, (_, i) => ({
    id: 'dense-' + i, x: (i + 0.5) * (800 / 12), y: 260,
    length: 800 / 12, angle: 0, pitch: i % 8
  }))
};
assert.equal(simulate(dense).duration, constants.maxTime);
for (let i = 0; i < 15; i++) simulate(dense);
const measurements = [];
for (let i = 0; i < 100; i++) {
  const start = performance.now();
  simulate(dense);
  measurements.push(performance.now() - start);
}
measurements.sort((a, b) => a - b);
const rounded = n => Number(n.toFixed(3));
const report = {
  first: rawTrack.hits.map(h => ({ id: h.barId, t: rounded(h.t), x: rounded(h.x) })),
  tilted: order(editedTrack),
  errorSeconds: { horizontal: horizontalImpactError, freeFall: freeFallError },
  denseMs: { median: rounded(measurements[49]), p95: rounded(measurements[94]), max: rounded(measurements[99]) }
};
console.log(JSON.stringify(report, null, 2));
assert.ok(measurements[94] < 30, 'dense 12-rail solve should stay under 30ms at p95');
