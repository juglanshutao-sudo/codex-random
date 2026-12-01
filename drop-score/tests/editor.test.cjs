const assert = require('node:assert/strict');
const { test } = require('node:test');

const layouts = [
  { id: 'fall', name: '落', score: { presetId: 'fall', sourceX: 100, bars: [
    { id: 'a', x: 200, y: 120, length: 100, angle: 0, pitch: 1 },
    { id: 'b', x: 420, y: 280, length: 64, angle: -15, pitch: 3 }
  ] } },
  { id: 'echo', name: '回', score: { presetId: 'echo', sourceX: 120, bars: [
    { id: 'a', x: 310, y: 144, length: 80, angle: 10, pitch: 6 }
  ] } }
];

// This adapter has the string-only boundary of Web Storage and can be shared
// between independent editor sessions to exercise closing and reopening a tab.
function memoryStorage() {
  const entries = new Map();
  return {
    entries,
    getItem(key) { return entries.get(key) ?? null; },
    setItem(key, value) { entries.set(key, String(value)); }
  };
}

function open(storage = memoryStorage()) {
  return require('../src/editor.js').create(layouts, storage);
}

test('score reads and previews cannot mutate the active score or the original layout', () => {
  const editor = open();
  assert.equal(editor.activeId, 'fall');
  const score = editor.score;
  score.bars[0].angle = 3;
  assert.equal(editor.score.bars[0].angle, 0);
  const preview = require('../src/editor.js').normalizeBar(editor.score.bars[0], { y: 999, angle: 30 });
  assert.equal(preview.y, 426);
  assert.equal(preview.angle, 30);
  assert.equal(editor.score.bars[0].y, 120);
  assert.equal(editor.canUndo, false);
  assert.equal(editor.dirty, false);
});

test('a combined bar edit clamps the painted span and undoes in one step', () => {
  const editor = open();
  assert.equal(editor.updateBar('a', { x: 0, y: -100, angle: 80, pitch: 15 }), true);
  const bar = editor.score.bars[0];
  const margin = 9 + 25 * Math.SQRT2;
  assert.ok(Math.abs(bar.x - margin) < 1e-9 && Math.abs(bar.y - margin) < 1e-9);
  assert.equal(bar.angle, 45);
  assert.equal(bar.pitch, 7);
  editor.updateBar('a', { x: 2000, y: 800, angle: -90, pitch: -1 });
  const moved = editor.score.bars[0];
  assert.ok(Math.abs(moved.x - (800 - margin)) < 1e-9 && Math.abs(moved.y - (460 - margin)) < 1e-9);
  assert.equal(moved.angle, -45);
  assert.equal(moved.pitch, 0);
  editor.updateBar('a', { angle: 10.2, pitch: 2.7 });
  assert.equal(editor.score.bars[0].angle, 10);
  assert.equal(editor.score.bars[0].pitch, 3);
  assert.equal(editor.undo(), true);
  assert.deepEqual(editor.score.bars[0], moved);
  assert.equal(editor.undo(), true);
  assert.deepEqual(editor.score.bars[0], bar);
  assert.equal(editor.undo(), true);
  assert.deepEqual(editor.score, layouts[0].score);
  assert.equal(editor.undo(), false);
});

test('unknown bars, keys, nonnumeric values and unchanged edits leave history alone', () => {
  const editor = open();
  for (const patch of [{ id: 'b' }, { length: 800 }, { x: 250, surprise: 7 },
    { angle: NaN }, { x: '40' }, { pitch: Infinity }, {}, null, { x: 200 }]) {
    assert.equal(editor.updateBar('a', patch), false);
  }
  assert.equal(editor.updateBar('constructor', { angle: 12 }), false);
  assert.equal(editor.select('constructor'), false);
  assert.equal(editor.select('fall'), false);
  assert.equal(editor.setSource(NaN), false);
  assert.equal(editor.setSource(100), false);
  assert.equal(editor.reset(), false);
  assert.equal(editor.canUndo, false);
  assert.deepEqual(editor.score, layouts[0].score);
});

test('each layout retains its own undo history, edits and reset', () => {
  const editor = open();
  assert.equal(editor.setSource(-20), true);
  assert.equal(editor.score.sourceX, 18);
  assert.equal(editor.select('echo'), true);
  assert.equal(editor.dirty, false);
  assert.equal(editor.canUndo, false);
  editor.updateBar('a', { angle: 44 });
  editor.select('fall');
  assert.equal(editor.score.sourceX, 18);
  editor.setSource(900);
  assert.equal(editor.score.sourceX, 782);
  assert.equal(editor.reset(), true);
  assert.equal(editor.dirty, false);
  editor.undo();
  assert.equal(editor.score.sourceX, 782);
  assert.equal(editor.dirty, true);
  editor.select('echo');
  assert.equal(editor.score.bars[0].angle, 44);
  editor.undo();
  assert.equal(editor.dirty, false);
  assert.equal(editor.canUndo, false);
});

test('reopening restores the selected layout and both drafts with fresh undo histories', () => {
  const storage = memoryStorage();
  const first = open(storage);
  first.updateBar('a', { pitch: 4 });
  first.select('echo');
  first.updateBar('a', { angle: -25 });
  const reopened = open(storage);
  assert.equal(reopened.activeId, 'echo');
  assert.equal(reopened.score.bars[0].angle, -25);
  assert.equal(reopened.loadIssue, null);
  assert.equal(reopened.saveIssue, null);
  assert.equal(reopened.canUndo, false);
  reopened.select('fall');
  assert.equal(reopened.score.bars[0].pitch, 4);
  assert.equal(reopened.dirty, true);
  assert.equal(reopened.reset(), true);
  assert.deepEqual(open(storage).score, layouts[0].score);
  assert.equal(reopened.undo(), true);
  assert.equal(open(storage).score.bars[0].pitch, 4);
});

test('invalid persisted scores fall back without overwriting their damaged entry on open', () => {
  const corruptions = [
    () => '{', () => 'null',
    entry => ({ ...entry, version: 100 }),
    entry => ({ ...entry, score: { ...entry.score, presetId: 'echo' } }),
    entry => ({ ...entry, score: { ...entry.score, sourceX: 0 } }),
    entry => ({ ...entry, score: { ...entry.score, bars: [] } }),
    entry => ({ ...entry, score: { ...entry.score, bars: [entry.score.bars[1], entry.score.bars[1]] } }),
    ...[{ x: -20 }, { angle: 1.5 }, { pitch: '3' }, { length: 144 }].map(patch => entry => {
      Object.assign(entry.score.bars[0], patch);
      return entry;
    })
  ];
  for (const corrupt of corruptions) {
    const storage = memoryStorage();
    open(storage).updateBar('a', { angle: 33 });
    const [key, raw] = [...storage.entries].find(([, value]) => JSON.parse(value).score);
    const damaged = corrupt(JSON.parse(raw));
    const encoded = typeof damaged === 'string' ? damaged : JSON.stringify(damaged);
    storage.setItem(key, encoded);
    const restored = open(storage);
    assert.deepEqual(restored.score, layouts[0].score);
    assert.ok(restored.loadIssue);
    assert.equal(storage.getItem(key), encoded);
    restored.updateBar('a', { pitch: 5 });
    assert.equal(open(storage).score.bars[0].pitch, 5);
    assert.equal(open(storage).loadIssue, null);
  }
});

test('an invalid saved selection uses the first layout while preserving its draft', () => {
  const storage = memoryStorage();
  const editor = open(storage);
  editor.setSource(144);
  editor.select('echo');
  const [key, raw] = [...storage.entries].find(([, value]) => JSON.parse(value).activeId);
  storage.setItem(key, raw.replace('echo', 'unknown'));
  const restored = open(storage);
  assert.equal(restored.activeId, 'fall');
  assert.equal(restored.score.sourceX, 144);
  assert.ok(restored.loadIssue);
});

test('blocked reads and writes leave editing and undo available', () => {
  function denied() { throw new Error('Storage unavailable'); }
  const editor = open({ getItem: denied, setItem: denied });
  assert.ok(editor.loadIssue);
  assert.equal(editor.setSource(166), true);
  assert.equal(editor.score.sourceX, 166);
  assert.ok(editor.saveIssue);
  assert.equal(editor.undo(), true);
  assert.equal(editor.score.sourceX, 100);
  assert.ok(editor.saveIssue);
});

test('saving another layout does not hide a failed draft when returning to it', () => {
  const storage = memoryStorage();
  const editor = open(storage);
  const write = storage.setItem;
  storage.setItem = () => { throw new Error('Quota exceeded'); };
  editor.setSource(166);
  assert.ok(editor.saveIssue);
  storage.setItem = write;
  editor.select('echo');
  editor.setSource(456);
  editor.select('fall');
  assert.ok(editor.saveIssue);
  editor.setSource(167);
  assert.equal(editor.saveIssue, null);
  assert.equal(open(storage).score.sourceX, 167);
});

test('separate tabs editing different layouts preserve both drafts', () => {
  const storage = memoryStorage();
  const left = open(storage);
  const right = open(storage);
  right.select('echo');
  left.setSource(620);
  right.updateBar('a', { y: 220 });
  const restored = open(storage);
  restored.select('echo');
  assert.equal(restored.score.bars[0].y, 220);
  restored.select('fall');
  assert.equal(restored.score.sourceX, 620);
});
