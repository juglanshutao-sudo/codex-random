const assert = require('node:assert/strict');
const { test } = require('node:test');

const engine = require('../engine.js');
const start = engine.createGame;

function area(polygon) {
  let twiceArea = 0;
  for (const [index, a] of polygon.entries()) {
    const b = polygon[(index + 1) % polygon.length];
    twiceArea += a.x * b.y - b.x * a.y;
  }
  return Math.abs(twiceArea) / 2;
}

function pose(piece) {
  return [piece.x, piece.y, piece.angle, piece.locked];
}

test('each collection is a deterministic tiling with exactly one fitted base', () => {
  for (const [level, count] of [7, 9, 12].entries()) {
    const game = start(level);
    assert.deepEqual(game, start(level));
    assert.equal(game.pieces.length, count);
    assert.equal(new Set(game.pieces.map(piece => piece.id)).size, count);
    assert.equal(engine.fittedCount(game), 1);
    const base = game.pieces.find(piece => piece.locked);
    assert.equal(base.center.y, Math.max(...game.pieces.map(piece => piece.center.y)));
    assert.deepEqual(pose(base), [base.target.x, base.target.y, 0, true]);
    let tileArea = 0;
    const edgeCounts = new Map();
    for (const piece of game.pieces) {
      tileArea += area(piece.polygon);
      assert.ok(area(piece.polygon) > 9000);
      for (const [i, a] of piece.polygon.entries()) {
        const b = piece.polygon[(i + 1) % piece.polygon.length];
        const boundary = (a.x === b.x && [0, 640].includes(a.x)) ||
          (a.y === b.y && [0, 800].includes(a.y));
        if (boundary) continue;
        const key = JSON.stringify([a, b]);
        edgeCounts.set(key, (edgeCounts.get(key) || 0) + 1);
      }
    }
    for (const [key, count] of edgeCounts) {
      const [a, b] = JSON.parse(key);
      assert.equal(count, 1);
      assert.equal(edgeCounts.get(JSON.stringify([b, a])), 1, 'the neighboring sherd owns the same fracture');
    }
    assert.ok(Math.abs(tileArea - 640 * 800) < 0.001);
  }
});

test('snapping needs the correct slot and orientation and leaves the fitted piece fixed', () => {
  const game = start(0);
  const piece = game.pieces.find(piece => !piece.locked);
  engine.rotate(game, piece.id, -piece.angle / 15);
  assert.equal(engine.trySnap(game, piece.id), false);
  engine.move(game, piece.id, piece.target.x + 9, piece.target.y - 7);
  engine.rotate(game, piece.id);
  assert.equal(engine.trySnap(game, piece.id), false);
  engine.rotate(game, piece.id, -1);
  assert.equal(engine.trySnap(game, piece.id), true);
  assert.deepEqual(pose(piece), [piece.target.x, piece.target.y, 0, true]);
  assert.equal(engine.trySnap(game, piece.id), false);
  assert.equal(engine.move(game, piece.id, 25, 25), false);
  assert.equal(engine.rotate(game, piece.id), false);
  assert.equal(engine.fittedCount(game), 2);
});

test('a loose sherd stays reachable and can be returned to its original pose', () => {
  const game = start(1);
  const piece = game.pieces.find(piece => !piece.locked);
  const original = pose(piece);
  engine.move(game, piece.id, -9000, 10000);
  assert.ok(piece.x > 0 && piece.y < 620);
  assert.equal(engine.move(game, piece.id, NaN, 10), false);
  assert.equal(engine.rotate(game, piece.id, 0.25), false);
  engine.rotate(game, piece.id, 24);
  assert.equal(piece.angle, original[2]);
  assert.equal(engine.resetPiece(game, piece.id), true);
  assert.deepEqual(pose(piece), original);
});

test('a saved game restores loose and fitted sherds without trusting damaged entries', () => {
  const game = start(2);
  const [first, second] = game.pieces;
  engine.move(game, first.id, 340.5, 280.25);
  engine.rotate(game, first.id);
  engine.rotate(game, second.id, -second.angle / 15);
  engine.move(game, second.id, second.target.x, second.target.y);
  engine.trySnap(game, second.id);
  const save = engine.serialize(game);
  assert.deepEqual(start(2, JSON.stringify(save)), game);
  const fresh = start(2);
  const poisoned = save.pieces.find(piece => piece.id === first.id);
  poisoned.x = 1e90;
  const restored = start(2, save);
  assert.deepEqual(pose(restored.pieces[0]), pose(fresh.pieces[0]));
  assert.deepEqual(pose(restored.pieces[1]), pose(second));
  assert.deepEqual(start(1, save), start(1));
  assert.deepEqual(start(2, '{bad'), fresh);
});
