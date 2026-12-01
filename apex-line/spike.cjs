// Run with node spike.cjs. Times are seconds and battery energy is kJ.
const assert = require('node:assert/strict');
const {performance} = require('node:perf_hooks');
const M = require('./model.js');
const off = M.solve(Array(8).fill(0)), full = M.solve(Array(8).fill(2)), base = M.solve(M.baseLevels);
const placements = Array.from({length:8}, (_, k) => M.solve(Array.from({length:8}, (_, i) => i===k ? 2 : 0)))
  .filter(r=>r.valid).sort((a,b)=>a.lap-b.lap);
let started = performance.now();
for (let i = 0; i < 100; i++) M.solve(M.zones.map((_, k) => Math.floor(i/(3**k))%3));
const meanMs = (performance.now()-started)/100;
started = performance.now();
const optimal = M.best();
const searchMs = performance.now()-started;
function describe(run) {
  return {levels:run.levels, lap:run.lap, finishCharge:run.finishCharge, used:run.used, recovered:run.recovered, valid:run.valid};
}
const placementGain = placements.at(-1).lap-placements[0].lap;
console.log(JSON.stringify({off:describe(off), base:describe(base), opening:describe(M.solve()), full:describe(full), fastPlacement:describe(placements[0]),
  slowPlacement:describe(placements.at(-1)), placementGain, optimal:describe(optimal), examined:optimal.examined,
  feasible:optimal.feasible, meanMs, searchMs}, null, 2));
assert.ok(off.valid && base.valid && !full.valid && optimal.valid && optimal.examined === 3**8);
assert.ok(meanMs<16 && placementGain>=0.15);
for (const run of [off, full, base, optimal, ...placements]) {
  assert.ok(run.charge.every(e=>e>=-1e-7 && e<=M.capacity+1e-7));
  assert.ok(Math.abs(M.startCharge-run.used+run.recovered-run.finishCharge)<1e-7);
  assert.ok(Math.abs(M.vehicle.startSpeed-run.finishSpeed)<1e-7);
}
