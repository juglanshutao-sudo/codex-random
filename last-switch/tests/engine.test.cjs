const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const enginePath = path.join(__dirname, '..', 'engine.js');
const RailEngine = require(enginePath);

function train(to, at = 0, from = 'west') {
  return { id: 'T01', from, to, at };
}

function createTrain(to, at, from) {
  return RailEngine.create({ trains: [train(to, at, from)] });
}

test('the same public API runs as a classic browser script and a CommonJS module', () => {
  assert.equal(typeof RailEngine.create, 'function');
  const window = {};
  vm.runInNewContext(fs.readFileSync(enginePath, 'utf8'), { window });
  assert.equal(typeof window.RailEngine.create, 'function');
  const state = window.RailEngine.create(window.RailEngine.shifts[0]);
  window.RailEngine.step(state, 1000);
  assert.equal(state.done, true);
});

test('a train waits for its scheduled second, then enters the correct first edge', () => {
  const state = createTrain('C', 3, 'dock');
  const [t] = state.trains;
  assert.deepEqual(state.switches, { s1: 0, s2: 0, s3: 0 });
  assert.equal(t.status, 'queued');
  RailEngine.step(state, 2.99);
  assert.equal(t.status, 'queued');
  RailEngine.step(state, 0.01);
  assert.equal(t.status, 'moving');
  assert.deepEqual([t.edgeFrom, t.edgeTo, t.progress], ['dock', 's3', 0]);
  RailEngine.step(state, 4);
  assert.equal(t.progress, 0.5);
});

test('switch positions commit at the exact crossing, independently for each junction', () => {
  const state = createTrain('D');
  const [t] = state.trains;
  RailEngine.step(state, 7.99);
  assert.equal(t.edgeTo, 's1');
  assert.equal(RailEngine.toggle(state, 's1'), true);
  RailEngine.step(state, 0.01);
  assert.deepEqual([t.edgeFrom, t.edgeTo, t.progress], ['s1', 's3', 0]);
  RailEngine.toggle(state, 's1');
  RailEngine.toggle(state, 's3');
  RailEngine.step(state, 7);
  assert.deepEqual([t.edgeFrom, t.edgeTo, t.progress], ['s3', 'D', 0]);
  RailEngine.toggle(state, 's3');
  RailEngine.step(state, 6);
  assert.deepEqual([t.actual, t.status, t.progress, state.time, state.done],
                   ['D', 'arrived', 1, 21, true]);
});

test('one large step processes queued trains and every edge through their actual terminals', () => {
  const state = RailEngine.create({ trains: [
    { ...train('D'), id: 'T1' },
    { ...train('C', 12, 'dock'), id: 'T2' }
  ] });
  RailEngine.step(state, 800);
  assert.equal(state.done, true);
  assert.equal(state.time, 26);
  assert.deepEqual(state.trains.map(t => [t.actual, t.status]), [['A', 'missed'], ['C', 'arrived']]);
  RailEngine.step(state, 15);
  assert.equal(state.time, 26);
});

test('a frame-by-frame replay matches a coarse replay at every input and final arrival', () => {
  const timetable = RailEngine.shifts[0];
  const large = RailEngine.create(timetable);
  const small = RailEngine.create(timetable);
  for (const [dt, id] of [[8, 's2'], [7, 's1'], [11.5, 's3'], [14.75, 's2'], [100, null]]) {
    RailEngine.step(large, dt);
    for (let frame = 0; frame < Math.round(dt * 60); frame++) RailEngine.step(small, 1 / 60);
    assert.deepEqual(small, large);
    if (id) {
      RailEngine.toggle(small, id);
      RailEngine.toggle(large, id);
    }
  }
  assert.ok(large.done);
});

test('starting again restores queued trains, time and switches without changing the timetable', () => {
  const timetable = RailEngine.shifts[1];
  const initial = structuredClone(timetable);
  const first = RailEngine.create(timetable);
  const second = RailEngine.create(timetable);
  RailEngine.toggle(first, 's1');
  RailEngine.step(first, 1000);
  assert.equal(second.time, 0);
  assert.equal(second.done, false);
  assert.equal(second.switches.s1, 0);
  assert.ok(second.trains.every(t => t.status === 'queued' && t.actual === null));
  assert.deepEqual(timetable, initial);
  assert.equal(RailEngine.toggle(second, 'constructor'), false);
  assert.equal(RailEngine.toggle(second, 'x'), false);
});

// Independent timetable dispatcher. Set each required switch midway between consecutive
// crossing times, then let the simulation move every train through that crossing.
function dispatch(shift) {
  const state = RailEngine.create(shift);
  const events = new Map();
  function crossing(at, id, setting) {
    if (!events.has(at)) events.set(at, {});
    const requirements = events.get(at);
    if (Object.hasOwn(requirements, id)) {
      assert.equal(requirements[id], setting, 'incompatible simultaneous switch demands');
    }
    requirements[id] = setting;
  }
  for (const t of shift.trains) {
    assert.ok(['west', 'dock'].includes(t.from));
    assert.ok(['A', 'B', 'C', 'D'].includes(t.to));
    const lower = t.to === 'C' || t.to === 'D';
    if (t.from === 'west') {
      crossing(t.at + 8, 's1', Number(lower));
      crossing(t.at + 15, lower ? 's3' : 's2', Number(t.to === 'B' || t.to === 'D'));
    } else {
      assert.ok(lower);
      crossing(t.at + 8, 's3', Number(t.to === 'D'));
    }
  }
  for (const [at, requirements] of [...events].sort(([a], [b]) => a - b)) {
    RailEngine.step(state, (at - state.time) / 2);
    for (const [id, setting] of Object.entries(requirements)) {
      if (state.switches[id] !== setting) RailEngine.toggle(state, id);
    }
    RailEngine.step(state, at - state.time);
  }
  RailEngine.step(state, 100);
  assert.equal(state.done, true);
  assert.ok(state.trains.every(t => t.status === 'arrived' && t.to === t.actual), shift.code);
}

test('the three authored shifts increase workload and a dispatcher can route every train', () => {
  assert.equal(RailEngine.shifts.length, 4);
  const authored = RailEngine.shifts.slice(0, 3);
  assert.deepEqual(authored.map(s => s.trains.length), [6, 8, 10]);
  for (const shift of authored) {
    assert.equal(new Set(shift.trains.map(t => t.id)).size, shift.trains.length);
    dispatch(shift);
  }
  for (const [from, to, seconds] of [
    ['west', 's1', 8], ['dock', 's3', 8], ['s1', 's2', 7], ['s1', 's3', 7],
    ['s2', 'A', 6], ['s2', 'B', 6], ['s3', 'C', 6], ['s3', 'D', 6]
  ]) assert.equal(RailEngine.duration(from, to), seconds);
});

test('the local calendar date selects a reproducible daily timetable with playable routes', () => {
  const early = RailEngine.dailyShift(new Date(2028, 1, 29, 0, 1));
  const late = RailEngine.dailyShift(new Date(2028, 1, 29, 23, 59));
  assert.deepEqual(early, late);
  assert.equal(early.code, '2028-02-29');
  const today = new Date();
  assert.deepEqual(RailEngine.shifts[3], RailEngine.dailyShift(today));
  const schedules = new Set();
  for (let index = 0; index < 366; index++) {
    const daily = RailEngine.dailyShift(new Date(2028, 0, index + 1));
    schedules.add(JSON.stringify(daily.trains));
    dispatch(daily);
  }
  assert.equal(schedules.size, 366);
});
