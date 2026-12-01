const { test } = require('node:test');
const assert = require('node:assert/strict');

require('../src/geometry.js');
const { model } = globalThis.KilnGeometry;
const stations = [0, 0.07, 0.22, 0.44, 0.66, 0.84, 1];

function near(actual, expected, tolerance, description) {
  assert.ok(Math.abs(actual - expected) <= tolerance,
    `${description}: expected ${expected} ± ${tolerance}, got ${actual}`);
}

function radiusAt(samples, z) {
  const above = samples.findIndex(sample => sample.z >= z);
  assert.ok(above >= 0, `Profile ends below ${z} mm`);
  if (above === 0 || samples[above].z === z) return samples[above].r;
  const a = samples[above - 1];
  const b = samples[above];
  return a.r + (b.r - a.r) * (z - a.z) / (b.z - a.z);
}

test('a cylinder holds only the space above its floor and inside its walls', () => {
  const vessel = model({ height: 100, radii: Array(7).fill(42), wall: 4 });
  const mlPerMillimeter = Math.PI * 38 ** 2 / 1000;
  near(vessel.capacity, 96 * mlPerMillimeter, 0.001, 'capacity in mL');
  near(vessel.volumeAt(64), 60 * mlPerMillimeter, 0.001, 'water at 64 mm');
  near(vessel.levelFor(60 * mlPerMillimeter), 64, 0.001, 'waterline in mm');
  near(vessel.maxRadius, 42, 0.001, 'outside radius in mm');
});

test('a linear taper agrees with the frustum formula at the rim and at an intermediate pour', () => {
  const vessel = model({ height: 100, radii: stations.map(f => 25 + 25 * f), wall: 4 });
  // At z = 4, the outside radius is 26 mm and the inside radius is 22 mm.
  // At z = 52 and 100, the inside radii are 34 mm and 46 mm respectively.
  const partialMl = Math.PI * 48 * (22 ** 2 + 22 * 34 + 34 ** 2) / 3000;
  const fullMl = Math.PI * 96 * (22 ** 2 + 22 * 46 + 46 ** 2) / 3000;
  near(vessel.capacity, fullMl, 0.015, 'tapered capacity');
  near(vessel.volumeAt(52), partialMl, 0.015, 'partly filled taper');
  near(vessel.levelFor(partialMl), 52, 0.01, 'tapered waterline');
});

test('height and volume queries clamp to the usable floor and rim', () => {
  const vessel = model({ height: 120, radii: [26, 29, 42, 49, 41, 33, 35], wall: 5 });
  for (const z of [-30, 0, 4.9, 5]) near(vessel.volumeAt(z), 0, 1e-8, 'dry floor');
  for (const z of [120, 170]) near(vessel.volumeAt(z), vessel.capacity, 1e-7, 'brimful');
  for (const ml of [-400, 0]) near(vessel.levelFor(ml), 5, 0.001, 'empty waterline');
  for (const ml of [vessel.capacity, vessel.capacity + 200]) {
    near(vessel.levelFor(ml), 120, 0.001, 'overflow waterline');
  }
});

test('station edits preserve the control radii without introducing extra bulges or hollows', () => {
  const height = 120;
  const radii = [27, 27, 51, 63, 31, 36, 32];
  const { outer, maxRadius } = model({ height, radii, wall: 3 });
  near(outer[0].z, 0, 1e-7, 'outside foot');
  near(outer.at(-1).z, height, 1e-7, 'outside lip');
  near(maxRadius, 63, 0.08, 'widest control');
  for (let i = 1; i < outer.length; i++) assert.ok(outer[i].z > outer[i - 1].z);
  for (const [i, f] of stations.entries()) {
    near(radiusAt(outer, height * f), radii[i], 0.08, `radius at station ${i}`);
    if (i === 0) continue;
    const start = height * stations[i - 1];
    const end = height * f;
    const sign = Math.sign(radii[i] - radii[i - 1]);
    let previous = radii[i - 1];
    for (const { z, r } of outer.filter(p => p.z > start && p.z < end)) {
      if (sign === 0) near(r, previous, 0.001, `flat side at ${z} mm`);
      else assert.ok(sign * (r - previous) >= -1e-7, `unexpected turn at ${z} mm`);
      assert.ok(r >= Math.min(radii[i], radii[i - 1]) - 1e-6);
      assert.ok(r <= Math.max(radii[i], radii[i - 1]) + 1e-6);
      previous = r;
    }
  }
});

test('the drawn inner section encloses the volume reported by the meter', () => {
  const wall = 7;
  const vessel = model({ height: 115, radii: [28, 24, 31, 59, 48, 35, 37], wall });
  near(vessel.inner[0].z, wall, 1e-8, 'floor in the drawing');
  near(vessel.inner.at(-1).z, vessel.height, 1e-8, 'rim in the drawing');
  let integratedMl = 0;
  for (const [i, p] of vessel.inner.entries()) {
    near(p.r + wall, radiusAt(vessel.outer, p.z), 0.025, 'horizontal wall thickness');
    if (i === 0) continue;
    const last = vessel.inner[i - 1];
    const h = p.z - last.z;
    assert.ok(h > 0);
    // Simpson's rule integrates the square of a linearly interpolated radius exactly.
    const midRadius = (last.r + p.r) / 2;
    integratedMl += h * Math.PI * (last.r ** 2 + 4 * midRadius ** 2 + p.r ** 2) / 6000;
    near(vessel.volumeAt(p.z), integratedMl, 0.04, `section volume at ${p.z} mm`);
  }
  near(vessel.capacity, integratedMl, 0.04, 'drawn capacity');
});

test('water rises monotonically through a narrow neck and fill levels round-trip', () => {
  const vessel = model({ height: 110, radii: [27, 32, 47, 59, 46, 22, 28], wall: 5 });
  let previousZ = vessel.wall;
  for (const fraction of [0.0001, 0.01, 0.1, 0.41, 0.5, 0.78, 0.97, 0.9999]) {
    const targetMl = fraction * vessel.capacity;
    const z = vessel.levelFor(targetMl);
    assert.ok(z > previousZ && z < vessel.height);
    near(vessel.volumeAt(z), targetMl, 0.002, 'round-trip volume');
    previousZ = z;
  }
});

test('widening the body or rim creates headroom and a thicker wall causes overflow sooner', () => {
  const profile = { height: 120, radii: [29, 32, 39, 44, 42, 38, 35], wall: 4 };
  const original = model(profile);
  const wideRim = model({ ...profile, radii: [29, 32, 39, 44, 42, 38, 47] });
  const wideBody = model({ ...profile, radii: [29, 32, 39, 57, 42, 38, 35] });
  const thick = model({ ...profile, wall: 8 });
  for (const larger of [wideRim, wideBody]) {
    assert.ok(larger.capacity > original.capacity);
    assert.ok(larger.levelFor(original.capacity) < profile.height);
  }
  assert.ok(thick.capacity < original.capacity);
  near(thick.levelFor(original.capacity), profile.height, 0.001, 'overflow after thickening');
});
