const assert = require('node:assert/strict');
const test = require('node:test');
const M = require('./model.js');

const close = (a, b, tolerance = 1e-7) => assert.ok(Math.abs(a-b) < tolerance, a+' ≠ '+b);
test('all policies share the prescribed flying start and terminal velocity', () => {
  for (const levels of [Array(8).fill(0), Array(8).fill(2), M.baseLevels]) {
    const run = M.solve(levels);
    close(run.speeds[0], M.vehicle.startSpeed);
    close(run.finishSpeed, M.vehicle.startSpeed);
    assert.equal(run.times.length, M.center.length + 1);
    assert.ok(run.times.every((time, i) => i === 0 || time > run.times[i-1]));
    close(run.lap, run.times.at(-1));
    close(run.length, M.trackLength);
  }
});

test('each segment charges only for motor work and recovers only braking work', () => {
  const v = M.vehicle;
  for (const levels of [Array(8).fill(0), Array(8).fill(2), M.baseLevels]) {
    const run = M.solve(levels);
    assert.ok(run.charge.every(q => q >= -1e-7 && q <= M.capacity+1e-7));
    close(run.charge[0], M.startCharge);
    let used = 0, recovered = 0;
    for (let i = 0; i < run.speeds.length; i++) {
      const u = run.speeds[i], w = run.speeds[(i+1) % run.speeds.length];
      const ds = run.distances[i+1]-run.distances[i], dt = run.times[i+1]-run.times[i];
      const kinetic = v.mass * (w*w-u*u)/2000;
      const baseWork = v.mass*v.acceleration*ds/1000;
      const draw = Math.max(0, kinetic-baseWork) / v.driveEfficiency;
      const harvest = Math.min(Math.max(0, -kinetic) * v.regenEfficiency, v.regenPower*dt, M.capacity-run.charge[i]);
      close(run.charge[i]-draw+harvest, run.charge[i+1]);
      assert.ok(draw*v.driveEfficiency <= v.motorPower[levels[M.zoneAt[i]]]*dt+1e-7);
      assert.ok(w*w >= u*u-2*v.braking*ds-1e-7);
      used += draw;
      recovered += harvest;
    }
    close(run.used, used);
    close(run.recovered, recovered);
    close(run.finishCharge, M.startCharge-used+recovered);
    close(run.zones.reduce((a, z) => a+z.used, 0), used);
    close(run.zones.reduce((a, z) => a+z.recovered, 0), recovered);
    close(run.zones.reduce((a, z) => a+z.time, 0), run.lap);
  }
});

test('reserve and sector assignment affect the feasible fastest lap', () => {
  const off = M.solve(Array(8).fill(0)), full = M.solve(Array(8).fill(2)), base = M.solve(M.baseLevels);
  assert.ok(off.valid && base.valid && !full.valid);
  close(off.used, 0);
  assert.ok(base.used > 0 && base.lap < off.lap && full.finishCharge < M.reserve);
  const runs = Array.from({length:8}, (_, k) => M.solve(Array.from({length:8}, (_, i) => i===k ? 2 : 0))).filter(r=>r.valid);
  assert.ok(Math.max(...runs.map(r=>r.lap))-Math.min(...runs.map(r=>r.lap)) >= 0.15);
});

test('time lookup follows constant acceleration and wraps exactly at the finish', () => {
  const run = M.solve(M.baseLevels);
  const i = run.speeds.findIndex((v,j)=>run.speeds[j+1]>v+0.1);
  assert.ok(i>=0);
  const dt = run.times[i+1]-run.times[i], mid = M.atTime(run,run.times[i]+dt/2);
  close(mid.speed, (run.speeds[i]+run.speeds[i+1])/2);
  close(Math.hypot(mid.x-run.points[i].x,mid.y-run.points[i].y), (run.speeds[i]+mid.speed)*dt/4);
  assert.deepEqual(M.atTime(run, run.lap), M.atTime(run,0));
});

test('corner speeds respect the geometric lateral grip limit around the whole circuit', () => {
  const run = M.solve(Array(8).fill(2));
  for (let i = 0; i < M.center.length; i++) {
    const n = M.center.length, a = M.center[(i+n-1)%n], b = M.center[i], c = M.center[(i+1)%n];
    const ab = Math.hypot(a.x-b.x, a.y-b.y), bc = Math.hypot(b.x-c.x, b.y-c.y);
    const ac = Math.hypot(a.x-c.x, a.y-c.y);
    const twiceArea = Math.abs((b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x));
    const lateralAcceleration = 2*twiceArea * run.speeds[i]**2 / (ab*bc*ac);
    assert.ok(lateralAcceleration <= M.vehicle.lateral+1e-7);
    assert.ok(run.speeds[i] <= M.vehicle.topSpeed);
  }
});

test('both optimizers match an independent full enumeration with equal flying starts and finishes', async () => {
  let fastest = Infinity, feasible = 0;
  for (let code = 0; code < 3**8; code++) {
    const levels = Array.from({length:8}, (_, i) => Math.floor(code/(3**i))%3);
    const run = M.solve(levels);
    close(run.finishSpeed, M.vehicle.startSpeed);
    if (run.finishCharge >= M.reserve) {
      feasible++;
      fastest = Math.min(fastest, run.lap);
    }
  }
  for (const result of [M.best(), await M.bestAsync()]) {
    assert.equal(result.examined, 3**8);
    assert.equal(result.feasible, feasible);
    close(result.lap, fastest);
    assert.ok(result.valid);
    close(M.solve(result.levels).lap, fastest);
  }
});

test('the editable opening strategy improves on the reference and leaves 15–30 kJ of headroom', () => {
  const draft = M.solve(), reference = M.solve(M.baseLevels);
  assert.equal(new Set(draft.levels).size, 3);
  assert.ok(draft.valid && draft.lap < reference.lap);
  assert.ok(draft.finishCharge-M.reserve > 15 && draft.finishCharge-M.reserve < 30);
});
