'use strict';

const assert = require('node:assert/strict');
const test = require('node:test');
const { project, filter, accumulate, image, nextAngle } = require('../src/engine.js');

function close(actual, expected, tolerance = 1e-6) {
  assert.ok(Math.abs(actual - expected) <= tolerance,
    `expected ${actual} to be within ${tolerance} of ${expected}`);
}

function binAt(projection, displacement) {
  assert.equal(projection.length % 2, 1, 'detector must have a central bin');
  return projection[(projection.length - 1) / 2 + displacement];
}

test('an asymmetric point moves to the correct detector bin as the view turns', () => {
  const n = 9;
  const pixels = new Float64Array(n * n);
  pixels[2 * n + 7] = 2; // x = 3, y = -2 relative to the center
  for (const [angle, offset] of [[0, 3], [90, -2], [180, -3]]) {
    const projection = project(pixels, n, angle);
    close(binAt(projection, offset), 2);
    close(projection.reduce((total, value) => total + value, 0), 2);
  }
  const diagonal = project(pixels, n, 45);
  close(binAt(diagonal, 0), 2 - Math.SQRT2);
  close(binAt(diagonal, 1), Math.SQRT2);
});

test('projections conserve total attenuation at off-grid angles, including corner pixels', () => {
  for (const n of [8, 9]) {
    const pixels = Float64Array.from({ length: n * n }, (_, i) => (i * 7 % 13) / 13);
    const total = pixels.reduce((sum, value) => sum + value, 0);
    for (const angle of [0, 1.25, 44.5, 90, 135.25, 178]) {
      const projection = project(pixels, n, angle);
      assert.ok(projection.every(value => value >= 0));
      close(projection.reduce((sum, value) => sum + value, 0), total, 2e-5);
    }
  }
});

test('the discrete ramp has the Ram-Lak impulse response and preserves a blank scan', () => {
  const impulse = new Float64Array(17);
  assert.ok(filter(impulse).every(value => value === 0));
  impulse[8] = 1;
  const response = filter(impulse);
  close(binAt(response, 0), 0.25);
  for (const sign of [-1, 1]) {
    close(binAt(response, sign), -1 / Math.PI ** 2);
    close(binAt(response, 2 * sign), 0);
    close(binAt(response, 3 * sign), -1 / (9 * Math.PI ** 2));
  }
});

test('backprojection interpolates between detector samples and adds successive views', () => {
  const n = 5;
  const sum = new Float64Array(n * n);
  const stripe = new Float64Array(11);
  stripe[6] = 1; // detector displacement +1
  accumulate(sum, n, stripe, 0);
  close(sum[1 * n + 3], 1);
  close(sum[2 * n + 2], 0);
  accumulate(sum, n, stripe, 60);
  close(sum[2 * n + 3], 1.5); // 1 from 0°, 0.5 from 60°
  close(sum[3 * n + 2], Math.sqrt(3) / 2);
  close(sum[1 * n + 2], 0);
});

test('image normalizes by the angular sample count and an empty scan is finite and black', () => {
  const sum = Float64Array.of(-2, 0, 4);
  const four = image(sum, 4);
  close(four[0], -Math.PI / 2);
  close(four[2], Math.PI);
  const empty = image(new Float64Array(3), 0);
  assert.deepEqual(Array.from(empty), [0, 0, 0]);
});

test('the next view fills the widest angular gap on a periodic 2° detector grid', () => {
  const grid = Array.from({ length: 90 }, (_, i) => i * 2);
  assert.equal(nextAngle([]), 0);
  assert.equal(nextAngle([0]), 90);
  assert.equal(nextAngle([180]), 90);
  assert.equal(nextAngle([178]), 88);
  assert.equal(nextAngle(grid.slice(0, -1)), 178);
  assert.equal(nextAngle(grid), null);
  const picked = [178, 4, 84, 32];
  while (picked.length < grid.length) {
    const next = nextAngle(picked);
    assert.ok(grid.includes(next) && !picked.includes(next), `repeated or invalid angle ${next}`);
    const separation = candidate => Math.min(...picked.map(angle => {
      const distance = Math.abs(candidate - angle);
      return Math.min(distance, 180 - distance);
    }));
    assert.equal(separation(next), Math.max(...grid.map(separation)));
    assert.equal(nextAngle([...picked].reverse()), next, 'result must be independent of insertion order');
    picked.push(next);
  }
});

// These detector samples come from the analytic chord length of an offset, uniform
// disc. They do not depend on the raster projector or any phantom in the application.
const disc = { x: 5, y: -7, radius: 12.25, attenuation: 0.72 };

function reconstructDisc(angles) {
  const n = 65;
  const sum = new Float64Array(n * n);
  for (const angle of angles) {
    const theta = angle * Math.PI / 180;
    const center = disc.x * Math.cos(theta) + disc.y * Math.sin(theta);
    const chords = Float64Array.from({ length: 101 }, (_, bin) => {
      const distance = bin - 50 - center;
      return 2 * disc.attenuation * Math.sqrt(Math.max(0, disc.radius ** 2 - distance ** 2));
    });
    accumulate(sum, n, filter(chords), angle);
  }
  const pixels = image(sum, angles.length);
  let coreSum = 0;
  let coreCount = 0;
  let exteriorSquaredSum = 0;
  let exteriorCount = 0;
  for (let row = 0; row < n; row++) {
    for (let col = 0; col < n; col++) {
      const radius = Math.hypot(col - 32 - disc.x, row - 32 - disc.y);
      const value = pixels[row * n + col];
      assert.ok(Number.isFinite(value));
      if (radius <= disc.radius - 3) {
        coreSum += value;
        coreCount++;
      }
      if (radius >= disc.radius + 3) {
        exteriorSquaredSum += value ** 2;
        exteriorCount++;
      }
    }
  }
  return { coreMean: coreSum / coreCount, exteriorRms: Math.sqrt(exteriorSquaredSum / exteriorCount) };
}

test('90 analytic disc views recover absolute attenuation and suppress sparse-view streaks', t => {
  const sparse = reconstructDisc([0, 45, 90, 135]);
  const dense = reconstructDisc(Array.from({ length: 90 }, (_, i) => i * 2));
  t.diagnostic(`core mean ${dense.coreMean.toFixed(5)} (expected 0.72), exterior RMS ${sparse.exteriorRms.toFixed(5)} at 4 views and ${dense.exteriorRms.toFixed(5)} at 90 views`);
  close(dense.coreMean, disc.attenuation, 0.025);
  assert.ok(dense.exteriorRms < 0.03, `dense exterior RMS ${dense.exteriorRms}`);
  assert.ok(dense.exteriorRms < sparse.exteriorRms * 0.35,
    `dense exterior RMS ${dense.exteriorRms}, sparse exterior RMS ${sparse.exteriorRms}`);
});
