'use strict';

const fs = require('node:fs');
const nodePath = require('node:path');
const assert = require('node:assert/strict');
const { performance } = require('node:perf_hooks');

function routeCost(base, path, count) {
  // Simpson's rule exactly integrates squared distance between corresponding
  // points on two straight segments. Its three samples provide an independent
  // check of the optimizer's closed-form endpoint formula.
  const point = (pin) => [100 * Math.cos(pin * 2 * Math.PI / count), 100 * Math.sin(pin * 2 * Math.PI / count)];
  let cost = 0;
  for (let i = 1; i < base.length; i++) {
    const a = point(base[i - 1]), b = point(base[i]);
    const c = point(path[i - 1]), d = point(path[i]);
    const start = (a[0] - c[0]) ** 2 + (a[1] - c[1]) ** 2;
    const end = (b[0] - d[0]) ** 2 + (b[1] - d[1]) ** 2;
    const mid = ((a[0] + b[0] - c[0] - d[0]) / 2) ** 2 + ((a[1] + b[1] - c[1] - d[1]) / 2) ** 2;
    cost += (start + 4 * mid + end) / 6;
  }
  return cost;
}

function separated(a, b, count) {
  const diff = Math.abs(a - b);
  return Math.min(diff, count - diff) >= Math.ceil(count / 24);
}

function verify(solver) {
  const csv = fs.readFileSync(nodePath.join(__dirname, '../evidence/pearl.csv'), 'utf8').trim().split(/\r?\n/);
  const base = [Number(csv[1].split(',')[1]) - 1, ...csv.slice(1).map(row => Number(row.split(',')[2]) - 1)];
  const prefix = Math.floor((base.length - 1) / 2);
  const start = performance.now();
  const plan = solver.repair(base, 144, prefix, base[prefix + 1]);
  const elapsedMs = performance.now() - start;
  assert.equal(plan.path.length, base.length);
  assert.deepEqual(base.slice(0, prefix + 1), plan.path.slice(0, prefix + 1));
  for (let i = prefix + 1; i < base.length; i++) {
    assert.ok(!plan.blocked.includes(plan.path[i]));
    if (!plan.blocked.includes(base[i])) assert.equal(plan.path[i], base[i]);
    assert.ok(separated(plan.path[i - 1], plan.path[i], 144));
  }
  assert.ok(plan.changed.length > 0);
  assert.ok(Math.abs(routeCost(base, plan.path, 144) - plan.cost) < 1e-7);
  assert.ok(elapsedMs < 500);
  const small = [0, 38, 42, 51];
  const fixed = solver.repair(small, 96, 0, 40);
  let best = Infinity, feasible = 0;
  for (let a = 0; a < 96; a++) {
    for (let b = 0; b < 96; b++) {
      if ((a >= 38 && a <= 42) || (b >= 38 && b <= 42)) continue;
      if (!separated(0, a, 96) || !separated(a, b, 96) || !separated(b, 51, 96)) continue;
      feasible++;
      best = Math.min(best, routeCost(small, [0, a, b, 51], 96));
    }
  }
  assert.ok(Math.abs(fixed.cost - best) < 1e-7);
  console.log(JSON.stringify({
    segments: base.length - 1, prefix, closedPinsOneBased: plan.blocked.map(n => n + 1),
    changed: plan.changed.length, costMmSquared: plan.cost, elapsedMs: Number(elapsedMs.toFixed(2)),
    exhaustiveCandidates: feasible, exhaustiveMinimum: best, smallPlanCost: fixed.cost
  }));
}
module.exports = { verify, routeCost, separated };
if (require.main === module) verify(require('../src/repair.js'));
