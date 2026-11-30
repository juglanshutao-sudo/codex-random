const test = require('node:test');
const assert = require('node:assert/strict');
const {create} = require('../studio-state.js');
const {presets, cloneDraft} = require('../weave.js');

class MemoryStorage {
  data = new Map();
  get length() { return this.data.size; }
  key(index) { return [...this.data.keys()][index] ?? null; }
  getItem(key) { return this.data.get(key) ?? null; }
  setItem(key, value) { this.data.set(key, value); }
  removeItem(key) { this.data.delete(key); }
}

test('draft edits are isolated and history handles duplicates and new branches', () => {
  const studio = create(null);
  assert.equal(studio.storageOK, false);
  const input = cloneDraft(presets[1]);
  assert.equal(studio.edit(input), true);
  input.threading[0] = 3;
  studio.draft.threading[0] = 2;
  assert.deepEqual(studio.draft, presets[1]);
  assert.equal(studio.edit(presets[1]), false);
  assert.equal(studio.edit({}), false);
  assert.equal(studio.undo(), true);
  assert.deepEqual(studio.draft, presets[0]);
  assert.equal(studio.undo(), false);
  assert.equal(studio.redo(), true);
  assert.deepEqual(studio.draft, presets[1]);
  studio.undo();
  studio.edit(presets[2]);
  assert.equal(studio.canRedo, false);
});

test('only the latest 64 edits are retained', () => {
  const studio = create(null);
  for (let i = 0; i < 70; i++) {
    const draft = studio.draft;
    draft.name = '样本' + i;
    studio.edit(draft);
  }
  let steps = 0;
  while (studio.undo()) steps++;
  assert.equal(steps, 64);
  assert.equal(studio.draft.name, '样本5');
});

test('opening a studio restores the draft and independent, newest-first snapshots', () => {
  const storage = new MemoryStorage();
  const studio = create(storage);
  studio.edit(presets[1]);
  const first = studio.save('  窗边  ');
  studio.edit(presets[2]);
  const second = studio.save('午后');
  const other = create(storage);
  assert.deepEqual(other.draft, presets[2]);
  assert.equal(other.canUndo, false);
  assert.deepEqual(other.saved.map(({key, name}) => [key, name]), [[second, '午后'], [first, '窗边']]);
  other.saved[0].draft.threading.reverse();
  assert.deepEqual(other.saved[0].draft, presets[2]);
  assert.equal(other.remove(first), true);
  assert.equal(studio.remove(first), false);
  assert.deepEqual(studio.saved.map(record => record.key), [second]);
});

test('corrupt JSON and invalid drafts leave valid records and other applications intact', () => {
  const storage = new MemoryStorage();
  storage.setItem('another-app', 'keep');
  const before = create(storage);
  before.edit(presets[2]);
  const goodKey = before.save('good');
  before.save('broken');
  for (const [key, value] of storage.data) {
    if (key === 'another-app') continue;
    if (value.includes('"broken"')) storage.setItem(key, '{');
    else if (JSON.parse(value).id) storage.setItem(key, '{}');
  }
  const after = create(storage);
  assert.deepEqual(after.draft, presets[0]);
  assert.deepEqual(after.saved.map(item => item.key), [goodKey]);
  assert.equal(storage.getItem('another-app'), 'keep');
  assert.equal(after.remove('another-app'), false);
});

test('quota failures preserve edits in memory and can recover when space returns', () => {
  const storage = new MemoryStorage();
  const originalKey = create(storage).save('已保存');
  const studio = create(storage);
  storage.setItem = () => { throw new Error('quota'); };
  studio.edit(presets[2]);
  const key = studio.save('内存织样');
  assert.ok(key);
  assert.equal(studio.storageOK, false);
  assert.deepEqual(studio.saved[0].draft, presets[2]);
  assert.ok(studio.saved.some(row => row.key === originalKey));
  delete storage.setItem;
  studio.edit(presets[3]);
  assert.equal(studio.storageOK, true);
  const next = create(storage);
  assert.deepEqual(next.draft, presets[3]);
  assert.ok(next.saved.some(row => row.key === key));
});

test('snapshots enforce count and label limits', () => {
  const studio = create(null);
  assert.equal(studio.save('  '), false);
  assert.equal(studio.save('甲'.repeat(49)), false);
  for (let i = 0; i < 60; i++) assert.ok(studio.save('织样 ' + i));
  assert.equal(studio.save('第六十一份'), false);
  studio.remove(studio.saved[12].key);
  assert.ok(studio.save('空位'));
});
