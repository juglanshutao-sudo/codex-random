const test = require('node:test');
const assert = require('node:assert/strict');
const levels = require('../levels.js');
const Optics = require('../engine.js');

const isRotatable = tile => (tile.type === 'mirror' || tile.type === 'splitter') && !tile.fixed;
const keyOf = tile => Optics.key(tile.x, tile.y);

function verifyMinimum(level, minimum) {
  const movable = level.tiles.filter(isRotatable);
  for (let combination = 0; combination < 2 ** movable.length; combination += 1) {
    const turns = {};
    let moves = 0;
    for (const [index, tile] of movable.entries()) {
      if (combination & (1 << index)) {
        turns[keyOf(tile)] = 1 - tile.turn;
        moves += 1;
      }
    }
    if (moves < minimum) {
      assert.equal(Optics.trace(level, turns).solved, false, `${level.id} has a ${moves}-move shortcut`);
    }
  }
}

test('the eight dispatches use distinct cells, valid optics, and Chinese copy', () => {
  assert.equal(levels.length, 8);
  for (const [index, level] of levels.entries()) {
    assert.equal(level.id, String(index + 1).padStart(2, '0'));
    assert.match(level.title, /\p{Script=Han}/u);
    assert.match(level.brief, /\p{Script=Han}/u);
    assert.deepEqual([level.w, level.h], [8, 6]);
    assert.equal(Optics.validate(level), null, level.id);
    const sources = level.tiles.filter(tile => tile.type === 'source');
    assert.ok(sources.every(tile => [1, 2, 4].includes(tile.color)), level.id);
  }
});

test('the campaign includes splitting, mixed delivery colors, fixed mirrors, and walls', () => {
  const tiles = levels.flatMap(level => level.tiles);
  assert.ok(tiles.some(tile => tile.type === 'splitter'));
  assert.ok(tiles.some(tile => tile.type === 'receiver' && [3, 5, 6, 7].includes(tile.color)));
  assert.ok(tiles.some(tile => tile.type === 'mirror' && tile.fixed));
  assert.ok(tiles.some(tile => tile.type === 'wall'));
});

test('every dispatch starts unsolved and can be completed by rotating its movable optics', () => {
  const costs = [];
  for (const level of levels) {
    assert.equal(Optics.trace(level).solved, false, `${level.id} starts solved`);
    const solution = Optics.solve(level);
    assert.ok(Array.isArray(solution), `${level.id} has no possible delivery`);
    assert.equal(new Set(solution).size, solution.length, `${level.id} repeats a rotation`);
    const turns = {};
    for (const key of solution) {
      const tile = level.tiles.find(candidate => keyOf(candidate) === key);
      assert.ok(tile && isRotatable(tile), `${level.id} cannot rotate ${key}`);
      turns[key] = 1 - tile.turn;
    }
    assert.equal(Optics.trace(level, turns).solved, true, `${level.id} fails replay`);
    verifyMinimum(level, solution.length);
    costs.push(solution.length);
  }
  assert.deepEqual(costs, [1, 2, 3, 3, 4, 5, 6, 8]);
});

test('the ring road can deliver red along either of two shortest routes', () => {
  const ringRoad = levels.find(level => level.id === '07');
  const sharedTurns = { '1,2': 0, '6,5': 1, '6,2': 1, '6,0': 0 };
  const routes = [
    { row: 0, turns: { '2,0': 0, '5,0': 1 } },
    { row: 4, turns: { '2,2': 1, '2,4': 1 } },
  ];
  for (const route of routes) {
    const board = Optics.trace(ringRoad, { ...sharedTurns, ...route.turns });
    assert.equal(board.solved, true);
    assert.ok(board.segments.some(edge => (edge.color & 1) && edge.x1 === 3 &&
      edge.x2 === 4 && edge.y1 === route.row && edge.y2 === route.row));
  }
});
