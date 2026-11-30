const test = require('node:test');
const assert = require('node:assert/strict');
const Weave = require('../weave.js');
const Repair = require('../repair-engine.js');
const {create} = require('../repair-state.js');

function memoryStorage() {
  const entries = new Map();
  return {
    entries,
    getItem: key => entries.get(key) ?? null,
    setItem: (key, value) => entries.set(key, value),
  };
}

test('repair starts on the first case and rejects unrelated edits', () => {
  const state = create(null);
  const first = Repair.missions[0];
  assert.equal(state.mode, 'repair');
  assert.equal(state.mission.id, first.id);
  assert.deepEqual(state.draft, first.broken);
  assert.equal(state.storageOK, false);
  for (const mutate of [
    draft => { draft.name = '改名'; },
    draft => { draft.warpColors[0] = '#010101'; },
    draft => { draft.weftOrder.reverse(); draft.weftOrder[0] = 1 - first.broken.weftOrder[0]; },
    draft => { draft.tieup[0][0] = !draft.tieup[0][0]; },
  ]) {
    const next = state.draft;
    mutate(next);
    assert.equal(state.edit(next), false);
  }
  assert.equal(state.edit({}), false);
  assert.equal(state.select('unknown'), false);
  assert.equal(state.canUndo, false);
  state.mission.broken.threading.fill(3);
  assert.deepEqual(state.draft, first.broken);
});

test('each case has independent progress, undo, reset, and permanent completion', () => {
  const storage = memoryStorage();
  const state = create(storage);
  const [a, b] = Repair.missions;
  assert.ok(state.edit(a.target));
  assert.deepEqual(state.completed, [a.id]);
  assert.ok(state.select(b.id));
  assert.equal(state.canUndo, false);
  state.edit(b.target);
  state.select(a.id);
  assert.deepEqual(state.draft, a.target);
  assert.ok(state.reset());
  assert.deepEqual(state.draft, a.broken);
  assert.ok(state.undo());
  assert.deepEqual(state.draft, a.target);
  state.redo();
  assert.deepEqual(state.completed, [a.id, b.id]);
  state.setMode('free');
  const reopened = create(storage);
  assert.equal(reopened.mode, 'free');
  assert.deepEqual(reopened.draft, a.broken);
  reopened.select(b.id);
  assert.equal(reopened.mode, 'repair');
  assert.deepEqual(reopened.draft, b.target);
  assert.deepEqual(reopened.completed, [a.id, b.id]);
});

test('a non-identical shaft permutation that produces the target cloth earns completion', () => {
  const state = create(null);
  state.select(state.daily.id);
  const goal = state.mission.target;
  const solution = Weave.cloneDraft(goal);
  solution.threading = goal.threading.map(shaft => (shaft + 1) % 4);
  solution.tieup = goal.tieup.map(row => row.map((_, shaft) => row[(shaft + 3) % 4]));
  assert.notDeepEqual(solution.threading, goal.threading);
  assert.equal(Repair.score(solution, goal).matches, 64);
  assert.ok(state.edit(solution));
  assert.ok(state.completed.includes(state.daily.id));
});

test('free play leaves the challenge untouched and each history is bounded', () => {
  const state = create(null);
  const original = state.draft;
  state.setMode('free');
  assert.equal(state.edit(state.mission.target), false);
  assert.equal(state.undo(), false);
  assert.equal(state.reset(), false);
  assert.equal(state.setMode('unknown'), false);
  state.setMode('repair');
  for (let i = 0; i < 70; i++) {
    const next = state.draft;
    next.threading[0] = (next.threading[0] + 1) % 4;
    assert.ok(state.edit(next));
  }
  let undos = 0;
  while (state.undo()) undos++;
  assert.equal(undos, 64);
  assert.equal(state.draft.threading[0], (original.threading[0] + 6) % 4);
  state.edit(state.mission.target);
  assert.equal(state.canRedo, false);
});

test('date rollover replaces daily progress and limits daily completion storage', t => {
  const storage = memoryStorage();
  const start = new Date(2026, 4, 1, 12);
  t.mock.timers.enable({apis: ['Date'], now: start});
  const state = create(storage);
  state.select(state.daily.id);
  const firstDaily = state.daily.id;
  for (let i = 0; i < 38; i++) {
    t.mock.timers.setTime(new Date(2026, 4, i + 1, 12).getTime());
    assert.equal(state.mission.id, state.daily.id);
    assert.deepEqual(state.draft, state.mission.broken);
    state.edit(state.mission.target);
  }
  assert.equal(state.completed.length, 31);
  assert.ok(!state.completed.includes(firstDaily));
  assert.ok(storage.entries.size < 36);
  const reopened = create(storage);
  assert.deepEqual(reopened.completed, state.completed);
  assert.deepEqual(reopened.draft, state.mission.target);
});

test('invalid persisted records fall back safely and a rejected write keeps the edited puzzle', () => {
  const storage = memoryStorage();
  const state = create(storage);
  state.select(Repair.missions[1].id);
  state.edit(Repair.missions[1].target);
  for (const key of storage.entries.keys()) storage.entries.set(key, '{bad');
  const reset = create(storage);
  assert.equal(reset.mission.id, Repair.missions[0].id);
  assert.deepEqual(reset.draft, Repair.missions[0].broken);
  assert.deepEqual(reset.completed, []);
  storage.setItem = () => { throw new Error('blocked'); };
  assert.ok(reset.edit(reset.mission.target));
  assert.equal(reset.storageOK, false);
  assert.equal(reset.completed.length, 1);
  assert.ok(reset.undo());
});
