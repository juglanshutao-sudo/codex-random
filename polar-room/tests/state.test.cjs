const { test } = require('node:test');
const assert = require('node:assert/strict');
const PolarState = require('../state.js');

const key = 'polar-room.v1';

function catalog() {
  const makeGroup = id => ({
    id, name: id, dx: 0, dy: 0, axis: 0, gain: 1,
    shapes: [{ p: [[0, 0], [150, 20], [15, 100]], axis: 30, opd: 400 }]
  });
  return ['crystal', 'flower'].map((id, i) => ({
    id, name: id, en: id, code: String(i + 1),
    groups: [makeGroup(id + '-left'), makeGroup(id + '-right')]
  }));
}

function memory() {
  const values = new Map();
  return {
    writes: 0,
    getItem(k) { return values.get(k) ?? null; },
    setItem(k, v) { values.set(k, String(v)); this.writes++; }
  };
}

function group(state, id) {
  return state.groups.find(item => item.id === id);
}

test('one completed drag saves the final position once and takes one undo to restore', () => {
  const store = memory();
  const state = PolarState.create(catalog(), store);
  const id = state.groups[0].id;
  const previousWrites = store.writes;
  state.begin();
  for (const dx of [13, 22, 29]) state.updateGroup(id, { dx, dy: -dx });
  assert.equal(group(state, id).dx, 29);
  state.end();
  assert.equal(store.writes - previousWrites, 1);
  assert.equal(group(PolarState.create(catalog(), store), id).dy, -29);
  state.undo();
  assert.equal(group(state, id).dx, 0);
  assert.equal(group(state, id).dy, 0);
  assert.equal(state.canUndo, false);
});

test('scene selection, angle, active group and edits survive closing and reopening', () => {
  const store = memory();
  const s = PolarState.create(catalog(), store);
  s.selectGroup('crystal-right');
  s.updateGroup('crystal-right', { axis: 12, gain: 1.5 });
  s.setAngle(45);
  s.selectScene('flower');
  s.selectGroup('flower-right');
  s.updateGroup('flower-right', { dx: -14 });
  s.setAngle(70);

  const resumed = PolarState.create(catalog(), store);
  assert.equal(resumed.scene.id, 'flower');
  assert.equal(resumed.angle, 70);
  assert.equal(resumed.selected, 'flower-right');
  assert.equal(group(resumed, 'flower-right').dx, -14);
  resumed.reset();
  assert.equal(resumed.angle, 90);
  assert.equal(group(resumed, 'flower-right').dx, 0);
  resumed.selectScene('crystal');
  assert.equal(resumed.selected, 'crystal-right');
  assert.equal(resumed.angle, 45);
  assert.equal(group(resumed, 'crystal-right').axis, 12);
  assert.equal(group(resumed, 'crystal-right').gain, 1.5);
});

test('added film is selected and removable, while the base collage stays intact', () => {
  const s = PolarState.create(catalog(), memory());
  const initial = s.groups.map(item => item.id);
  s.removeStrip();
  assert.deepEqual(s.groups.map(item => item.id), initial);
  let count = 0;
  while (s.canAdd && count < 6) {
    s.addStrip();
    count++;
    assert.equal(s.canRemove, true);
    assert.ok(group(s, s.selected).shapes.length > 0);
  }
  assert.equal(count, 6);
  assert.equal(s.canAdd, false);
  const length = s.groups.length;
  const removed = s.selected;
  s.addStrip();
  assert.equal(s.groups.length, length);
  s.removeStrip();
  assert.equal(group(s, removed), undefined);
  assert.equal(s.canAdd, true);
  s.undo();
  assert.ok(group(s, removed));
  s.selectGroup(initial[0]);
  assert.equal(s.canRemove, false);
});

test('angles, gains and positions are restricted to their supported ranges', () => {
  const s = PolarState.create(catalog(), memory());
  const id = s.groups[0].id;
  for (const sign of [-1, 1]) {
    const value = sign * 1300;
    s.setAngle(value);
    assert.equal(s.angle, sign < 0 ? 0 : 180);
    s.updateGroup(id, { axis: value, gain: value, dx: value, dy: value });
    const current = group(s, id);
    assert.deepEqual([current.axis, current.gain, current.dx, current.dy],
      [sign * 90, sign < 0 ? 0.5 : 2, sign * 280, sign * 160]);
  }
});

test('undo retains the last thirty independent edits', () => {
  const s = PolarState.create(catalog(), memory());
  for (let angle = 1; angle <= 35; angle++) s.setAngle(angle);
  for (let i = 0; i < 30; i++) {
    assert.equal(s.canUndo, true);
    s.undo();
  }
  assert.equal(s.angle, 5);
  assert.equal(s.canUndo, false);
});

test('a malformed saved document recovers to the first sample', () => {
  for (const value of ['{broken', 'null', '[]']) {
    const store = memory();
    store.setItem(key, value);
    const s = PolarState.create(catalog(), store);
    assert.equal(s.status, 'recovered');
    assert.equal(s.scene.id, 'crystal');
    assert.equal(s.groups.length, 2);
    assert.equal(s.angle, 90);
    s.setAngle(30);
    assert.equal(PolarState.create(catalog(), store).angle, 30);
  }
});

test('recovery preserves the other scene and uses current catalog artwork', () => {
  const store = memory();
  const s = PolarState.create(catalog(), store);
  s.setAngle(101);
  s.selectScene('flower');
  s.addStrip();
  const extra = s.selected;
  s.updateGroup(extra, { dy: -32 });
  const saved = store.getItem(key);
  assert.doesNotMatch(saved, /"shapes"|"opd"/);
  const doc = JSON.parse(saved);
  doc.scenes.crystal.angle = null;
  store.setItem(key, JSON.stringify(doc));
  const revised = catalog();
  revised[1].groups[0].shapes[0].opd = 650;
  const reopened = PolarState.create(revised, store);
  assert.equal(reopened.status, 'recovered');
  assert.equal(reopened.scene.id, 'flower');
  assert.equal(reopened.selected, extra);
  assert.equal(group(reopened, extra).dy, -32);
  assert.equal(group(reopened, 'flower-left').shapes[0].opd, 650);
  reopened.selectScene('crystal');
  assert.equal(reopened.angle, 90);
});

test('storage denial leaves editing and undo usable in memory', () => {
  const denied = () => { throw new Error('storage unavailable'); };
  for (const read of [denied, () => null]) {
    const s = PolarState.create(catalog(), { getItem: read, setItem: denied });
    s.setAngle(26);
    assert.equal(s.status, 'unavailable');
    assert.equal(s.angle, 26);
    s.undo();
    assert.equal(s.angle, 90);
  }
});
