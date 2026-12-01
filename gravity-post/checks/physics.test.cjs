const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const file = require('node:path').join(__dirname, '..', 'physics.js');
const F = require(file);

function near(actual, expected, tolerance = 1e-8) {
  assert.ok(Number.isFinite(actual) && Math.abs(actual - expected) <= tolerance,
    `expected ${actual} within ${tolerance} of ${expected}`);
}

test('classic browser script exposes the same physical result as CommonJS', () => {
  const context = { window: {} };
  vm.runInNewContext(fs.readFileSync(file, 'utf8'), context);
  const other = context.window.Flyby;
  const m = F.missions[0];
  near(other.solve(other.missions[0], m.defaultB, m.defaultV).outSpeed,
    F.solve(m, m.defaultB, m.defaultV).outSpeed);
});

test('relative specific energy and signed angular momentum are conserved in both passing directions', () => {
  for (const b of [-3.4, 3.4]) {
    const v = 6.3;
    const orbit = F.solve(F.missions[0], b, v);
    assert.equal(orbit.collision, false);
    assert.equal(orbit.samples.length, 181);
    for (const p of orbit.samples) {
      const r = Math.hypot(p.x, p.y) * F.radiusKm;
      near((p.vx ** 2 + p.vy ** 2) / 2 - F.mu / r, v ** 2 / 2);
      near((p.x * p.vy - p.y * p.vx) * F.radiusKm, -b * F.radiusKm * v, 1e-6);
    }
    near(Math.sign(orbit.bendDeg), -Math.sign(b));
    const expectedBend = -Math.sign(b) * 2 * Math.atan(F.mu / (Math.abs(b) * F.radiusKm * v*v)) * 180 / Math.PI;
    near(orbit.bendDeg, expectedBend);
    const closest = orbit.samples[90];
    near(closest.t, 0);
    near(Math.hypot(closest.x, closest.y), orbit.periapsisR);
    assert.ok(orbit.periapsisR > 1);
    for (const p of [orbit.samples[0], orbit.samples.at(-1)]) {
      near(Math.hypot(p.x, p.y), F.exitRadiusR);
    }
  }
});

test('a grazing or head-on encounter stops at first physical contact without outgoing telemetry', () => {
  const v = 6.4;
  const grazing = Math.sqrt(1 + 2 * F.mu / (F.radiusKm * v*v));
  for (const b of [0, 0.5, -0.5, grazing, -grazing, grazing - 1e-6]) {
    const orbit = F.solve(F.missions[0], b, v);
    assert.equal(orbit.collision, true);
    assert.equal(orbit.hit, false);
    for (const field of ['outSpeed', 'outHeading', 'deltaSpeed', 'speedError', 'headingError', 'bendDeg']) {
      assert.equal(orbit[field], null);
    }
    assert.ok(orbit.samples.every(p => Math.hypot(p.x, p.y) >= 1 - 1e-10));
    const final = orbit.samples.at(-1);
    assert.ok(final.t <= 1e-8);
    near(Math.hypot(final.x, final.y), 1);
  }
  assert.equal(F.solve(F.missions[0], grazing + 1e-6, v).collision, false);
});

test('constant physical time steps reproduce velocity and uniform planet motion', () => {
  const m = F.missions[1];
  const o = F.solve(m, -3.2, 6.1, 801);
  for (let i = 1; i < o.samples.length - 1; i++) {
    const prev = o.samples[i - 1];
    const p = o.samples[i];
    const next = o.samples[i + 1];
    near(next.t - p.t, p.t - prev.t);
    near(p.px, m.planetSpeed * p.t / F.radiusKm);
    near(p.py, 0);
    near(p.ix - p.x, p.px);
    near(p.iy - p.y, p.py);
    near((next.x - prev.x) * F.radiusKm / (next.t - prev.t), p.vx, 0.00022);
    near((next.y - prev.y) * F.radiusKm / (next.t - prev.t), p.vy, 0.00022);
  }
});

test('the inertial asymptotic velocity triangle controls both acceleration and braking', () => {
  const m = F.missions[0];
  const routes = [F.solve(m, 2.9, 6.5), F.solve(m, -2.9, 6.5)];
  assert.ok(routes[0].deltaSpeed > 0 && routes[1].deltaSpeed < 0);
  for (const o of routes) {
    const angleOut = (m.inboundDeg + o.bendDeg) * Math.PI / 180;
    const vx = m.planetSpeed + 6.5 * Math.cos(angleOut);
    const vy = 6.5 * Math.sin(angleOut);
    near(o.outSpeed, Math.hypot(vx, vy));
    near(o.outHeading, Math.atan2(vy, vx) * 180 / Math.PI);
    near(o.deltaSpeed, o.outSpeed - o.inSpeed);
    const uInX = 6.5 * Math.cos(m.inboundDeg * Math.PI / 180);
    near((o.outSpeed ** 2 - o.inSpeed ** 2) / 2, m.planetSpeed * (vx - m.planetSpeed - uInX));
  }
});

test('heading errors wrap across ±180 degrees', () => {
  near(F.angleDifference(-179, 179), 2);
  near(F.angleDifference(179, -179), -2);
  const m = { ...F.missions[0], planetSpeed: 0, inboundDeg: 150 };
  const o = F.solve(m, -3, 6.4);
  const target = { ...m, targetHeading: o.outHeading + 360, targetSpeed: o.outSpeed };
  const assessed = F.solve(target, -3, 6.4);
  near(assessed.headingError, 0);
  assert.equal(assessed.hit, true);
});

test('each authored target can be reached on the input grid from a safe unsolved default', () => {
  assert.equal(F.missions.length, 3);
  for (const m of F.missions) {
    const start = F.solve(m, m.defaultB, m.defaultV);
    assert.equal(start.collision, false);
    assert.equal(start.hit, false);
    let wins = 0;
    for (let bi = -50; bi <= 50; bi++) {
      for (let vi = 40; vi <= 100; vi++) {
        const o = F.solve(m, bi / 10, vi / 10, 3);
        if (o.hit) {
          assert.ok(!o.collision && o.periapsisR > 1);
          assert.ok(Math.abs(o.speedError) <= m.speedTolerance);
          assert.ok(Math.abs(o.headingError) <= m.headingTolerance);
          wins++;
        }
      }
    }
    assert.ok(wins > 0, m.id);
  }
});
