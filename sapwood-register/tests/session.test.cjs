const { test } = require('node:test');
const assert = require('node:assert/strict');
const { create } = require('../session.js');

const samples = [
  { id: 'cedar', firstYear: 1890, initial: 1892, answer: 1894,
    years: [2, 1, 3], reference: [3, 2, 2, 1, 3, 1, 2, 1], marks: [1] },
  { id: 'larch', firstYear: 1930, initial: 1931, answer: 1933,
    years: [2, 3, 1, 1], reference: [2, 1, 3, 2, 1, 2, 3], marks: [] },
];

test('visiting the correct alignment only solves a specimen after it is submitted', () => {
  const book = create(samples);
  assert.deepEqual(book.current(), { id: 'cedar', start: 1892, ring: 1, trials: [], solved: false });
  assert.equal(book.invalidSave, false);
  assert.deepEqual(book.submit(), { correct: false, fresh: true, solved: false });
  assert.deepEqual(book.submit(), { correct: false, fresh: false, solved: false });
  book.place(1894);
  assert.equal(create(samples, book.serialize()).current().solved, false);
  assert.deepEqual(book.submit(), { correct: true, fresh: true, solved: true });
  book.place(1891);
  assert.deepEqual(book.submit(), { correct: false, fresh: true, solved: true });
  assert.deepEqual(book.current().trials, [1892, 1894, 1891]);
  assert.equal(create(samples, book.serialize()).current().solved, true);
});

test('refresh restores the selected specimen and independent notebook entries', () => {
  const book = create(samples);
  book.inspect(0);
  book.place(1895);
  book.submit();
  book.select('larch');
  assert.equal(book.current().ring, 2);
  book.inspect(3);
  book.place(1933);
  book.submit();
  const reopened = create(samples, book.serialize());
  const cedar = { id: 'cedar', start: 1895, ring: 0, trials: [1895], solved: false };
  const larch = { id: 'larch', start: 1933, ring: 3, trials: [1933], solved: true };
  assert.equal(reopened.invalidSave, false);
  assert.deepEqual(reopened.records(), [cedar, larch]);
  assert.deepEqual(reopened.current(), larch);
  assert.equal(reopened.select('cedar'), true);
  assert.deepEqual(reopened.current(), cedar);
  reopened.records()[0].trials.push(1894);
  reopened.current().ring = 2;
  assert.deepEqual(reopened.current(), cedar);
});

test('date and ring controls stay within the selected specimen', () => {
  const book = create(samples);
  assert.equal(book.place(-1), true);
  assert.equal(book.current().start, 1890);
  assert.equal(book.place(9999), true);
  assert.equal(book.current().start, 1895);
  assert.equal(book.place(1891.7), true);
  assert.equal(book.current().start, 1892);
  assert.equal(book.inspect(999), true);
  assert.equal(book.current().ring, 2);
  assert.equal(book.inspect(-1), true);
  assert.equal(book.current().ring, 0);
  assert.equal(book.place('1894'), false);
  assert.equal(book.inspect(NaN), false);
  assert.equal(book.select('unknown'), false);
  assert.equal(book.current().id, 'cedar');
});

test('invalid saves revert the entire notebook and distinguish corruption from first use', () => {
  const fresh = create(samples);
  const saved = JSON.parse(fresh.serialize());
  const [cedar, larch] = saved.records;
  const invalid = [
    '', '{', ' '.repeat(65537) + fresh.serialize(), '[]', 'null',
    { ...saved, version: 2 }, { ...saved, selected: 'unknown' },
    { ...saved, records: [cedar] }, { ...saved, records: [cedar, cedar] },
    { ...saved, records: [cedar, { ...larch, start: 1934 }] },
    { ...saved, records: [{ ...cedar, ring: 0.5 }, larch] },
    { ...saved, records: [{ ...cedar, trials: ['1894'] }, larch] },
    { ...saved, records: [{ ...cedar, trials: [1896] }, larch] },
    { ...saved, records: [{ ...cedar, trials: [1892, 1892] }, larch] },
    { ...saved, records: [{ ...cedar, solved: true }, larch] },
  ];
  for (const data of invalid) {
    const restored = create(samples, typeof data === 'string' ? data : JSON.stringify(data));
    assert.equal(restored.invalidSave, true);
    assert.deepEqual(restored.records(), fresh.records());
    assert.equal(restored.current().id, 'cedar');
  }
  assert.equal(create(samples, null).invalidSave, false);
});
