const test = require('node:test');
const assert = require('node:assert/strict');
const { frame, solve } = require('./engine.js');

function track(nodes, trains, maxTicks = 8) {
  return { id: 'test', nodes, trains, maxTicks };
}

function train(id, origin, to = 'A', at = 0) {
  return { id, origin, to, at };
}

const fork = {
  o: { next: ['j'] },
  j: { next: ['a', 'b'], switch: 'S1', initial: 0 },
  a: { terminal: 'A' },
  b: { terminal: 'B' }
};

test('applies commands at frame start, persists settings, and replays without mutation', () => {
  const level = track(fork, [train('K1', 'o', 'B'), train('K2', 'o', 'B', 2)]);
  const commands = { 1: { S1: 1 } };
  const original = JSON.stringify([level, commands]);
  assert.equal(frame(level, commands, 0).trains[1].status, 'waiting');
  const one = frame(level, commands, 1);
  assert.equal(one.switches.S1, 1);
  assert.equal(one.trains[0].from, 'o');
  assert.equal(one.trains[0].node, 'j');
  const two = frame(level, commands, 2);
  assert.equal(two.trains[0].deliveredAt, 2);
  assert.equal(two.trains[1].status, 'moving');
  assert.equal(two.trains[1].from, two.trains[1].node);
  assert.equal(frame(level, commands, 4).delivered, 2);
  assert.equal(frame(level, commands, 4).status, 'won');
  assert.deepEqual(frame(level, commands, 10), frame(level, commands, 4));
  assert.deepEqual(frame(level, commands, 1), one);
  assert.equal(JSON.stringify([level, commands]), original);
});

test('rejects a wrong platform and freezes the failed frame', () => {
  const level = track(fork, [train('K1', 'o', 'B')]);
  const result = frame(level, {}, 8);
  assert.equal(result.tick, 2);
  assert.equal(result.status, 'failed');
  assert.equal(result.trains[0].status, 'failed');
  assert.match(result.reason, /站台/);
});

test('detects convergence, including simultaneous terminal arrivals', () => {
  for (const goal of [{ next: ['a'] }, { terminal: 'A' }]) {
    const level = track({ x: { next: ['g'] }, y: { next: ['g'] }, g: goal, a: fork.a },
      [train('X', 'x'), train('Y', 'y')]);
    const result = frame(level, {}, 1);
    assert.equal(result.status, 'failed');
    assert.deepEqual(result.trains.map(t => t.status), ['failed', 'failed']);
    assert.equal(result.delivered, 0);
    assert.equal(solve(level), null);
  }
});

test('detects trains crossing the same edge in opposite directions', () => {
  const level = track({ x: { next: ['y'] }, y: { next: ['x'] } },
    [train('X', 'x'), train('Y', 'y')]);
  const result = frame(level, {}, 1);
  assert.equal(result.status, 'failed');
  assert.match(result.reason, /对向|对开|迎面/);
});

test('detects conflicts with new departures including departures at frame zero', () => {
  let level = track(fork, [train('K1', 'o'), train('K2', 'o')]);
  assert.equal(frame(level, {}, 0).status, 'failed');
  level = track(fork, [train('K1', 'o'), train('K2', 'j', 'A', 1)]);
  const result = frame(level, {}, 1);
  assert.equal(result.status, 'failed');
  assert.equal(result.trains.filter(t => t.status === 'failed').length, 2);
});

test('allows following through a vacated node and consecutive terminal arrivals', () => {
  const level = track(fork, [train('K1', 'o'), train('K2', 'o', 'A', 1)]);
  const result = frame(level, {}, 3);
  assert.equal(result.status, 'won');
  assert.deepEqual(result.trains.map(t => t.deliveredAt), [2, 3]);
});

test('allows arrivals on the final tick and fails when time runs out', () => {
  assert.equal(frame(track(fork, [train('K1', 'o')], 2), {}, 8).status, 'won');
  const short = track(fork, [train('K1', 'o')], 1);
  const result = frame(short, {}, 8);
  assert.equal(result.tick, 1);
  assert.equal(result.status, 'failed');
  assert.equal(solve(short), null);
});

test('solver chooses settings on the tick a train leaves a switch', () => {
  const level = track(fork, [train('K1', 'o', 'B'), train('K2', 'o', 'A', 1)]);
  const commands = solve(level);
  assert.deepEqual(commands, { 1: { S1: 1 }, 2: { S1: 0 } });
  assert.equal(frame(level, commands, 8).status, 'won');
});

test('solver explores alternate routes to avoid a merge collision', () => {
  const level = track({
    j: { switch: 'S1', next: ['m', 'd'] }, o: { next: ['m'] },
    d: { next: ['m'] }, m: { next: ['a'] }, a: fork.a
  }, [train('X', 'j'), train('Y', 'o')]);
  const commands = solve(level);
  assert.deepEqual(commands, { 0: { S1: 1 } });
  assert.equal(frame(level, commands, 8).status, 'won');
});

test('independent junctions can both require a change in one tick', () => {
  const level = track({
    left: { switch: 'S1', initial: 1, next: ['a', 'b'] },
    right: { switch: 'S2', initial: 0, next: ['a', 'b'] },
    a: fork.a, b: fork.b
  }, [train('X', 'left'), train('Y', 'right', 'B')]);
  const commands = solve(level);
  assert.deepEqual(commands, { 0: { S1: 0, S2: 1 } });
  assert.equal(frame(level, commands, 1).status, 'won');
});

test('every published timetable can be replayed to a win', () => {
  const levels = require('./levels.js');
  assert.ok(levels.length > 0);
  for (const level of levels) {
    const commands = solve(level);
    assert.ok(commands, level.name);
    const result = frame(level, commands, level.maxTicks);
    assert.equal(result.status, 'won', level.name);
    assert.equal(result.delivered, level.trains.length, level.name);
  }
});
