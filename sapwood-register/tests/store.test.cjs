const { test } = require('node:test');
const assert = require('node:assert/strict');
const { create } = require('../session.js');
const { open } = require('../notebook-store.js');
const { samples } = require('../engine.js');

const key = 'ring-register.notebook.v1';
function storage() {
  const values = new Map();
  return {
    getItem: k => values.get(k) ?? null,
    setItem: (k, v) => values.set(k, String(v)),
  };
}

test('stale tabs can submit different trials and inspect another specimen without losing progress', () => {
  const disk = storage();
  const a = open(samples, disk, key);
  const b = open(samples, disk, key);
  const one = a.load();
  const two = b.load();
  one.place(samples[0].answer);
  one.submit();
  a.write(one);
  two.submit();
  two.select(samples[1].id);
  two.inspect(0);
  const merged = b.write(two);
  assert.equal(merged.current().id, samples[1].id);
  assert.equal(a.load().current().id, samples[0].id);
  const restored = open(samples, disk, key).load();
  assert.equal(restored.current().ring, 0);
  assert.equal(restored.current().id, samples[1].id);
  assert.deepEqual(restored.records()[0].trials, [samples[0].answer, samples[0].initial]);
  assert.equal(restored.records()[0].start, samples[0].answer);
  assert.equal(restored.records()[0].solved, true);
});

test('a stale checkpoint landing last cannot erase another concurrent field or trial receipt', () => {
  const disk = storage();
  disk.setItem(key, create(samples).serialize());
  const a = open(samples, disk, key);
  const b = open(samples, disk, key);
  const one = a.load();
  const two = b.load();
  one.inspect(1);
  two.place(samples[0].answer);
  two.submit();
  const put = disk.setItem;
  let interleave = true;
  disk.setItem = (name, value) => {
    if (name === key && interleave) {
      interleave = false;
      b.write(two);
    }
    put(name, value);
  };
  const saved = a.write(one).current();
  assert.equal(saved.solved, true);
  assert.equal(saved.start, samples[0].answer);
  const restored = open(samples, disk, key).load().current();
  assert.equal(restored.ring, 1);
  assert.equal(restored.start, samples[0].answer);
  assert.equal(restored.solved, true);
});

test('a quota failure after writing a trial receipt can be retried without duplication', () => {
  const disk = storage();
  disk.setItem(key, create(samples).serialize());
  const store = open(samples, disk, key);
  const notebook = store.load();
  notebook.place(samples[0].answer);
  notebook.submit();
  const put = disk.setItem;
  disk.setItem = (name, value) => {
    if (name === key) throw new Error('quota exceeded');
    put(name, value);
  };
  assert.throws(() => store.write(notebook), /quota exceeded/);
  assert.equal(open(samples, disk, key).load().current().solved, true);
  disk.setItem = put;
  assert.deepEqual(store.write(notebook).current().trials, [samples[0].answer]);
});

test('corrupt main save ignores old field mirrors and trial receipts after recovery', () => {
  const disk = storage();
  const previous = open(samples, disk, key);
  const good = previous.load();
  good.place(samples[0].answer);
  good.submit();
  previous.write(good);
  disk.setItem(key, '{truncated');
  const next = open(samples, disk, key);
  const fresh = next.load();
  assert.equal(fresh.invalidSave, true);
  assert.equal(fresh.current().solved, false);
  fresh.inspect(0);
  assert.equal(next.write(fresh).invalidSave, false);
  const recovered = open(samples, disk, key).load().current();
  assert.equal(recovered.start, samples[0].initial);
  assert.equal(recovered.ring, 0);
  assert.deepEqual(recovered.trials, []);
});

test('legacy v1 saves restore unchanged, and denied storage permits in-memory work', () => {
  const disk = storage();
  const book = create(samples);
  book.select(samples[1].id);
  book.submit();
  disk.setItem(key, book.serialize());
  const store = open(samples, disk, key);
  assert.deepEqual(store.load().current(), book.current());
  assert.equal(store.hasSave, true);
  assert.equal(store.handles(null), true);
  assert.equal(store.handles(key), true);
  assert.equal(store.handles('unrelated'), false);
  const blocked = open(samples, null, key);
  const memory = blocked.load();
  assert.equal(blocked.readable, false);
  assert.equal(memory.submit().fresh, true);
  assert.throws(() => blocked.write(memory));
  disk.getItem = () => { throw new Error('denied'); };
  assert.deepEqual(store.load().current(), book.current());
  assert.equal(store.readable, false);
});
