const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { CAPS, LEVELS, applyMove, legalMoves, isWon, solve } = require('../engine.js');

const move = (track, type, count) => ({ track, type, count });
const encode = state => [state.head, ...state.tracks].map(cars => cars.join('')).join('/');

// A small independent breadth-first search checks the exact distance for short
// fixtures. A slash separates each line, with the headshunt first.
function referenceDistance(state, order, maxDepth) {
  let layer = [encode(state)];
  const seen = new Set(layer);
  for (let depth = 0; depth <= maxDepth; depth++) {
    const next = [];
    for (const key of layer) {
      const lines = key.split('/');
      if (!lines[0] && lines[1].startsWith(order.join(''))) return depth;
      if (depth === maxDepth) continue;
      for (let track = 1; track <= 3; track++) {
        const joined = lines[0] + lines[track];
        // Slide the switch boundary along this one connected line.
        for (let boundary = 0; boundary <= Math.min(3, joined.length); boundary++) {
          if (joined.length - boundary > [5, 3, 3][track - 1]) continue;
          const changed = [...lines];
          changed[0] = joined.slice(0, boundary);
          changed[track] = joined.slice(boundary);
          const neighbor = changed.join('/');
          if (seen.has(neighbor)) continue;
          seen.add(neighbor);
          next.push(neighbor);
        }
      }
    }
    layer = next;
  }
  return null;
}

function play(state, moves) {
  for (const action of moves) {
    const next = applyMove(state, action);
    assert.ok(next, 'invalid solution move ' + JSON.stringify(action) + ' at ' + encode(state));
    state = next;
  }
  return state;
}

test('pulls a block in order, pushes a suffix and preserves the original state', () => {
  const original = { head: [8], tracks: [[2, 5, 1], [4, 7, 3], [6]] };
  const pulled = applyMove(original, move(0, 'pull', 2));
  assert.equal(encode(pulled), '825/1/473/6');
  assert.equal(encode(original), '8/251/473/6');
  const pushed = applyMove(pulled, move(2, 'push', 2));
  assert.equal(encode(pushed), '8/1/473/256');
  const restored = play(pushed, [move(2, 'pull', 2), move(0, 'push', 2)]);
  assert.deepEqual(restored, original);
});

test('offers all legal moves and rejects overflows, empty transfers and bad arguments', () => {
  assert.deepEqual(CAPS, [5, 3, 3]);
  const state = { head: [1, 2], tracks: [[3, 4, 5], [6, 7, 8], []] };
  const codes = legalMoves(state).map(m => [m.track, m.type, m.count].join('/')).sort();
  assert.deepEqual(codes, ['0/pull/1', '0/push/1', '0/push/2', '1/pull/1', '2/push/1', '2/push/2']);
  for (const action of [
    move(0, 'pull', 2), move(1, 'push', 1), move(2, 'pull', 1),
    move(2, 'push', 3), move(0, 'push', 0), move(3, 'pull', 1),
    move(0, 'pull', 1.5), move(0, 'switch', 1),
  ]) assert.equal(applyMove(state, action), null);
  const fullA = { head: [8], tracks: [[1, 2, 3, 4, 5], [6], [7]] };
  assert.equal(applyMove(fullA, move(0, 'push', 1)), null);
});

test('dispatch requires an empty headshunt and the ordered switch-end prefix on A', () => {
  const goal = [4, 2, 5];
  const state = { head: [], tracks: [[4, 2, 5, 8], [3, 7], [1, 6]] };
  assert.equal(isWon(state, goal), true);
  assert.deepEqual(solve(state, goal), []);
  assert.equal(isWon({ head: [1], tracks: [[4, 2, 5, 8], [3, 7], [6]] }, goal), false);
  assert.equal(isWon({ head: [], tracks: [[8, 4, 2, 5], [3, 7], [1, 6]] }, goal), false);
  assert.equal(isWon({ head: [], tracks: [[5, 2, 4, 8], [3, 7], [1, 6]] }, goal), false);
  assert.equal(solve(state, [1, 2, 3, 4, 5, 6]), null);
});

test('finds a shortest route from an independent fixture, including midway through a transfer', () => {
  const start = { head: [], tracks: [[7, 8], [3, 1, 5], [2, 4, 6]] };
  const order = [2, 3, 1];
  const midgame = applyMove(start, move(0, 'pull', 1));
  for (const state of [start, midgame]) {
    const distance = referenceDistance(state, order, 7);
    assert.ok(distance > 0, 'fixture requires between one and seven moves');
    const route = solve(state, order);
    assert.equal(route.length, distance);
    assert.deepEqual(solve(state, order), route);
    assert.ok(isWon(play(state, route), order));
  }
});

test('unavailable cars and impossible orders return no solution', () => {
  const state = { head: [], tracks: [[1, 2, 3], [4, 5], [6, 7]] };
  for (const order of [[8], [1, 2, 3, 4, 5, 6], [1, 1], []]) {
    assert.equal(solve(state, order), null);
    assert.equal(isWon(state, order), false);
  }
});

test('each timetable has eight cars, a reachable par and increasing challenge', t => {
  assert.ok(LEVELS.length >= 6);
  assert.equal(new Set(LEVELS.map(level => level.id)).size, LEVELS.length);
  assert.equal(new Set(LEVELS.map(level => level.code)).size, LEVELS.length);
  let previousPar = 0;
  for (const level of LEVELS) {
    const { state, order, par } = level;
    assert.ok(level.id && level.name && level.code && level.difficulty);
    assert.deepEqual([state.head, ...state.tracks].flat().sort(), [1, 2, 3, 4, 5, 6, 7, 8]);
    assert.ok(state.head.length <= 3 && state.tracks.every((track, i) => track.length <= CAPS[i]));
    assert.ok(order.length >= 3 && order.length <= 5 && new Set(order).size === order.length);
    const before = encode(state);
    const mark = performance.now();
    const moves = solve(state, order);
    const elapsed = performance.now() - mark;
    t.diagnostic(level.code + ': ' + moves?.length + ' moves in ' + Math.round(elapsed) + ' ms');
    assert.ok(elapsed < 10000, level.code + ' exceeds ten seconds');
    assert.equal(encode(state), before);
    assert.equal(moves.length, par, level.code);
    assert.ok(isWon(play(state, moves), order), level.code);
    assert.ok(par >= previousPar);
    previousPar = par;
  }
  const first = LEVELS[0];
  assert.ok(first.par >= 2 && first.par <= 8);
  assert.equal(referenceDistance(first.state, first.order, first.par), first.par);
  assert.ok(LEVELS.at(-1).par > first.par);
});

test('classic worker returns a playable plan with the requesting message ID', () => {
  const base = path.resolve(__dirname, '..');
  let listener;
  let answer;
  const context = vm.createContext({
    addEventListener(event, handler) { if (event === 'message') listener = handler; },
    postMessage(message) { answer = structuredClone(message); },
    importScripts(...scripts) { for (const file of scripts) run(file); },
  });
  context.self = context;
  function run(file) {
    vm.runInContext(fs.readFileSync(path.resolve(base, file), 'utf8'), context, { filename: file });
  }
  run('solver-worker.js');
  const level = LEVELS[0];
  (listener || context.onmessage)({ data: { id: 38, state: level.state, order: level.order } });
  assert.equal(answer.id, 38);
  assert.equal(answer.moves.length, level.par);
  assert.ok(isWon(play(level.state, answer.moves), level.order));
});
