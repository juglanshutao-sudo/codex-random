const assert = require('node:assert/strict');
const test = require('node:test');
require('../library.js');

function memoryStorage() {
  const data = new Map();
  return {
    get length() { return data.size; },
    key: i => [...data.keys()][i] ?? null,
    getItem: k => data.get(k) ?? null,
    setItem: (k, v) => data.set(k, String(v)),
    removeItem: k => data.delete(k)
  };
}

const presets = ['rain', 'ferry', 'stars'].map(id => ({
  id, title: id, titleEn: id, bpm: 78, steps: 32, notes: [{step: 0, pitch: 0}]
}));

test('punching, trimming, resetting and undoing preserve earlier versions of each score', () => {
  const lib = PunchLibrary.open(presets, memoryStorage());
  const first = lib.current();
  lib.toggle(30, 14);
  lib.edit({steps: 8, bpm: 120, title: '小雨'});
  assert.deepEqual(lib.current().notes, first.notes);
  assert.equal(lib.undo().notes.length, 2);
  lib.select('ferry');
  assert.equal(lib.canUndo(), false);
  lib.select('rain');
  assert.equal(lib.redo().bpm, 120);
  assert.equal(lib.resetPreset().bpm, 78);
  assert.equal(lib.undo().title, '小雨');
  assert.equal(first.bpm, 78);
  assert.equal(first.notes.length, 1);
  assert.ok(Object.isFrozen(first.notes[0]));
});

test('local storage restores active score, a malformed score does not destroy its neighbors', () => {
  const store = memoryStorage();
  const lib = PunchLibrary.open(presets, store);
  const id = lib.newScore('自编').id;
  lib.toggle(3, 5);
  lib.select('stars');
  lib.edit({title: '举头'});
  const key = Array.from({length: store.length}, (_, i) => store.key(i)).find(k => k.endsWith('stars'));
  store.setItem(key, '{broken');
  const restored = PunchLibrary.open(presets, store);
  assert.equal(restored.current().title, 'stars');
  assert.deepEqual(restored.select(id).notes, [{step: 3, pitch: 5}]);
  restored.deleteCurrent();
  assert.equal(PunchLibrary.open(presets, store).list().length, 3);
});

test('a failed write retains the working edit, and the next save retries it', () => {
  const store = memoryStorage();
  const lib = PunchLibrary.open(presets, store);
  const originalSet = store.setItem;
  store.setItem = () => { throw new Error('quota'); };
  lib.edit({title: '未丢失'});
  assert.equal(lib.isSaved(), false);
  store.setItem = originalSet;
  lib.select('ferry');
  assert.equal(lib.isSaved(), true);
  assert.equal(PunchLibrary.open(presets, store).select('rain').title, '未丢失');
  assert.equal(PunchLibrary.open(presets, null).isSaved(), false);
});

test('import round-trips as a new score and rejects invalid files without changing the active one', () => {
  const lib = PunchLibrary.open(presets, memoryStorage());
  const payload = JSON.parse(lib.serialize());
  const copy = lib.importScore(JSON.stringify(payload));
  assert.notEqual(copy.id, 'rain');
  assert.deepEqual(copy.notes, presets[0].notes);
  assert.throws(() => lib.importScore('{'));
  assert.throws(() => lib.importScore(JSON.stringify({...payload, version: 42})));
  for (const changes of [{bpm: '88'}, {steps: 7}, {title: ''}, {notes: [{pitch: 15, step: 0}]}]) {
    assert.throws(() => lib.importScore(JSON.stringify({...payload, score: {...payload.score, ...changes}})));
  }
  assert.equal(lib.current().id, copy.id);
});

test('editing different scores from two open tabs preserves both changes', () => {
  const store = memoryStorage();
  const one = PunchLibrary.open(presets, store);
  const two = PunchLibrary.open(presets, store);
  one.edit({title: '已编辑'});
  two.select('ferry');
  two.toggle(2, 2);
  const restored = PunchLibrary.open(presets, store);
  assert.equal(restored.select('rain').title, '已编辑');
  assert.equal(restored.select('ferry').notes.length, 2);
});
