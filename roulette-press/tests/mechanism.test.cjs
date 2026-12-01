const assert = require('node:assert/strict');
const test = require('node:test');

require('../src/mechanism.js');
const { stats, pose, trace, partialTrace } = globalThis.Press.mechanics;
const base = { fixed: 84, rolling: 36, hole: 0.7, mode: 'inside', rotation: 0, scale: 1 };
const near = (actual, wanted, tolerance = 1e-9) =>
  assert.ok(Math.abs(actual - wanted) <= tolerance, `${actual} expected near ${wanted}`);

test('a 7:3 gear pair closes after three orbits with seven lobes', () => {
  for (const mode of ['inside', 'outside']) {
    const layer = { ...base, mode, rotation: 73 };
    assert.deepEqual(stats(layer), { orbits: 3, lobes: 7 });
    const start = pose(layer, 0);
    for (const time of [1 / 3, 2 / 3]) {
      const p = pose(layer, time);
      near(p.cx, start.cx);
      near(p.cy, start.cy);
      assert.ok(Math.hypot(p.x - start.x, p.y - start.y) > 0.01);
    }
    assert.deepEqual(pose(layer, 1), start);
  }
});

test('a rim pen on a 2:1 inside pair retraces the tilted diameter', () => {
  const layer = { ...base, fixed: 72, rolling: 36, hole: 1, rotation: 90, scale: 0.35 };
  for (let i = 0; i <= 50; i++) {
    const p = pose(layer, i / 50);
    near(p.x, 0);
    near(p.y, 0.35 * Math.cos(2 * Math.PI * i / 50));
  }
});

test('an outside rim pen starts at the fixed gear and reaches the far rim', () => {
  const layer = { ...base, fixed: 60, rolling: 20, mode: 'outside', hole: 1 };
  const start = pose(layer, 0);
  near(start.x, 0.6);
  near(start.cx, 0.8);
  near(start.rollingRadius, 0.2);
  const tip = pose(layer, 1 / 6);
  near(tip.x, 0.5);
  near(tip.y, Math.sqrt(3) / 2);
});

test('both gears, their shared tangent and the pen agree at parameter extremes', () => {
  for (const fixed of [60, 72, 84, 96]) {
    for (const rolling of [12, fixed - 1]) {
      for (const mode of ['inside', 'outside']) {
        for (const hole of [0.1, 1]) {
          for (const progress of [0, 0.00587, 0.3746, 0.992, 1]) {
            const layer = { fixed, rolling, mode, hole, scale: 0.78, rotation: 359 };
            const p = pose(layer, progress);
            near(p.fixedRadius / p.rollingRadius, fixed / rolling);
            near(Math.hypot(p.x - p.cx, p.y - p.cy), hole * p.rollingRadius);
            near(Math.hypot(p.contactX, p.contactY), p.fixedRadius);
            near(Math.hypot(p.contactX - p.cx, p.contactY - p.cy), p.rollingRadius);
            assert.ok(Math.hypot(p.cx, p.cy) + p.rollingRadius <= layer.scale + 1e-12);
            assert.ok(Math.hypot(p.x, p.y) <= layer.scale + 1e-12);
          }
        }
      }
    }
  }
});

test('the rolling material at the contact point has zero instantaneous velocity', () => {
  const delta = 1e-6;
  for (const mode of ['inside', 'outside']) {
    const layer = { ...base, mode, rotation: 245 };
    for (const t of [0.003, 0.37, 0.891]) {
      const [before, p, after] = [t - delta, t, t + delta].map(u => pose(layer, u));
      const angle = q => Math.atan2(q.y - q.cy, q.x - q.cx);
      const spin = Math.sin(angle(after) - angle(before)) / (2 * delta);
      const vx = (after.cx - before.cx) / (2 * delta);
      const vy = (after.cy - before.cy) / (2 * delta);
      near(vx - spin * (p.contactY - p.cy), 0, 1e-7);
      near(vy + spin * (p.contactX - p.cx), 0, 1e-7);
    }
  }
});

// Decode and evaluate the exported cubic spans between their knots. Comparing
// interior points catches control handles that are too long or incorrectly rotated.
function checkTrace(layer) {
  const d = trace(layer);
  assert.match(d, /^M.*Z$/s);
  const [move, ...spans] = d.slice(1, -1).split('C');
  const pairNumbers = s => s.trim().split(/[ ,]+/).map(Number);
  let [x, y] = pairNumbers(move);
  for (const [i, span] of spans.entries()) {
    const [a, b, c, e, endX, endY] = pairNumbers(span);
    for (const u of [0, 0.2, 0.5, 0.8, 1]) {
      const v = 1 - u;
      const px = v ** 3 * x + 3 * v ** 2 * u * a + 3 * v * u ** 2 * c + u ** 3 * endX;
      const py = v ** 3 * y + 3 * v ** 2 * u * b + 3 * v * u ** 2 * e + u ** 3 * endY;
      const point = pose(layer, (i + u) / spans.length);
      assert.ok(Math.hypot(px - point.x, py - point.y) < 0.001);
    }
    [x, y] = [endX, endY];
  }
  assert.ok(spans.length > 0);
  near(x, pairNumbers(move)[0]);
  near(y, pairNumbers(move)[1]);
}

test('SVG spans follow the physical trace for small, large and nearly equal gears', () => {
  for (const mode of ['inside', 'outside']) {
    for (const rolling of [12, 13, 48, 95]) {
      for (const hole of [0.1, 1]) {
        checkTrace({ ...base, fixed: 96, mode, rolling, hole, rotation: 291 });
      }
    }
  }
});

test('a physical prefix starts at the move, preserves finished spans, and closes only at completion', () => {
  const layer = { ...base, hole: 1 };
  const complete = trace(layer);
  const [move, ...spans] = complete.slice(0, -1).split('C');
  assert.equal(partialTrace(layer, 0), move);
  assert.equal(partialTrace(layer, 1), complete);
  for (const t of [0.00003, 0.13, 0.5, 0.931, 0.99999]) {
    const path = partialTrace(layer, t);
    const done = Math.floor(t * spans.length);
    const expectedPrefix = [move, ...spans.slice(0, done)].join('C');
    assert.ok(path.startsWith(expectedPrefix));
    assert.equal(path.split('C').length - 1, Math.ceil(t * spans.length));
    assert.ok(!path.endsWith('Z'));
  }
});

test('a growing terminal cubic follows the pen even with a 96:95 gear pair', () => {
  for (const mode of ['inside', 'outside']) {
    for (const rolling of [12, 48, 95]) {
      const layer = { ...base, fixed: 96, rolling, mode, hole: 1, rotation: 271 };
      const count = trace(layer).split('C').length - 1;
      for (const t of [0.00003, 0.13, 0.7311, 0.9431, 0.99999]) {
        const spans = partialTrace(layer, t).split('C');
        const [a, b, c, d, x, y] = spans.pop().split(/[ ,]/).map(Number);
        const prev = spans.pop().replace(/^M/, '').split(/[ ,]/).map(Number);
        const [x0, y0] = prev.slice(-2);
        const end = pose(layer, t);
        assert.ok(Math.hypot(x - end.x, y - end.y) <= 0.000008);
        const t0 = (Math.ceil(t * count) - 1) / count;
        const mid = pose(layer, (t0 + t) / 2);
        near((x0 + 3 * a + 3 * c + x) / 8, mid.x, 0.0002);
        near((y0 + 3 * b + 3 * d + y) / 8, mid.y, 0.0002);
      }
    }
  }
});

test('in-place edits and switching back to a prior layer update the animated geometry', () => {
  const layer = { ...base };
  const t = 0.374;
  const first = partialTrace(layer, t);
  for (const [field, value] of Object.entries({
    rotation: 45, mode: 'outside', scale: 0.62, hole: 0.23, fixed: 96, rolling: 35
  })) {
    const saved = layer[field];
    layer[field] = value;
    const changed = partialTrace(layer, t);
    assert.notEqual(changed, first);
    const [x, y] = changed.slice(changed.lastIndexOf(' ') + 1).split(',').map(Number);
    const p = pose(layer, t);
    near(p.x, x, 0.000006);
    near(p.y, y, 0.000006);
    layer[field] = saved;
    assert.equal(partialTrace(layer, t), first);
  }
});
