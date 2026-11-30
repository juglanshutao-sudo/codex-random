const test = require('node:test');
const assert = require('node:assert/strict');
require('../motion.js');

const motion = globalThis.ShadowMotion;
const cast = ['monkey', 'princess'];

test('presets have independent, editable poses and distinct, bounded timelines', () => {
  const durations = new Set();
  for (const { id } of motion.scenes) {
    const scene = motion.newScene(id);
    durations.add(scene.duration);
    assert.ok(scene.duration >= 4 && scene.duration <= 8);
    assert.equal(scene.frames[0].time, 0);
    assert.equal(scene.frames.at(-1).time, scene.duration);
    for (const [i, frame] of scene.frames.entries()) {
      if (i) assert.ok(frame.time > scene.frames[i - 1].time);
      for (const actor of cast) {
        const { x, y, body, arm, elbow } = frame[actor];
        assert.ok(x >= 150 && x <= 850 && y >= 350 && y <= 445);
        assert.ok(Math.abs(body) <= 24 && Math.abs(arm) <= 65 && Math.abs(elbow) <= 70);
      }
    }
    const openingX = scene.frames[0].monkey.x;
    scene.frames[0].monkey.x += 17;
    assert.equal(motion.newScene(id).frames[0].monkey.x, openingX);
  }
  assert.equal(durations.size, 3);
});

test('scrubbing samples both joints and positions without changing authored frames', () => {
  const still = { x: 300, y: 400, body: 0, arm: -10, elbow: 0 };
  const lifted = { x: 400, y: 360, body: 20, arm: -60, elbow: -40 };
  const scene = { duration: 2, frames: [
    { time: 0, monkey: still, princess: lifted },
    { time: 2, monkey: lifted, princess: still }
  ] };
  const middle = { x: 350, y: 380, body: 10, arm: -35, elbow: -20 };
  assert.deepEqual(motion.sample(scene, 1), { monkey: middle, princess: middle });
  assert.deepEqual(motion.sample(scene, -4).monkey, still);
  assert.deepEqual(motion.sample(scene, 4).princess, still);
  motion.sample(scene, 0).monkey.x = 0;
  assert.equal(still.x, 300);
});

test('nearby edits update a single ordered frame, and deletion protects both endpoints', () => {
  const scene = motion.newScene('borrow');
  const initialCount = scene.frames.length;
  const poses = motion.sample(scene, 0.31);
  const index = motion.upsertFrame(scene, 0.31, poses);
  assert.equal(scene.frames[index].time, 0.3);
  assert.equal(scene.frames.length, initialCount + 1);
  poses.monkey.x = 999;
  assert.notEqual(scene.frames[index].monkey.x, 999);
  assert.equal(motion.upsertFrame(scene, 0.34, poses), index);
  assert.equal(scene.frames[index].monkey.x, 850);
  assert.equal(scene.frames.length, initialCount + 1);
  assert.equal(motion.upsertFrame(scene, NaN, poses), -1);
  assert.equal(motion.deleteFrame(scene, 0), false);
  assert.equal(motion.deleteFrame(scene, scene.duration), false);
  assert.equal(motion.deleteFrame(scene, 0.32), true);
  assert.equal(motion.deleteFrame(scene, 0.32), false);
  assert.equal(scene.frames.length, initialCount);
});

function installStorage(t, storage) {
  const previous = Object.getOwnPropertyDescriptor(globalThis, 'localStorage');
  Object.defineProperty(globalThis, 'localStorage', { configurable: true, value: storage });
  t.after(() => {
    if (previous) Object.defineProperty(globalThis, 'localStorage', previous);
    else delete globalThis.localStorage;
  });
}

test('saves persist independently and invalid or stale entries recover the correct preset', t => {
  const entries = new Map();
  installStorage(t, { getItem: key => entries.get(key) ?? null, setItem: (key, value) => entries.set(key, value) });
  const borrow = motion.newScene('borrow');
  const gale = motion.newScene('gale');
  borrow.frames[0].monkey.x = 187;
  gale.frames[0].monkey.x = 222;
  assert.equal(motion.saveScene(borrow), true);
  const borrowKey = [...entries.keys()][0];
  assert.equal(motion.saveScene(gale), true);
  assert.deepEqual(motion.loadScene('borrow'), borrow);
  assert.deepEqual(motion.loadScene('gale'), gale);
  const saved = entries.get(borrowKey);
  for (const edit of [
    value => { value.version += 1; },
    value => { value.scene.frames[0].time = 0.2; },
    value => { value.scene.frames[1].time = 0; },
    value => { value.scene.frames[1].princess.arm = 2000; },
    value => { value.scene.id = 'gale'; },
    value => { value.scene.frames.pop(); }
  ]) {
    const value = JSON.parse(saved);
    edit(value);
    entries.set(borrowKey, JSON.stringify(value));
    assert.deepEqual(motion.loadScene('borrow'), motion.newScene('borrow'));
  }
  entries.set(borrowKey, '{');
  assert.deepEqual(motion.loadScene('borrow'), motion.newScene('borrow'));
  assert.deepEqual(motion.loadScene('gale'), gale);
  borrow.frames[0].monkey.x = NaN;
  assert.equal(motion.saveScene(borrow), false);
});

test('storage access failures preserve offline editing and signal failed saves', t => {
  const denied = () => { throw new Error('Storage unavailable'); };
  installStorage(t, { getItem: denied, setItem: denied });
  const scene = motion.loadScene('farewell');
  assert.deepEqual(scene, motion.newScene('farewell'));
  assert.equal(motion.saveScene(scene), false);
});
