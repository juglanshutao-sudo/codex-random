const { test } = require('node:test');
const assert = require('node:assert/strict');
const { existsSync } = require('node:fs');
const { join } = require('node:path');
const filename = join(__dirname, '../optics.js');
assert.ok(existsSync(filename), 'The optical engine must be loadable');
const { transmission, color } = require(filename);

function near(actual, expected) {
  assert.ok(Math.abs(actual - expected) < 1e-10, `expected ${expected}, got ${actual}`);
}

test('empty light path follows Malus law', () => {
  near(transmission([], 0, 550), 1);
  near(transmission([], 45, 550), 0.5);
  near(transmission([], 90, 550), 0);
});

test('a half-wave retarder at 45 degrees turns the polarization by 90 degrees', () => {
  near(transmission([{axis: 45, opd: 275}], 90, 550), 1);
  near(transmission([{axis: 0, opd: 275}], 90, 550), 0);
});

test('perpendicular equal retarders cancel, while identical retarders add', () => {
  near(transmission([{axis: 32, opd: 185}, {axis: 122, opd: 185}], 32, 530), transmission([], 32, 530));
  near(transmission([{axis: 45, opd: 137.5}, {axis: 45, opd: 137.5}], 90, 550), 1);
});

test('nonparallel retarders retain light-path order', () => {
  const layers = [{axis: 0, opd: 137.5}, {axis: 45, opd: 137.5}];
  near(transmission(layers, 45, 550), 0.5);
  near(transmission(layers.slice().reverse(), 45, 550), 1);
});

test('spectral color maps neutral white, black and half-intensity gray to sRGB', () => {
  assert.deepEqual(color([], 0), [255, 255, 255]);
  assert.deepEqual(color([], 90), [0, 0, 0]);
  assert.deepEqual(color([], 45), [188, 188, 188]);
});

test('different retardances generate visibly distinct colors', () => {
  const a = color([{axis: 45, opd: 900}], 90);
  const b = color([{axis: 45, opd: 1150}], 90);
  assert.ok(a.every(channel => Number.isInteger(channel) && channel >= 0 && channel <= 255));
  assert.ok(Math.hypot(...a.map((value, i) => value - b[i])) > 100);
});
