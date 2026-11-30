'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { songs, pitches } = require('../src/music.js');
const { create } = require('../src/cases.js');

function memoryStorage() {
  const data = new Map();
  return {
    data,
    getItem(key) { return data.get(key) ?? null; },
    setItem(key, value) { data.set(key, value); },
  };
}

function differences(score, target) {
  const contains = (notes, [step, pitch]) => notes.some(([s, p]) => s === step && p === pitch);
  return {
    missing: target.notes.filter(note => !contains(score.notes, note)),
    extra: score.notes.filter(note => !contains(target.notes, note)),
  };
}

test('three commissions restore the original music exactly using distinct kinds of repairs', () => {
  const storage = memoryStorage();
  const model = create(songs, storage);
  const original = JSON.stringify(songs);
  assert.equal(model.activeId, 'eaves');
  assert.deepEqual(model.entries.map(entry => entry.id), songs.map(song => song.id));
  const counts = [[2, 0], [0, 2], [2, 1]];
  for (const [index, entry] of model.entries.entries()) {
    model.select(entry.id);
    assert.equal(model.current, entry);
    assert.deepEqual(model.target, songs.find(song => song.id === entry.presetId));
    assert.equal(model.completed(), false);
    assert.equal(model.isComplete, false);
    const { missing, extra } = differences(model.score, model.target);
    assert.deepEqual([missing.length, extra.length], counts[index]);
    assert.deepEqual(model.check(), { solved: false, missing: missing.length, extra: extra.length });
    if (index === 2) assert.ok(missing.some(([step]) => step === extra[0][0]));
    for (const [step, pitch] of [...missing, ...extra]) {
      assert.equal(Math.floor(step / 8), entry.bar);
      assert.equal(model.toggle(step, pitch), true);
    }
    assert.deepEqual(model.score, model.target);
    assert.deepEqual(model.check(), { solved: true, missing: 0, extra: 0 });
    assert.equal(model.completed(), true);
    assert.equal(model.isComplete, true);
    assert.equal(model.hint().step, null);
  }
  assert.equal(JSON.stringify(songs), original);
  assert.ok(model.entries.every(entry => create(songs, storage).completed(entry.id)));
});

test('only integer grid cells inside the damaged bar can change; reference and snapshots are immutable', () => {
  const model = create(songs, memoryStorage());
  model.select('bird-post');
  const entry = model.current;
  const start = entry.bar * 8;
  const snapshot = model.score;
  for (const [step, pitch] of [[start - 1, 7], [start + 8, 7], [start, 15], [start, -1], [start, '5'], [start + .5, 3]]) {
    assert.equal(model.toggle(step, pitch), false);
  }
  assert.equal(model.canUndo, false);
  assert.throws(() => { model.target.notes[0][0] = 13; }, TypeError);
  assert.throws(() => { snapshot.notes.length = 0; }, TypeError);
  assert.equal(model.select('__proto__'), false);
  assert.equal(model.activeId, entry.id);
  model.toggle(start, 0);
  assert.notDeepEqual(snapshot.notes, model.score.notes);
});

test('history follows its own case across switches and new edits discard its redo branch', () => {
  const model = create(songs, memoryStorage());
  const first = model.score;
  const [a, b] = differences(first, model.target).missing;
  model.toggle(...a);
  const afterOne = model.score;
  model.toggle(...b);
  model.check();
  model.undo();
  assert.deepEqual(model.score, afterOne);
  assert.deepEqual(model.check(), { solved: false, missing: 1, extra: 0 });
  assert.equal(model.completed(), true);
  model.select('bird-post');
  assert.equal(model.canUndo, false);
  model.select('eaves');
  assert.equal(model.canRedo, true);
  assert.equal(model.redo(), true);
  assert.equal(model.isComplete, true);
  model.undo();
  model.toggle(...a);
  assert.equal(model.redo(), false);
  assert.deepEqual(model.score, first);
  model.reset();
  assert.equal(model.canUndo, false);
  assert.equal(model.completed(), false);
});

test('visual clues become precise and lead to an exact repair even after an unintended edit', () => {
  const model = create(songs, memoryStorage());
  for (const entry of model.entries) {
    model.select(entry.id);
    model.toggle(entry.bar * 8, 13);
    let repairs = 0;
    while (!model.isComplete) {
      const broad = model.hint();
      const beat = model.hint();
      const precise = model.hint();
      assert.equal(broad.pitch, undefined);
      assert.notEqual(broad.text, beat.text);
      assert.notEqual(beat.text, precise.text);
      assert.equal(Math.floor(precise.step / 8), entry.bar);
      assert.ok(precise.text.includes(pitches[precise.pitch]));
      const hasHole = model.score.notes.some(([s, p]) => s === precise.step && p === precise.pitch);
      assert.match(precise.text, hasHole ? /填/ : /打孔/);
      assert.equal(model.toggle(precise.step, precise.pitch), true);
      assert.ok(++repairs <= 4);
    }
    assert.deepEqual(model.score, model.target);
  }
});

test('reload resumes each case and studio selection independently of the existing user library', () => {
  const storage = memoryStorage();
  storage.setItem('paper-chime.library.v1', 'private score data');
  const model = create(songs, storage);
  const firstStart = model.score;
  model.toggle(...differences(firstStart, model.target).missing[0]);
  const firstEdit = model.score;
  model.select('bird-post');
  const secondStart = model.score;
  model.toggle(...differences(secondStart, model.target).extra[0]);
  const secondEdit = model.score;
  const resumed = create(songs, storage);
  assert.equal(resumed.activeId, 'bird-post');
  assert.deepEqual(resumed.score, secondEdit);
  resumed.leave();
  const studio = create(songs, storage);
  assert.equal(studio.activeId, null);
  assert.equal(studio.current, null);
  assert.equal(studio.score, null);
  assert.equal(studio.target, null);
  assert.equal(studio.toggle(0, 0), false);
  assert.deepEqual(studio.check(), { solved: false, missing: 0, extra: 0 });
  studio.select('eaves');
  assert.deepEqual(studio.score, firstEdit);
  studio.reset('bird-post');
  assert.deepEqual(studio.score, firstEdit);
  studio.select('bird-post');
  assert.deepEqual(studio.score, secondStart);
  assert.equal(storage.getItem('paper-chime.library.v1'), 'private score data');
});

test('broken storage or malformed saves recover the initial damage and keep edits available', () => {
  const storage = memoryStorage();
  const model = create(songs, storage);
  const initial = model.score;
  model.toggle(2, 7);
  model.select('bird-post');
  const keys = [...storage.data.keys()];
  for (const value of [
    'broken', 'true', '[]', '{"changes":[2],"completed":"yes"}',
    ...[[-1], [120], [2, 2], [2.5], ['2'], Array(121).fill(3)].map(changes =>
      JSON.stringify({ changes, completed: true })),
  ]) {
    for (const key of keys) storage.setItem(key, value);
    const recovered = create(songs, storage);
    assert.deepEqual(recovered.score, initial);
    assert.equal(recovered.completed(), false);
  }
  const denied = create(songs, {
    getItem() { throw new Error('denied'); },
    setItem() { throw new Error('quota exceeded'); },
  });
  assert.deepEqual(denied.score, initial);
  assert.equal(denied.toggle(2, 7), true);
  assert.equal(denied.check().missing, 1);
});

test('concurrent windows preserve distinct repairs to the same case and reconcile duplicate edits', () => {
  const storage = memoryStorage();
  const first = create(songs, storage);
  const second = create(songs, storage);
  const third = create(songs, storage);
  const [a, b] = differences(first.score, first.target).missing;
  first.toggle(...a);
  second.toggle(...b);
  assert.deepEqual(second.score, second.target);
  second.check();
  third.toggle(...a);
  assert.deepEqual(third.score, third.target);
  assert.equal(third.completed(), true);
  first.undo();
  assert.equal(first.isComplete, true);
  assert.equal(create(songs, storage).completed(), true);
});
