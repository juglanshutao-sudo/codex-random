const { test } = require('node:test');
const assert = require('node:assert/strict');
const { existsSync } = require('node:fs');
const path = require('node:path');

const file = path.join(__dirname, 'engine.js');
const rail = existsSync(file) ? require(file) : {};
const straight = { A: 0, B: 0, C: 0 };

function shift(...trains) {
  return { id: 0, start: 1438, title: '测试班次', settings: { ...straight }, trains };
}

function train(id, from, to, at, due) {
  return { id, from, to, at, due };
}

function applyHint(level, state) {
  const suggestion = rail.hint(level, state);
  assert.ok(suggestion, `No continuation for shift ${level.id} at minute ${state.tick}`);
  assert.ok(suggestion.message.length);
  for (const key of Object.keys(straight)) {
    assert.ok([0, 1].includes(suggestion.mask[key]));
    if (state.switches[key] !== suggestion.mask[key]) state = rail.toggle(level, state, key);
  }
  return rail.step(level, state);
}

test('browser and CommonJS expose the same simulator', () => {
  assert.equal(typeof rail.initial, 'function');
  assert.equal(globalThis.NightRail, rail);
});

test('every track edge is drawable horizontally or at 45 degrees toward the east', () => {
  assert.ok(rail.nodes);
  for (const [key, node] of Object.entries(rail.nodes)) {
    assert.ok(node.x >= 60 && node.x <= 675 && node.y >= 45 && node.y <= 235);
    assert.ok(node.name.length);
    const expected = ['A', 'B', 'C'].includes(key) ? 2 : ['N', 'M', 'S'].includes(key) ? 0 : 1;
    assert.equal(node.next.length, expected);
    for (const next of node.next) {
      const target = rail.nodes[next];
      assert.ok(target.x > node.x);
      assert.ok(target.y === node.y || Math.abs(target.y - node.y) === target.x - node.x);
    }
  }
});

test('positions show a train at its source on its scheduled minute and move one block per step', () => {
  const level = shift(train('K1', 'W', 'N', 0, 3), train('K2', 'Y', 'S', 1, 4));
  const start = rail.initial(level);
  assert.equal(start.status, 'ready');
  assert.equal(start.tick, 0);
  assert.deepEqual(start.positions, { K1: 'W' });
  const next = rail.step(level, start);
  assert.equal(next.tick, 1);
  assert.equal(next.status, 'running');
  assert.deepEqual(next.positions, { K1: 'A', K2: 'Y' });
  assert.deepEqual(rail.step(level, next).positions, { K1: 'B', K2: 'D' });
});

test('a following train can enter a block vacated in the same minute', () => {
  const level = shift(train('K1', 'W', 'N', 0, 3), train('K2', 'W', 'N', 1, 4));
  let state = rail.initial(level);
  for (let i = 0; i < 3; i++) state = rail.step(level, state);
  assert.equal(state.status, 'running');
  assert.deepEqual(state.positions, { K2: 'B' });
  assert.deepEqual(state.delivered, ['K1']);
  state = rail.step(level, state);
  assert.equal(state.status, 'won');
  assert.deepEqual(state.delivered, ['K1', 'K2']);
  assert.deepEqual(state.positions, {});
  assert.equal(rail.hint(level, state), null);
  assert.deepEqual(rail.toggle(level, state, 'B'), state);
  assert.deepEqual(rail.step(level, state), state);
});

test('failing to reach the station on the deadline stops the shift', () => {
  const level = shift(train('K1', 'W', 'M', 0, 3));
  let state = rail.initial(level);
  state = rail.toggle(level, state, 'B');
  state = rail.step(level, rail.step(level, rail.step(level, state)));
  assert.equal(state.tick, 3);
  assert.equal(state.positions.K1, 'J');
  assert.equal(state.status, 'lost');
  assert.match(state.message, /K1/);
  assert.equal(rail.hint(level, state), null);
  assert.deepEqual(rail.step(level, state), state);
});

test('entering a wrong terminal reports the train and station and stops the shift', () => {
  const level = shift(train('K1', 'W', 'S', 0, 6));
  let state = rail.initial(level);
  for (let i = 0; i < 3; i++) state = rail.step(level, state);
  assert.equal(state.status, 'lost');
  assert.match(state.message, /K1/);
  assert.match(state.message, /北岭/);
  assert.deepEqual(state.delivered, []);
});

test('two trains entering the same block lose even when neither train is late', () => {
  const level = shift(train('K1', 'W', 'M', 0, 6), train('K2', 'Y', 'S', 1, 6));
  let state = rail.toggle(level, rail.initial(level), 'A');
  state = rail.step(level, rail.step(level, state));
  assert.equal(state.status, 'lost');
  assert.deepEqual(state.positions, { K1: 'D', K2: 'D' });
  assert.match(state.message, /K1/);
  assert.match(state.message, /K2/);
});

test('hint anticipates the shared middle block and only changes an occupied turnout', () => {
  const level = shift(train('K1', 'W', 'M', 0, 5), train('K2', 'Y', 'M', 0, 4));
  let state = rail.initial(level);
  assert.deepEqual(rail.hint(level, state).mask, straight);
  state = rail.step(level, state);
  assert.deepEqual(rail.hint(level, state).mask, { A: 1, B: 0, C: 0 });
  const stranded = rail.step(level, state);
  assert.equal(stranded.status, 'running');
  assert.equal(rail.hint(level, stranded), null);
  state = applyHint(level, state);
  assert.deepEqual(rail.hint(level, state).mask, { A: 1, B: 0, C: 1 });
});

test('hints, turnouts and clock advancement preserve the caller’s state and schedule', () => {
  const level = shift(train('K1', 'W', 'M', 0, 4));
  const start = rail.initial(level);
  const frozenLevel = structuredClone(level);
  const frozenStart = structuredClone(start);
  const changed = rail.toggle(level, start, 'B');
  assert.deepEqual(changed.switches, { A: 0, B: 1, C: 0 });
  assert.deepEqual(rail.toggle(level, start, 'D'), start);
  rail.hint(level, start);
  rail.step(level, changed);
  assert.deepEqual(start, frozenStart);
  assert.deepEqual(level, frozenLevel);
});

test('clock wraps midnight and zero pads hours and minutes', () => {
  assert.equal(rail.time(1439), '23:59');
  assert.equal(rail.time(1440), '00:00');
  assert.equal(rail.time(1447), '00:07');
});

test('each published shift has a distinct timetable and can be replayed entirely by its hints', () => {
  assert.ok(rail.levels && rail.levels.length >= 5);
  assert.ok(Object.keys(rail.initial(rail.levels[0]).positions).length > 0);
  const ids = new Set();
  const schedules = new Set();
  for (const level of rail.levels) {
    assert.ok(!ids.has(level.id));
    ids.add(level.id);
    const schedule = level.trains.map(({ from, to, at, due }) => [from, to, at, due].join('/')).join(',');
    assert.ok(!schedules.has(schedule));
    schedules.add(schedule);
    const idsByTrain = level.trains.map(t => t.id);
    assert.equal(new Set(idsByTrain).size, idsByTrain.length);
    let state = rail.initial(level);
    const cutoff = Math.max(...level.trains.map(t => t.due));
    while (state.status !== 'won' && state.tick < cutoff) {
      state = applyHint(level, state);
      assert.notEqual(state.status, 'lost', state.message);
    }
    assert.equal(state.status, 'won');
    assert.deepEqual(state.delivered.slice().sort(), idsByTrain.slice().sort());
    assert.deepEqual(state.positions, {});
  }
});

test('simultaneous departures from the same entry already conflict on minute zero', () => {
  const level = shift(train('K1', 'W', 'N', 0, 3), train('K2', 'W', 'M', 0, 4));
  const state = rail.initial(level);
  assert.equal(state.status, 'lost');
  assert.match(state.message, /K1/);
  assert.match(state.message, /K2/);
  assert.equal(rail.hint(level, state), null);
});

test('every published shift requires at least one turnout change during service', () => {
  for (const level of rail.levels) {
    for (let mask = 0; mask < 8; mask++) {
      let state = rail.initial(level);
      state.switches = { A: mask & 1, B: (mask >> 1) & 1, C: (mask >> 2) & 1 };
      while (state.status === 'ready' || state.status === 'running') state = rail.step(level, state);
      assert.equal(state.status, 'lost', 'static dispatch solved shift ' + level.id);
    }
  }
});

test('shift two records K36 at 北岭 when K92 misses its deadline in the same minute', () => {
  const level = rail.levels[1];
  let state = rail.initial(level);
  for (const action of '.A.A.C.') {
    state = action === '.' ? rail.step(level, state) : rail.toggle(level, state, action);
  }
  assert.equal(rail.time(level.start + state.tick), '22:58');
  assert.equal(state.status, 'lost');
  assert.match(state.message, /K92/);
  assert.deepEqual(state.delivered, ['K36']);
  assert.deepEqual(state.positions, { K92: 'J', K48: 'D', K70: 'W' });
});

test('a terminal collision keeps both trains visible and credits an arrival on a separate track', () => {
  const level = shift(
    train('K1', 'J', 'M', 0, 1), train('K2', 'M', 'M', 1, 1), train('K3', 'C', 'S', 0, 1)
  );
  const state = rail.step(level, rail.initial(level));
  assert.equal(state.status, 'lost');
  assert.match(state.message, /K1.*K2/);
  assert.deepEqual(state.delivered, ['K3']);
  assert.deepEqual(state.positions, { K1: 'M', K2: 'M' });
});
