const { test } = require('node:test');
const assert = require('node:assert/strict');
const { BASE, MAX_LIFT, desired, actual, solve } = require('../src/mechanism.js');

function close(value, reference, tolerance = 1e-8) {
  assert.ok(Math.abs(value - reference) < tolerance, `${value} differs from ${reference}`);
}

test('cyclic interpolation hits all knots and stays within each neighboring pair', () => {
  const knots = [2, 3, 12, 11, 4, 4, 17, 20];
  for (let index = 0; index < knots.length; index++) {
    close(desired(knots, index * 45), knots[index]);
    const next = knots[(index + 1) % knots.length];
    let previous = knots[index];
    for (let offset = 0; offset <= 45; offset += 0.25) {
      const value = desired(knots, index * 45 + offset);
      assert.ok(value >= Math.min(knots[index], next) - 1e-8);
      assert.ok(value <= Math.max(knots[index], next) + 1e-8);
      assert.ok((value - previous) * (next - knots[index]) >= -1e-8);
      previous = value;
    }
  }
  close(desired(knots, -2.5), desired(knots, 717.5));
  const leftSlope = (desired(knots, 0) - desired(knots, -0.001)) / 0.001;
  const rightSlope = (desired(knots, 0.001) - desired(knots, 0)) / 0.001;
  close(leftSlope, rightSlope, 0.0001);
});

test('constant lift, including both travel limits, has zero deficit and travel at sampled normals', () => {
  assert.equal(BASE, 25);
  assert.equal(MAX_LIFT, 20);
  for (const height of [0, 8, 20]) {
    const cam = solve(Array(8).fill(height));
    for (let angle = 0; angle < 360; angle++) {
      close(actual(cam, angle), height);
      close(actual(cam, angle + 0.25), height, 0.002);
    }
    close(cam.minLift, height);
    close(cam.maxLift, height);
    close(cam.travel, 0);
    close(cam.maxLoss, 0);
    assert.equal(cam.worstAngle, 0);
  }
});

test('a sharp isolated crest is clipped, all sampled constraints hold, and readback agrees with rotated vertices', () => {
  const knots = [0, 20, 0, 0, 0, 0, 0, 0];
  const cam = solve(knots);
  assert.ok(cam.maxLoss > 1);
  assert.ok(cam.worstAngle > 40 && cam.worstAngle < 50);
  close(cam.maxLoss, desired(knots, cam.worstAngle) - actual(cam, cam.worstAngle));
  close(cam.travel, cam.maxLift - cam.minLift);
  for (let angle = 0; angle < 360; angle += 0.25) {
    const radians = angle * Math.PI / 180;
    const topY = Math.min(...cam.points.map(p => p.x * Math.sin(radians) + p.y * Math.cos(radians)));
    const physicalLift = -topY - BASE;
    close(actual(cam, angle), physicalLift);
    close(actual(cam, angle - 720), physicalLift);
    assert.ok(physicalLift >= -1e-8);
    assert.ok(physicalLift <= desired(knots, angle) + (angle % 0.5 ? 0.003 : 1e-8));
  }
});

test('a realizable gentle rise is retained, and equal peaks report the earliest angle', () => {
  const gentle = solve([4, 5, 6, 5, 4, 3, 2, 3]);
  assert.ok(gentle.maxLoss < 1e-8);
  close(gentle.travel, 4);
  const tied = solve([0, 20, 0, 20, 0, 20, 0, 20]);
  assert.equal(tied.worstAngle, 45);
});
