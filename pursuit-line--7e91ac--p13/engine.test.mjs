import test from 'node:test';
import assert from 'node:assert/strict';
import { start, step, replay, encode, clock, riders, rivalLap, laps } from './engine.mjs';
import { clubRide, ride } from './tools/rides.mjs';
test('time trial ends on third crossing, includes separated wheels', () => {
  const s = ride(clubRide),
    last = s.splits.at(-1);
  assert.equal(s.ending, 'win');
  assert.equal(s.lap, laps);
  assert.equal(s.third, last.finishers.map((f) => f.time).sort((a, b) => a - b)[2]);
  assert(s.third > last.finishers[0].time);
  assert.equal(clock(s.third), '4:10.894');
  assert.equal(
    s.rival,
    Array.from({ length: laps }, (_, i) => rivalLap('club', i + 1)).reduce((a, b) => a + b),
  );
});
test('third wheel can lose despite first wheel beating rival', () => {
  const prior = replay(encode(ride(clubRide)), 15);
  const a = clubRide(prior);
  const probe = step(prior, a);
  const rival = probe.head + 1 - rivalLap(prior.course, 16);
  const finish = step({ ...prior, rival }, a);
  assert(finish.head < finish.rival);
  assert(finish.third > finish.rival);
  assert.equal(finish.ending, 'loss');
});
test('energy and position respond to both commands; input unchanged', () => {
  const begin = start();
  const s = step(begin, { pace: 'tempo', rotate: false });
  assert.deepEqual(
    s.energy.map((e, i) => riders[i].stock - e),
    [10, 5, 4, 4],
  );
  assert.equal(begin.lap, 0);
  const change = step(s, { pace: 'tempo', rotate: true });
  assert.deepEqual(change.order, [1, 2, 3, 0]);
  const fast = step(s, { pace: 'drive', rotate: false });
  assert(fast.head < change.head);
  assert(fast.energy[0] < change.energy[0]);
});
test('retirement, no phantom third, finite replay and distinct loss', () => {
  const no = ride(() => ({ pace: 'drive', rotate: false }));
  assert.equal(no.ending, 'dnf');
  assert.equal(no.lap, 9);
  assert.equal(no.third, null);
  assert.equal(no.order.length, 2);
  assert.deepEqual(no.drops, [
    { id: 0, lap: 6 },
    { id: 1, lap: 9 },
  ]);
  assert.throws(() => step(no, { pace: 'float', rotate: false }));
  assert.equal(ride(() => ({ pace: 'float', rotate: false })).ending, 'loss');
});
test('every recorded checkpoint reproduces; invalid input fails', () => {
  const s = ride(clubRide),
    record = JSON.parse(JSON.stringify(encode(s)));
  assert.deepEqual(replay(record), s);
  for (let i = 0; i <= 16; i++) assert.deepEqual(replay(record, i).splits, s.splits.slice(0, i));
  for (const a of [
    { pace: '__proto__', rotate: false },
    { pace: 'tempo', rotate: true },
    { pace: 'tempo', rotate: '0' },
  ])
    assert.throws(() => step(start(), a));
  assert.throws(() => replay({ ...record, actions: [...record.actions, record.actions[0]] }));
  assert.throws(() => replay(record, 17));
  assert.throws(() => start('unknown'));
});
test('same decisions face a different final opponent', () => {
  assert.equal(ride(clubRide, 'final').ending, 'loss');
});

test('stored replays reject coerced, absent and malformed choices, even on prefix reads', () => {
  const r = encode(ride(clubRide));
  for (const course of [['club'], undefined, 'other'])
    assert.throws(() => replay({ ...r, course }, 0));
  const wrong = structuredClone(r);
  wrong.actions.at(-1).pace = ['drive'];
  assert.throws(() => replay(wrong, 0));
  assert.throws(() => replay(wrong));
  assert.equal(replay(r).rival, 253780);
});
test('last-lap sacrifice saves a transition and can decide final by 10 ms', () => {
  let s = start('final');
  while (s.lap < 15) s = step(s, { pace: 'tempo', rotate: s.lap > 0 && s.lap % 4 === 0 });
  const swap = step(s, { pace: 'tempo', rotate: true });
  const peel = step(s, { pace: 'tempo', rotate: false, release: true });
  assert.equal(swap.gap, 220);
  assert.equal(peel.gap, -10);
  assert.equal(peel.ending, 'win');
  assert.deepEqual(peel.drops, [{ id: 3, lap: 16, reason: 'tactical' }]);
  assert.equal(peel.order.length, 3);
  assert.equal(encode(peel).version, 2);
  assert.deepEqual(replay(encode(peel)), peel);
  assert.throws(() => replay({ ...encode(peel), version: 1 }));
  assert.throws(() => step(start(), { pace: 'tempo', rotate: false, release: true }));
  assert.throws(() => step(s, { pace: 'tempo', rotate: true, release: true }));
});
test('after surrendering the fourth rider, another drop ends the race', () => {
  let s = step(start(), { pace: 'drive', rotate: false });
  s = step(s, { pace: 'drive', rotate: false, release: true });
  assert.throws(() => step(s, { pace: 'tempo', rotate: false, release: true }));
  while (!s.ending) s = step(s, { pace: 'drive', rotate: false });
  assert.equal(s.ending, 'dnf');
  assert.equal(s.third, null);
});
