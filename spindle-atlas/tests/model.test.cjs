const test = require('node:test');
const assert = require('node:assert/strict');
const { positionAfter, cellAt, replacePose, sequence, wrap } = require('../src/model.js');

test('a twelve-cell strip encodes forward, backward, double-cycle and frozen motion', () => {
  const fixtures = [
    [1, [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]],
    [11, [0, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1]],
    [2, [0, 2, 4, 6, 8, 10, 0, 2, 4, 6, 8, 10]],
    [12, [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]],
  ];
  for (const [stride, expected] of fixtures) {
    assert.deepEqual(sequence(stride), expected);
  }
});

test('the viewing slit holds the last cell until the next passage at 60 rpm', () => {
  const fixtures = [[0, 10], [82, 10], [84, 11], [165, 11], [167, 0], [1000, 10]];
  for (const [elapsedMs, expected] of fixtures) {
    assert.equal(cellAt(positionAfter(9.5, elapsedMs, 60)), expected);
  }
});

test('halving the speed doubles the time between slit passages', () => {
  const fixtures = [[84, 2], [166, 2], [167, 3], [500, 5], [1000, 8], [2000, 2]];
  for (const [elapsedMs, expected] of fixtures) {
    assert.equal(cellAt(positionAfter(1.5, elapsedMs, 30)), expected);
  }
});

test('cell and pose indices wrap across either end of the strip', () => {
  for (const [index, expected] of [[-25, 11], [-12, 0], [-1, 11], [0, 0], [13, 1]]) {
    assert.equal(wrap(index), expected);
  }
});

test('replacing one pose returns an independent strip and wraps the cell and pose', () => {
  const original = Object.freeze([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]);
  const edited = replacePose(original, -1, 14);
  assert.notEqual(edited, original);
  assert.deepEqual(edited, [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 2]);
  assert.equal(original[11], 11);
  const editedAgain = replacePose(edited, 12, -1);
  assert.deepEqual(editedAgain, [11, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 2]);
  assert.equal(edited[0], 0);
});

test('playback and dragging select the sector when its leading slit passes the top', () => {
  // The resting position is the middle of a sector. Its two slits are at ±15°.
  for (const [degrees, ms, expected] of [[14.4,40,0],[16.2,45,1],[-14.4,-40,0],[-16.2,-45,11]]) {
    assert.equal(cellAt(degrees / 30), expected);
    assert.equal(cellAt(positionAfter(0, ms, 60)), expected);
  }
});
