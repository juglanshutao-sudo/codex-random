const test = require('node:test');
const assert = require('node:assert/strict');
const Loom = require('../loom.js');
const Workbook = require('../workbook.js');

class MemoryStorage {
  data = new Map();
  get length() { return this.data.size; }
  key(index) { return [...this.data.keys()][index] ?? null; }
  getItem(key) { return this.data.get(key) ?? null; }
  setItem(key, value) { this.data.set(key, String(value)); }
}

function repaint(book, hex) {
  const draft = book.draft;
  draft.warpColors[0] = hex;
  return book.edit(draft);
}

test('editing keeps independent, reversible sample histories and protects the library', () => {
  const book = Workbook.create(Loom, new MemoryStorage());
  const [first, second] = book.entries;
  const original = book.draft;
  const leaked = book.entries[0].draft;
  leaked.threading[0] = 3;
  assert.deepEqual(book.draft, original);
  assert.equal(repaint(book, '#abcdef'), true);
  assert.equal(book.entries[0].modified, true);
  book.select(second.id);
  assert.equal(book.canUndo, false);
  repaint(book, '#123456');
  book.select(first.id);
  assert.equal(book.undo(), true);
  assert.deepEqual(book.draft, original);
  assert.equal(book.canReset, false);
  assert.equal(book.redo(), true);
  assert.equal(book.draft.warpColors[0], '#abcdef');
  assert.deepEqual(Loom.presets[0].draft, original);
  book.select(second.id);
  assert.equal(book.draft.warpColors[0], '#123456');
});

test('imports with the same title keep their identity and distinct reset points after reload', () => {
  const storage = new MemoryStorage();
  const book = Workbook.create(Loom, storage);
  const draft = book.draft;
  draft.name = '冬日织样';
  const first = book.addImported(draft);
  repaint(book, '#fedcba');
  const second = book.addImported(draft);
  assert.notEqual(first, second);
  book.select(first);
  const next = Workbook.create(Loom, storage);
  assert.equal(next.currentId, first);
  assert.equal(next.canUndo, false);
  assert.equal(next.entries.filter(row => row.imported).length, 2);
  assert.equal(next.reset(), true);
  assert.deepEqual(next.draft, draft);
  assert.equal(next.undo(), true);
  assert.equal(next.draft.warpColors[0], '#fedcba');
});

test('distinct samples edited in parallel tabs both survive and foreign keys remain unchanged', () => {
  const storage = new MemoryStorage();
  storage.setItem('another-project', 'untouched');
  const a = Workbook.create(Loom, storage);
  const b = Workbook.create(Loom, storage);
  b.select(b.entries[1].id);
  repaint(a, '#111111');
  repaint(b, '#222222');
  const c = Workbook.create(Loom, storage);
  assert.deepEqual(c.entries.slice(0, 2).map(e => e.draft.warpColors[0]), ['#111111', '#222222']);
  assert.equal(storage.getItem('another-project'), 'untouched');
});

test('generated designs retain separate identities, provenance and reset baselines after reload or conflict', () => {
  const storage = new MemoryStorage();
  const book = Workbook.create(Loom, storage);
  const diagram = book.draft;
  diagram.name = '交织图反推';
  const first = book.addGenerated(diagram);
  const second = book.addGenerated(diagram);
  assert.match(first, /^design-/);
  assert.notEqual(second, first);
  book.select(first);
  repaint(book, '#aaaabb');
  const next = Workbook.create(Loom, storage);
  const stale = Workbook.create(Loom, storage);
  const entry = next.entries.find(row => row.id === first);
  assert.equal(next.currentId, first);
  assert.equal(entry.generated, true);
  assert.equal(entry.imported, false);
  assert.equal(entry.description, '从交织图反推出的织样');
  assert.equal(next.reset(), true);
  assert.deepEqual(next.draft, diagram);
  repaint(stale, '#444455');
  assert.equal(stale.entries.find(row => row.id === first).generated, true);
  const copy = stale.entries.find(row => row.id === stale.currentId);
  assert.equal(copy.generated, false);
  assert.equal(copy.parallel, true);
});

test('a visible conflicting revision keeps both edits and the copy’s undo history', () => {
  const storage = new MemoryStorage();
  const a = Workbook.create(Loom, storage);
  const b = Workbook.create(Loom, storage);
  const sharedId = a.currentId;
  const originalColor = a.draft.warpColors[0];
  repaint(a, '#a1b2c3');
  repaint(b, '#c3b2a1');
  const copyId = b.currentId;
  assert.notEqual(copyId, sharedId);
  assert.equal(b.entries.find(row => row.id === sharedId).draft.warpColors[0], '#a1b2c3');
  assert.equal(b.entries.find(row => row.id === copyId).parallel, true);
  assert.equal(b.draft.name.endsWith('并行副本'), true);
  assert.equal(b.undo(), true);
  assert.equal(b.draft.warpColors[0], originalColor);
  assert.equal(b.draft.name.endsWith('并行副本'), true);
  b.redo();
  const next = Workbook.create(Loom, storage);
  assert.equal(next.currentId, copyId);
  assert.equal(next.entries.find(row => row.id === copyId).imported, false);
  assert.equal(next.entries.find(row => row.id === copyId).parallel, true);
  assert.equal(next.draft.warpColors[0], '#c3b2a1');
  assert.equal(Loom.fromWif(Loom.toWif(next.draft)).name, next.draft.name);
  next.select(sharedId);
  assert.equal(next.draft.warpColors[0], '#a1b2c3');
});

test('retrying a failed write after another tab saved forks the pending sample only', () => {
  const storage = new MemoryStorage();
  const a = Workbook.create(Loom, storage);
  const b = Workbook.create(Loom, storage);
  const originalId = a.currentId;
  const secondId = b.entries[1].id;
  storage.setItem = () => { throw Error('quota'); };
  repaint(b, '#444444');
  assert.equal(b.storageFailed, true);
  delete storage.setItem;
  repaint(a, '#555555');
  b.select(secondId);
  assert.equal(b.storageFailed, false);
  const next = Workbook.create(Loom, storage);
  assert.equal(next.currentId, secondId);
  assert.equal(next.entries.find(row => row.id === originalId).draft.warpColors[0], '#555555');
  assert.equal(next.entries.find(row => row.parallel).draft.warpColors[0], '#444444');
});

test('a conflict copy can still be undone or exported while its own write is blocked', () => {
  const storage = new MemoryStorage();
  const a = Workbook.create(Loom, storage);
  const b = Workbook.create(Loom, storage);
  repaint(a, '#111122');
  storage.setItem = () => { throw Error('quota'); };
  repaint(b, '#333344');
  const copyId = b.currentId;
  assert.notEqual(copyId, a.currentId);
  assert.equal(b.storageFailed, true);
  assert.deepEqual(Loom.fromWif(Loom.toWif(b.draft)), b.draft);
  assert.equal(b.undo(), true);
  delete storage.setItem;
  assert.equal(b.redo(), true);
  assert.equal(b.storageFailed, false);
  const next = Workbook.create(Loom, storage);
  assert.equal(next.currentId, copyId);
  assert.equal(next.draft.warpColors[0], '#333344');
  assert.equal(next.entries.find(row => row.id === a.currentId).draft.warpColors[0], '#111122');
});

test('invalid select, invalid edit and redundant edit preserve the redo branch', () => {
  const book = Workbook.create(Loom, new MemoryStorage());
  repaint(book, '#123456');
  book.undo();
  assert.equal(book.select('__proto__'), false);
  assert.equal(book.edit({}), false);
  assert.equal(book.edit(book.draft), false);
  assert.throws(() => book.addImported({}));
  assert.equal(book.canRedo, true);
  repaint(book, '#654321');
  assert.equal(book.canRedo, false);
});

test('corrupt records are skipped independently', () => {
  const storage = new MemoryStorage();
  const book = Workbook.create(Loom, storage);
  const good = book.addImported(book.draft);
  const broken = book.addImported(book.draft);
  const corruptKey = [...storage.data.keys()].find(key => key.endsWith(broken));
  storage.setItem(corruptKey, '{bad-json');
  const next = Workbook.create(Loom, storage);
  assert.equal(next.entries.some(row => row.id === good), true);
  assert.equal(next.entries.some(row => row.id === broken), false);
  assert.equal(next.currentId, Loom.presets[0].id);
});

test('unavailable storage keeps the editor usable and transient failures retry pending writes', () => {
  const noStorage = Workbook.create(Loom, null);
  assert.equal(noStorage.storageFailed, true);
  assert.equal(repaint(noStorage, '#755520'), true);
  const storage = new MemoryStorage();
  const book = Workbook.create(Loom, storage);
  storage.setItem = () => { throw Error('quota'); };
  repaint(book, '#876543');
  assert.equal(book.storageFailed, true);
  delete storage.setItem;
  book.select(book.entries[1].id);
  assert.equal(book.storageFailed, false);
  assert.equal(Workbook.create(Loom, storage).entries[0].draft.warpColors[0], '#876543');
});

test('undo keeps the most recent sixty edits per sample', () => {
  const book = Workbook.create(Loom, new MemoryStorage());
  for (let i = 0; i < 75; i++) repaint(book, `#${i.toString(16).padStart(6, '0')}`);
  let steps = 0;
  while (book.undo()) steps++;
  assert.equal(steps, 60);
});
