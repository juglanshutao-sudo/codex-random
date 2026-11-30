'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { create, serialize } = require('../src/library.js');

const presets = [
  { id: 'first', title: '秋雨', description: '屋檐下。', bpm: 92, steps: 32, notes: [[2, 4]] },
  { id: 'second', title: '冬夜', description: '', bpm: 70, steps: 64, notes: [[40, 1]] },
];

function memoryStorage() {
  const data = new Map();
  return {
    data,
    getItem(key) { return data.get(key) ?? null; },
    setItem(key, value) { data.set(key, String(value)); },
  };
}

test('changing a preset creates a distinct editable copy with session history', () => {
  const storage = memoryStorage();
  const library = create(presets, storage);
  assert.equal(library.selectedId, 'first');
  assert.deepEqual(library.list(), []);
  assert.equal(library.toggle(3, 5), true);
  const copy = library.selectedId;
  assert.notEqual(copy, 'first');
  assert.equal(library.score.title, '秋雨');
  assert.deepEqual(library.score.notes, [[2, 4], [3, 5]]);
  assert.deepEqual(presets[0].notes, [[2, 4]]);
  assert.equal(library.undo(), true);
  assert.equal(library.selectedId, copy);
  assert.deepEqual(library.score.notes, [[2, 4]]);
  library.select('first');
  assert.equal(library.canRedo, false);
  library.select(copy);
  assert.equal(library.canRedo, true);
  library.redo();
  const restored = create(presets, storage);
  assert.equal(restored.selectedId, copy);
  assert.deepEqual(restored.score.notes, [[2, 4], [3, 5]]);
  restored.select('second');
  assert.equal(create(presets, storage).selectedId, 'second');
});

test('new strips persist separately and deleting the active strip restores the first preset', () => {
  const storage = memoryStorage();
  const library = create(presets, storage);
  const first = library.newScore();
  assert.deepEqual(library.score, {
    id: first, title: '未题名纸带', description: '', bpm: 92, steps: 32, notes: [],
  });
  library.rename('  一片云  ');
  const second = library.newScore('蓝色');
  library.setTempo(120);
  library.toggle(31, 14);
  assert.deepEqual(library.list().map(score => score.title), ['蓝色', '一片云']);
  assert.equal(library.remove('first'), false);
  assert.equal(library.remove(first), true);
  assert.equal(library.selectedId, second);
  const restored = create(presets, storage);
  assert.deepEqual(restored.score.notes, [[31, 14]]);
  assert.equal(restored.score.bpm, 120);
  assert.equal(restored.remove(second), true);
  assert.equal(restored.selectedId, 'first');
  assert.deepEqual(create(presets, storage).list(), []);
});

test('undoing a paper-length change restores trimmed punches; editing drops the redo branch', () => {
  const library = create(presets, memoryStorage());
  library.select('second');
  library.setLength(32);
  assert.deepEqual(library.score.notes, []);
  library.undo();
  assert.equal(library.score.steps, 64);
  assert.deepEqual(library.score.notes, [[40, 1]]);
  library.redo();
  assert.equal(library.score.steps, 32);
  library.undo();
  library.toggle(40, 1);
  assert.equal(library.canRedo, false);
  assert.deepEqual(library.score.notes, []);
  library.undo();
  assert.deepEqual(library.score.notes, [[40, 1]]);
});

test('invalid and unchanged edits leave presets untouched and valid tempos are bounded', () => {
  const library = create(presets, memoryStorage());
  for (const [step, pitch] of [[32,0], [-1,0], [0,15], [0,-1], [0.5,2]]) {
    assert.equal(library.toggle(step, pitch), false);
  }
  assert.equal(library.setTempo(NaN), false);
  assert.equal(library.setTempo(92), false);
  assert.equal(library.rename(' '), false);
  assert.equal(library.setLength(48), false);
  assert.equal(library.setLength(32), false);
  assert.equal(library.select('missing'), false);
  assert.equal(library.canUndo, false);
  assert.deepEqual(library.list(), []);
  library.setTempo(240);
  assert.equal(library.score.bpm, 180);
  library.setTempo(12);
  assert.equal(library.score.bpm, 40);
});

test('malformed saves recover and corrupt cells cannot overwrite built-ins or duplicate punches', () => {
  const storage = memoryStorage();
  const userId = create(presets, storage).newScore('归档');
  const [key, original] = [...storage.data.entries()][0];
  storage.setItem(key, '{broken');
  const recovered = create(presets, storage);
  assert.equal(recovered.selectedId, 'first');
  recovered.toggle(4, 1);
  assert.equal(create(presets, storage).list().length, 1);
  const data = JSON.parse(original);
  data.scores[0].notes = [[5,4], [1,0], [5,4], [32,1], [0,-1], null];
  data.scores.push({ ...data.scores[0], id: 'first', title: '覆盖' }, null);
  data.selectedId = 'vanished';
  storage.setItem(key, JSON.stringify(data));
  const fresh = create(presets, storage);
  assert.equal(fresh.score.title, '秋雨');
  assert.equal(fresh.list().length, 1);
  fresh.select(userId);
  assert.deepEqual(fresh.score.notes, [[1,0], [5,4]]);
  fresh.toggle(5,4);
  assert.deepEqual(fresh.score.notes, [[1,0]]);
});

test('an unavailable storage leaves editing usable and a later write retries unsaved changes', () => {
  const storage = memoryStorage();
  let denied = true;
  const flaky = {
    getItem(key) {
      if (denied) throw new Error('Access denied');
      return storage.getItem(key);
    },
    setItem(key, value) {
      if (denied) throw new Error('Quota');
      storage.setItem(key, value);
    },
  };
  const library = create(presets, flaky);
  assert.equal(library.storageOK, false);
  const id = library.newScore('离线');
  library.toggle(8, 2);
  assert.deepEqual(library.score.notes, [[8, 2]]);
  denied = false;
  library.select('second');
  assert.equal(library.storageOK, true);
  const restored = create(presets, storage);
  assert.equal(restored.selectedId, 'second');
  restored.select(id);
  assert.deepEqual(restored.score.notes, [[8,2]]);
});

test('separate open libraries preserve changes to distinct scores', () => {
  const storage = memoryStorage();
  const one = create(presets, storage);
  const two = create(presets, storage);
  const a = one.newScore('甲');
  const b = two.newScore('乙');
  one.toggle(12,3);
  two.toggle(10,2);
  const restored = create(presets, storage);
  assert.equal(restored.list().length, 2);
  restored.select(a);
  assert.deepEqual(restored.score.notes, [[12,3]]);
  restored.select(b);
  assert.deepEqual(restored.score.notes, [[10,2]]);
});

test('a single-score file carries only musical data and imports as an independent, saved strip', () => {
  const storage = memoryStorage();
  const library = create(presets, storage);
  const text = serialize(library.score);
  assert.deepEqual(JSON.parse(text), {
    format: 'paper-chime', version: 1, title: '秋雨', steps: 32, bpm: 92, notes: [[2, 4]],
  });
  const firstCopy = library.importScore(text);
  const secondCopy = library.importScore(text);
  assert.notEqual(firstCopy, secondCopy);
  assert.notEqual(firstCopy, 'first');
  assert.equal(library.selectedId, secondCopy);
  assert.equal(library.canUndo, false);
  const restored = create(presets, storage);
  assert.equal(restored.selectedId, secondCopy);
  assert.equal(serialize(restored.score), text);
  restored.toggle(2, 4);
  restored.select(firstCopy);
  assert.deepEqual(restored.score.notes, [[2, 4]]);
});

test('rejecting malformed or oversized files preserves the library, selection, history and saved bytes', () => {
  const storage = memoryStorage();
  const library = create(presets, storage);
  library.toggle(3, 4);
  library.undo();
  const before = library.score;
  const saved = [...storage.data];
  const valid = { format: 'paper-chime', version: 1, title: '雨', steps: 32, bpm: 92, notes: [] };
  const invalid = [
    null, '{', 'null', '[]', ' '.repeat(128 * 1024) + JSON.stringify(valid),
    JSON.stringify({ ...valid, padding: '雨'.repeat(48 * 1024) }),
    ...[
      {format: 'wrong'}, {version: 2}, {title: ''}, {title: '   '}, {title: '字'.repeat(81)},
      {steps: 16}, {steps: '32'}, {bpm: 39}, {bpm: 181}, {bpm: 96.5}, {bpm: '92'},
      {notes: null}, {notes: [[0]]}, {notes: [[0, 1, 2]]}, {notes: [[32, 0]]},
      {notes: [[0, 15]]}, {notes: [[-1, 0]]}, {notes: [[2.5, 0]]}, {notes: [[2, '0']]},
      {notes: [[0, 2], [0, 2]]}, {notes: Array(481).fill([0, 0])},
    ].map(changes => JSON.stringify({ ...valid, ...changes })),
  ];
  for (const file of invalid) {
    assert.throws(() => library.importScore(file), error =>
      error instanceof Error && /[\u4e00-\u9fff]/.test(error.message));
    assert.strictEqual(library.score, before);
    assert.deepEqual(library.list(), [before]);
    assert.equal(library.canRedo, true);
    assert.deepEqual([...storage.data], saved);
  }
});

test('all 960 legal cells of a 64-step strip survive import and export', () => {
  const library = create(presets, memoryStorage());
  const notes = Array.from({ length: 960 }, (_, i) => [Math.floor(i / 15), i % 15]);
  const file = JSON.stringify({
    format: 'paper-chime', version: 1, title: '🎵'.repeat(80), steps: 64, bpm: 180, notes,
  });
  library.importScore(file);
  assert.deepEqual(JSON.parse(serialize(library.score)).notes, notes);
});

test('two tabs editing the same strip keep the remote version and select a distinct local copy', () => {
  const storage = memoryStorage();
  const one = create(presets, storage);
  const original = one.newScore('共写');
  const two = create(presets, storage);
  one.toggle(1, 1);
  two.toggle(2, 2);
  const copy = two.selectedId;
  assert.notEqual(copy, original);
  assert.match(two.score.title, /冲突副本/);
  assert.deepEqual(two.score.notes, [[2, 2]]);
  two.select(original);
  assert.equal(two.canUndo, false);
  assert.deepEqual(two.score.notes, [[1, 1]]);
  const fresh = create(presets, storage);
  assert.equal(fresh.list().length, 2);
  fresh.select(copy);
  assert.deepEqual(fresh.score.notes, [[2, 2]]);
});

test('editing a remotely deleted strip preserves the local work under a fresh ID', () => {
  const storage = memoryStorage();
  const one = create(presets, storage);
  const original = one.newScore('星');
  const two = create(presets, storage);
  one.remove(original);
  two.toggle(2, 4);
  assert.notEqual(two.selectedId, original);
  assert.match(two.score.title, /冲突副本/);
  const restored = create(presets, storage);
  assert.equal(restored.list().length, 1);
  assert.deepEqual(restored.score.notes, [[2, 4]]);
  assert.equal(restored.select(original), false);
});

test('a stale deletion leaves another tab’s updated strip available', () => {
  const storage = memoryStorage();
  const one = create(presets, storage);
  const original = one.newScore('手稿');
  const two = create(presets, storage);
  one.rename('完成的曲子');
  assert.equal(two.remove(original), false);
  assert.equal(two.list()[0].title, '完成的曲子');
  const restored = create(presets, storage);
  restored.select(original);
  assert.equal(restored.score.title, '完成的曲子');
});

test('refreshing a changed strip clears superseded undo and redo history', () => {
  const storage = memoryStorage();
  const one = create(presets, storage);
  const original = one.newScore('回声');
  one.toggle(1, 1);
  one.toggle(2, 2);
  one.undo();
  assert.equal(one.canUndo, true);
  assert.equal(one.canRedo, true);
  const two = create(presets, storage);
  two.rename('第二版');
  one.select('first');
  one.select(original);
  assert.equal(one.canUndo, false);
  assert.equal(one.canRedo, false);
  assert.equal(one.undo(), false);
  assert.equal(one.redo(), false);
  assert.equal(create(presets, storage).score.title, '第二版');
});

test('one offline conflict produces one saved copy across failed recovery attempts', () => {
  const storage = memoryStorage();
  const one = create(presets, storage);
  const original = one.newScore('暂存');
  let denyWrites = true;
  const two = create(presets, {
    getItem(key) { return storage.getItem(key); },
    setItem(key, value) {
      if (denyWrites) throw new Error('Quota');
      storage.setItem(key, value);
    },
  });
  two.toggle(1, 2);
  one.toggle(5, 2);
  two.toggle(2, 2);
  const copy = two.selectedId;
  assert.notEqual(copy, original);
  two.toggle(3, 2);
  denyWrites = false;
  two.toggle(4, 2);
  assert.equal(two.storageOK, true);
  const restored = create(presets, storage);
  assert.equal(restored.list().length, 2);
  assert.equal(restored.selectedId, copy);
  assert.deepEqual(restored.score.notes, [[1,2], [2,2], [3,2], [4,2]]);
  restored.select(original);
  assert.deepEqual(restored.score.notes, [[5,2]]);
});
