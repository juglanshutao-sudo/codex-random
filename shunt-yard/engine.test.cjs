const test = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const engineFile = path.join(__dirname, 'engine.js');
const engine = require(engineFile);

test('the same offline engine is available to a classic browser script and CommonJS', () => {
  assert.equal(typeof engine.hint, 'function');
  const page = {};
  vm.runInNewContext(readFileSync(engineFile, 'utf8'), page);
  assert.equal(typeof page.YardEngine.hint, 'function');
  assert.deepEqual(Array.from(page.YardEngine.capacities), [5, 3, 3]);
});

test('legal moves respect full tracks and the three-car shunting limit', () => {
  const state = [[1, 2, 3, 4, 5], [], [6, 7, 8]];
  const choices = engine.moves(state).map(({from, to, count}) => [from, to, count].join('')).sort();
  assert.deepEqual(choices, ['011', '012', '013', '211', '212', '213']);
});

test('a cut preserves coupler order and can be reversed without changing the input', () => {
  const state = [[1, 2, 3, 4], [5], [6, 7, 8]];
  const next = engine.apply(state, {from: 0, to: 1, count: 2});
  assert.deepEqual(next, [[3, 4], [1, 2, 5], [6, 7, 8]]);
  assert.deepEqual(state, [[1, 2, 3, 4], [5], [6, 7, 8]]);
  assert.deepEqual(engine.apply(next, {from: 1, to: 0, count: 2}), state);
});

test('an impossible move returns null', () => {
  const state = [[1, 2, 3, 4], [5], [6, 7, 8]];
  for (const [from, to, count] of [[0, 2, 1], [1, 0, 2], [0, 0, 1], [0, 1, 0],
    [0, 1, -1], [0, 1, 4], [0, 1, 1.5], [0, 3, 1], [-1, 0, 1]]) {
    assert.equal(engine.apply(state, {from, to, count}), null);
  }
});

test('winning requires exactly the five requested cars in order on track one', () => {
  const target = [2, 5, 3, 1, 4];
  const solved = [[2, 5, 3, 1, 4], [6], [8, 7]];
  assert.equal(engine.won(solved, target), true);
  assert.equal(engine.hint(solved, target), null);
  assert.equal(engine.won([[5, 2, 3, 1, 4], [6], [8, 7]], target), false);
  assert.equal(engine.won([[5, 3, 1, 4], [2, 6], [8, 7]], target), false);
  assert.equal(engine.won(solved, [2, 5, 3, 1]), false);
});

test('the hint handles arbitrary labels, an inaccessible target, and a malformed saved state', () => {
  const state = [[1, 7], [6, 3, 5], [8, 4, 2]];
  assert.deepEqual(engine.hint(state, [6, 3, 5, 1, 7]), {from: 1, to: 0, count: 3});
  assert.equal(engine.hint(state, [1, 2, 3, 4, 5]), null);
  assert.equal(engine.hint([[1, 7], [6, 3, 5], [8, 4, 1]], [6, 3, 5, 1, 7]), null);
  assert.equal(engine.hint(state, [6, 6, 5, 1, 7]), null);
});

// A forward search with actual car identities independently checks the reverse hint table.
function shortestDistance(initial, target) {
  let frontier = [initial];
  const seen = new Set([JSON.stringify(initial)]);
  for (let depth = 0; frontier.length; depth++) {
    const nextLayer = [];
    for (const state of frontier) {
      if (engine.won(state, target)) return depth;
      for (const move of engine.moves(state)) {
        const next = engine.apply(state, move);
        const key = JSON.stringify(next);
        if (seen.has(key)) continue;
        seen.add(key);
        nextLayer.push(next);
      }
    }
    frontier = nextLayer;
  }
  return Infinity;
}

test('every curated level is solvable in its advertised optimum by following hints', () => {
  assert.ok(engine.levels.length >= 5);
  assert.equal(new Set(engine.levels.map(level => level.id)).size, engine.levels.length);
  for (const level of engine.levels) {
    assert.deepEqual(level.initial.flat().sort((a, b) => a - b), [1, 2, 3, 4, 5, 6, 7, 8]);
    assert.equal(shortestDistance(level.initial, level.target), level.optimum, level.title);
    let state = level.initial;
    for (let i = 0; i < level.optimum; i++) {
      const move = engine.hint(state, level.target);
      assert.ok(move, level.title);
      state = engine.apply(state, move);
      assert.ok(state, level.title);
    }
    assert.equal(engine.won(state, level.target), true, level.title);
  }
});

test('hints still give a shortest path after taking legal detours', () => {
  const {initial, target} = engine.levels[0];
  let state = initial;
  let seed = 17;
  for (let i = 0; i < 101; i++) {
    seed = (seed * 16807) % 2147483647;
    const choices = engine.moves(state);
    state = engine.apply(state, choices[seed % choices.length]);
  }
  const distance = shortestDistance(state, target);
  assert.ok(distance > 0);
  for (let i = 0; i < distance; i++) state = engine.apply(state, engine.hint(state, target));
  assert.equal(engine.won(state, target), true);
});

test('the daily timetable generates a reproducible, varied four-to-seven-move puzzle', () => {
  const starts = new Set();
  const targets = new Set();
  for (const date of ['2026-11-30', '2026-12-01', '2026-12-02', '2026-12-03', '2026-12-04']) {
    const run = engine.getDaily(date);
    assert.equal(run.id, 'daily-' + date);
    assert.equal(run.title, '每日班次');
    assert.deepEqual(engine.getDaily(date), run);
    assert.deepEqual(run.initial.flat().sort((a, b) => a - b), [1, 2, 3, 4, 5, 6, 7, 8]);
    assert.ok(run.optimum >= 4 && run.optimum <= 7);
    assert.equal(shortestDistance(run.initial, run.target), run.optimum);
    let state = run.initial;
    for (let i = 0; i < run.optimum; i++) state = engine.apply(state, engine.hint(state, run.target));
    assert.ok(engine.won(state, run.target));
    starts.add(JSON.stringify(run.initial));
    targets.add(JSON.stringify(run.target));
  }
  assert.ok(starts.size > 1 && targets.size > 1);
});

test('issuing and redeeming a freight order preserves its layout and proven optimum', () => {
  assert.equal(typeof engine.issue, 'function');
  assert.equal(typeof engine.redeem, 'function');
  const tracks = [[2, 5, 3], [1, 4, 8], [6, 7]];
  const target = [2, 1, 4, 5, 3];
  const code = 'SY1-253.148.67-21453';
  const order = engine.issue(tracks, target);
  assert.deepEqual(order, {id: 'custom-' + code, title: '自编货单', code,
    initial: tracks, target, optimum: 3});
  assert.deepEqual(engine.redeem('  ' + code.toLowerCase() + '\n'), order);
  for (const level of engine.levels) {
    const issued = engine.issue(level.initial, level.target);
    assert.equal(issued.optimum, level.optimum);
    assert.deepEqual(engine.redeem(issued.code), issued);
  }
});

test('issuance keeps user arrays and separately redeemed orders independent', () => {
  assert.equal(typeof engine.issue, 'function');
  const tracks = [[2, 5, 3], [1, 4, 8], [6, 7]];
  const target = [2, 1, 4, 5, 3];
  const order = engine.issue(tracks, target);
  const copy = engine.redeem(order.code);
  for (const track of order.initial) track.reverse();
  order.target.reverse();
  assert.deepEqual(tracks, [[2, 5, 3], [1, 4, 8], [6, 7]]);
  assert.deepEqual(target, [2, 1, 4, 5, 3]);
  assert.deepEqual(copy.initial, tracks);
  assert.deepEqual(copy.target, target);
});

test('an empty siding survives the share code in either position', () => {
  assert.equal(typeof engine.redeem, 'function');
  for (const code of ['SY1-12345..678-21345', 'SY1-12345.678.-21345']) {
    const level = engine.redeem(code);
    assert.equal(level.code, code);
    assert.equal(level.optimum, shortestDistance(level.initial, level.target));
    assert.equal(engine.issue(level.initial, level.target).code, code);
  }
});

test('invalid, already solved, and unreachable orders cannot be issued or redeemed', () => {
  assert.equal(typeof engine.redeem, 'function');
  const tracks = [[2, 5, 3], [1, 4, 8], [6, 7]];
  const target = [2, 1, 4, 5, 3];
  for (const [layout, goal] of [
    [null, target], [tracks, null], [[...tracks, []], target],
    [[[2, 5, 3], [1, 4, 8, 6], [7]], target], [[[2, 5, 3], [1, 4, 8], [6, 6]], target],
    [[[2, 5, 3], [1, 4, 8], [6, , 7]], target], [tracks, [2, , 4, 5, 3]],
    [tracks, [2, 4, 4, 5, 3]], [tracks, [2, 1, 4, 3, 5]],
    [[[2, 1, 4, 5, 3], [6, 7], [8]], target]
  ]) assert.equal(engine.issue(layout, goal), null);
  for (const code of [null, 4, '', 'SY2-253.148.67-21453', 'note SY1-253.148.67-21453',
    'SY1-253.148.67-21453!', 'SY1-253.148.67-21345', 'SY1-21453.67.8-21453',
    'SY1-253.148.67-21452', 'SY1-253.148.66-21453', 'SY1-253.148.69-21453',
    'SY1-253.1486.7-21453', 'SY1-253. 148.67-21453', 'SY1-253.148-21453']) {
    assert.equal(engine.redeem(code), null, String(code));
  }
});
