const test = require('node:test');
const assert = require('node:assert/strict');

require('../library.js');
const { create, encode, decode } = globalThis.LoomLibrary;

function memoryStorage() {
  const values = new Map();
  return {
    get length() { return values.size; },
    key(index) { return [...values.keys()][index] ?? null; },
    getItem(key) { return values.get(key) ?? null; },
    setItem(key, value) { values.set(key, String(value)); },
    removeItem(key) { values.delete(key); }
  };
}

function normalize(value) {
  if (typeof value.name !== 'string' || !Array.isArray(value.grid)) {
    throw new Error('A name and grid are required.');
  }
  return { name: value.name.trim(), grid: value.grid.map(row => [...row]) };
}

const first = { name: 'Indigo', grid: [[0, 1]] };
const second = { name: 'Ochre', grid: [[1, 0]] };

test('drafts and saved patterns persist independently across library instances', () => {
  const storage = memoryStorage();
  storage.setItem('other-app', 'unrelated');
  const library = create(storage, normalize);
  assert.equal(library.loadDraft(), null);
  assert.deepEqual(library.list(), []);
  const firstKey = library.save(first);
  library.saveDraft(second);
  const secondKey = library.save(second);
  const reopened = create(storage, normalize);
  assert.deepEqual(reopened.loadDraft(), second);
  assert.deepEqual(reopened.list(), [{ key: secondKey, pattern: second }, { key: firstKey, pattern: first }]);
  assert.equal(reopened.save({ grid: [[0, 1]], name: 'Indigo' }), firstKey);
  assert.equal(reopened.list().length, 2);
  reopened.remove(firstKey);
  reopened.remove('other-app');
  assert.deepEqual(reopened.list(), [{ key: secondKey, pattern: second }]);
  assert.equal(storage.getItem('other-app'), 'unrelated');
  assert.deepEqual(reopened.loadDraft(), second);
});

test('sheets have deterministic JSON, preserve array order and validate the pattern on import', () => {
  assert.equal(encode(first), encode({ grid: [[0, 1]], name: 'Indigo' }));
  const sheet = encode({ ...first, name: ' Indigo ' });
  const value = JSON.parse(sheet);
  assert.equal(value.format, 'shuttle-score');
  assert.equal(value.version, 1);
  assert.deepEqual(decode(sheet, normalize), first);
  assert.notEqual(encode(first), encode({ ...first, grid: [[1, 0]] }));
  for (const invalid of ['{', 'null', '[]', JSON.stringify(first), JSON.stringify({ ...value, format: 'other-app' })]) {
    assert.throws(() => decode(invalid, normalize), /sheet|JSON/i);
  }
  for (const version of [0, 2, '1']) {
    assert.throws(() => decode(JSON.stringify({ ...value, version }), normalize), /version/i);
  }
  for (const pattern of [null, [], {}, { name: 'Invalid' }]) {
    assert.throws(() => decode(JSON.stringify({ ...value, pattern }), normalize), /pattern|name and grid/i);
  }
});

test('reads tolerate corrupt entries and subsequent saves preserve other entries', () => {
  const storage = memoryStorage();
  const library = create(storage, normalize);
  library.saveDraft(first);
  const draftKey = storage.key(0);
  const firstKey = library.save(first);
  const secondKey = library.save(second);
  storage.setItem(draftKey, 'not valid JSON');
  storage.setItem(firstKey, 'not valid JSON');
  assert.equal(library.loadDraft(), null);
  assert.deepEqual(library.list(), [{ key: secondKey, pattern: second }]);
  const replacement = library.save(first);
  assert.notEqual(replacement, firstKey);
  assert.equal(storage.getItem(firstKey), 'not valid JSON');
  assert.deepEqual(library.list().map(entry => entry.pattern), [first, second]);
  assert.throws(() => library.saveDraft({}), /pattern|name and grid/i);
});

test('the shelf accepts 48 unique patterns and reports capacity without evicting a save', () => {
  const library = create(memoryStorage(), normalize);
  const keys = Array.from({ length: 48 }, (_, i) => library.save({ ...first, name: `${i}` }));
  assert.equal(library.save({ ...first, name: '0' }), keys[0]);
  assert.throws(() => library.save(second), /48|full/i);
  assert.equal(library.list().length, 48);
  library.remove(keys[10]);
  library.save(second);
  assert.equal(library.list().length, 48);
});

test('blocked storage surfaces a library read error and failed writes surface a storage error', () => {
  const blocked = new Proxy({}, { get() { throw new Error('Access denied'); } });
  const storage = memoryStorage();
  const existing = create(storage, normalize).save(first);
  storage.setItem = storage.removeItem = () => { throw new Error('Quota exceeded'); };
  for (const unavailable of [null, blocked]) {
    const library = create(unavailable, normalize);
    assert.equal(library.loadDraft(), null);
    assert.throws(() => library.list(), /storage/i);
    assert.throws(() => library.saveDraft(first), /storage/i);
    assert.throws(() => library.save(first), /storage/i);
    assert.throws(() => library.remove(existing), /storage/i);
  }
  const library = create(storage, normalize);
  assert.throws(() => library.save(second), /storage/i);
  assert.throws(() => library.saveDraft(second), /storage/i);
  assert.throws(() => library.remove(existing), /storage/i);
  assert.deepEqual(library.list(), [{ key: existing, pattern: first }]);
});
