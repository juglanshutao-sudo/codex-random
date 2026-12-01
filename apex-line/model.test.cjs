const assert = require('node:assert/strict');
const test = require('node:test');
const M = require('./model.js');

test('a 50 m circle at 12.5 m/s² gives 25 m/s and 4π seconds', () => {
  const circle = Array.from({length: 512}, (_, i) => ({
    x: 50 * Math.cos(i * Math.PI / 256), y: 50 * Math.sin(i * Math.PI / 256)
  }));
  const run = M.solvePath(circle, {lateral: 12.5, acceleration: 4, braking: 9, topSpeed: 70});
  assert.ok(run.speeds.every(speed => Math.abs(speed - 25) < 1e-7));
  assert.ok(Math.abs(run.lap - 4 * Math.PI) < 0.001);
});

test('each edge, including the finish, satisfies engine and brake limits', () => {
  const run = M.solve(M.zero);
  const a = M.vehicle.acceleration, b = M.vehicle.braking;
  let engineActive = false, brakeActive = false;
  for (let i = 0; i < run.points.length; i++) {
    const j = (i + 1) % run.points.length;
    const ds = run.distances[i + 1] - run.distances[i];
    const acceleration = (run.speeds[j] ** 2 - run.speeds[i] ** 2) / (2 * ds);
    assert.ok(ds > 0 && run.times[i + 1] > run.times[i]);
    assert.ok(acceleration <= a + 1e-8 && acceleration >= -b - 1e-8);
    engineActive ||= Math.abs(acceleration - a) < 1e-8;
    brakeActive ||= Math.abs(acceleration + b) < 1e-8;
  }
  assert.ok(engineActive && brakeActive);
  assert.equal(run.lap, run.times.at(-1));
  assert.equal(run.length, run.distances.at(-1));
});

test('periodic line hits every gate and stays inside at extreme lateral inputs', () => {
  assert.ok(M.gates?.length >= 6);
  const inputs = M.gates.map((_, i) => (i % 2 ? -500 : 500));
  const run = M.solve(inputs);
  M.gates.forEach((g, k) => {
    const s = M.center[g.index], p = run.points[g.index];
    const d = (p.x - s.x) * s.nx + (p.y - s.y) * s.ny;
    assert.ok(Math.abs(d - Math.sign(inputs[k]) * M.maxOffset) < 1e-8);
  });
  run.points.forEach((p, i) => {
    assert.ok(Math.hypot(p.x - M.center[i].x, p.y - M.center[i].y) <= M.maxOffset + 1e-8);
  });
  assert.ok(M.halfWidth > M.maxOffset);
});

test('time lookup follows acceleration within a segment and wraps at the finish', () => {
  const run = M.solve(M.zero);
  const i = run.speeds.findIndex((v, j) => run.speeds[j+1] > v + 0.1);
  assert.ok(i >= 0);
  const t0 = run.times[i], t1 = run.times[i+1];
  const mid = M.atTime(run, (t0+t1)/2);
  const speed = run.speeds[i], endSpeed = run.speeds[i+1];
  assert.ok(Math.abs(mid.speed - (speed + endSpeed) / 2) < 1e-8);
  const traveled = Math.hypot(mid.x-run.points[i].x, mid.y-run.points[i].y);
  assert.ok(Math.abs(traveled - (speed + mid.speed) * (t1-t0)/4) < 1e-8);
  assert.deepEqual(M.atTime(run, run.lap), M.atTime(run, 0));
});

test('every possible line segment lies inside its convex strip of road', () => {
  function atOffset(i, offset) {
    const p = M.center[i];
    return {x: p.x + p.nx * offset, y: p.y + p.ny * offset};
  }
  function turn(a, b, c) {
    return (b.x-a.x)*(c.y-a.y) - (b.y-a.y)*(c.x-a.x);
  }
  for (let i = 0; i < M.center.length; i++) {
    const j = (i+1) % M.center.length, w = M.halfWidth;
    const cell = [atOffset(i, -w), atOffset(j, -w), atOffset(j, w), atOffset(i, w)];
    for (let k = 0; k < 4; k++) {
      assert.ok(turn(cell[k], cell[(k+1) % 4], cell[(k+2) % 4]) > 0);
    }
  }
  // Endpoints of the line lie on opposite cross-sections of each convex cell;
  // linear interpolation therefore stays inside, including between samples.
  const offsets = M.gates.map((_, i) => i % 2 ? -M.maxOffset : M.maxOffset);
  const positions = M.solve(offsets).points;
  positions.forEach((p, i) => {
    const c = M.center[i];
    const tangential = (p.x-c.x)*c.ny - (p.y-c.y)*c.nx;
    const lateral = (p.x-c.x)*c.nx + (p.y-c.y)*c.ny;
    assert.ok(Math.abs(tangential) < 1e-8 && Math.abs(lateral) < M.halfWidth);
  });
});

test('moving the finish to another station leaves all physical speed limits invariant', () => {
  const original = M.solve(M.zero);
  const start = M.gates[2].index;
  const points = original.points.slice(start).concat(original.points.slice(0, start));
  const rotated = M.solvePath(points);
  assert.ok(Math.abs(rotated.lap - original.lap) < 1e-9);
  rotated.speeds.forEach((v, i) => {
    assert.ok(Math.abs(v-original.speeds[(i+start) % points.length]) < 1e-9);
  });
});
