// Run with "node checks/spike.cjs" from gravity-post/. Exit code 1 rejects the model.
const assert = require('node:assert/strict');
const { performance } = require('node:perf_hooks');
const F = require('../physics.js');

console.log('Exact hyperbola spike. Budget: 25 minutes, at most two formulations.');
console.log('Pass: all three receivers reachable on 0.1 grid from unsolved defaults; both signs of speed change;');
console.log('relative energy error < 1e-6; contact at 1 R with no interior samples; median for 181 samples < 25 ms.');

let maxEnergyError = 0;
let maxContactError = 0;
let minSampleRadius = Infinity;
let gains = 0;
let losses = 0;
let contacts = 0;
let routes = 0;
let samples = 0;
const winners = [];

for (const m of F.missions) {
  const initial = F.solve(m, m.defaultB, m.defaultV);
  assert.ok(!initial.collision && !initial.hit);
  let hits = 0;
  let winningGains = 0;
  let winningLosses = 0;
  let collisions = 0;
  for (let bi = -50; bi <= 50; bi++) {
    for (let vi = 40; vi <= 100; vi++) {
      const v = vi / 10;
      const orbit = F.solve(m, bi / 10, v, 13);
      routes++;
      for (const p of orbit.samples) {
        const r = Math.hypot(p.x, p.y);
        const energy = (p.vx ** 2 + p.vy ** 2) / 2 - F.mu / (r * F.radiusKm);
        const relativeError = Math.abs(energy / (v ** 2 / 2) - 1);
        maxEnergyError = Math.max(maxEnergyError, relativeError);
        minSampleRadius = Math.min(minSampleRadius, r);
        samples++;
      }
      if (orbit.collision) {
        const end = orbit.samples.at(-1);
        maxContactError = Math.max(maxContactError, Math.abs(Math.hypot(end.x, end.y) - 1));
        assert.equal(orbit.outSpeed, null);
        collisions++;
      } else {
        assert.ok(orbit.periapsisR > 1);
        if (orbit.deltaSpeed > 0) gains++;
        if (orbit.deltaSpeed < 0) losses++;
      }
      if (orbit.hit) {
        hits++;
        if (orbit.deltaSpeed > 0) winningGains++;
        if (orbit.deltaSpeed < 0) winningLosses++;
      }
    }
  }
  assert.ok(hits > 0 && collisions > 0);
  contacts += collisions;
  winners.push({ mission: m.id, hits, winningGains, winningLosses, collisions });
}
assert.ok(gains > 0 && losses > 0);
assert.ok(winners[0].winningGains > 0 && winners[1].winningLosses > 0);
assert.ok(maxEnergyError < 1e-6 && maxContactError < 1e-8 && minSampleRadius >= 1 - 1e-8);

const timings = [];
for (let i = 0; i < 330; i++) {
  const m = F.missions[i % F.missions.length];
  const start = performance.now();
  F.solve(m, m.defaultB, m.defaultV, 181);
  if (i >= 30) timings.push(performance.now() - start);
}
timings.sort((a, b) => a - b);
const medianMs = (timings[149] + timings[150]) / 2;
console.log(JSON.stringify({ routes, samples, winners, gains, losses, contacts, maxEnergyError,
  maxContactError, minSampleRadius, medianMs }, null, 2));
assert.ok(medianMs < 25);
console.log('PASS');
