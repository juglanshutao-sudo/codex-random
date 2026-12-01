const test = require('node:test');
const assert = require('node:assert/strict');
require('../engine.js');

const { compute } = globalThis.RoomModel;
const scene = {
  width: 10, depth: 8, source: { x: 2, y: 2 }, listener: { x: 5, y: 6 }, reflection: 0.8
};

function close(actual, expected) {
  assert.ok(Math.abs(actual - expected) < 1e-10, `expected ${actual} to equal ${expected}`);
}

test('direct sound traverses a 3–4–5 triangle at 343 metres per second', () => {
  const [direct] = compute(scene, 0);
  assert.equal(direct.order, 0);
  assert.equal(direct.ix, 0);
  assert.equal(direct.iy, 0);
  close(direct.distance, 5);
  close(direct.time, 5 / 343);
  close(direct.gain, 0.2);
  assert.equal(direct.wall, null);
  assert.equal(direct.bounce, null);
});

test('single reflections hit each named wall at its specular point', () => {
  const paths = compute(scene, 1);
  const reflections = [
    ['left', -1, 0, 65, 0, 22 / 7],
    ['right', 1, 0, 185, 10, 58 / 13],
    ['front', 0, -1, 73, 2.75, 0],
    ['back', 0, 1, 73, 4.25, 8]
  ];
  for (const [wall, ix, iy, squaredDistance, x, y] of reflections) {
    const path = paths.find(path => path.wall === wall);
    assert.ok(path, wall);
    assert.equal(path.ix, ix);
    assert.equal(path.iy, iy);
    close(path.bounce.x, x);
    close(path.bounce.y, y);
    close(path.distance, Math.sqrt(squaredDistance));
    close(path.time, Math.sqrt(squaredDistance) / 343);
    close(path.gain, 0.8 / Math.sqrt(squaredDistance));
  }
});

test('multiple-wall paths follow successive mirrored room images', () => {
  const paths = compute(scene, 3);
  for (const [ix, iy, squaredDistance] of [[1, 1, 233], [-2, 0, 545], [3, 0, 1105]]) {
    const path = paths.find(path => path.ix === ix && path.iy === iy);
    assert.ok(path);
    close(path.distance, Math.sqrt(squaredDistance));
    assert.equal(path.wall, null);
    assert.equal(path.bounce, null);
  }
});

test('every requested order produces its complete unique set of arrivals in time order', () => {
  const expectedCounts = [1, 5, 13, 25, 41, 61, 85];
  for (let order = 0; order <= 6; order++) {
    const paths = compute(scene, order);
    assert.equal(paths.length, expectedCounts[order]);
    assert.equal(new Set(paths.map(path => `${path.ix},${path.iy}`)).size, paths.length);
    for (const [index, path] of paths.entries()) {
      assert.equal(path.order, Math.abs(path.ix) + Math.abs(path.iy));
      assert.ok(path.order <= order);
      if (index > 0) assert.ok(path.time >= paths[index - 1].time);
    }
  }
  assert.deepEqual(compute(scene), compute(scene, 6));
  assert.equal(compute(scene, 9).length, 85);
});

test('swapping source and listener preserves arrival times, gains, and first-wall bounce points', () => {
  const forward = compute(scene);
  const reverse = compute({ ...scene, source: scene.listener, listener: scene.source });
  assert.equal(forward.length, 85);
  assert.equal(reverse.length, forward.length);
  for (let i = 0; i < forward.length; i++) {
    close(forward[i].time, reverse[i].time);
    close(forward[i].gain, reverse[i].gain);
  }
  for (const path of forward.filter(path => path.order === 1)) {
    const opposite = reverse.find(other => other.wall === path.wall);
    close(path.bounce.x, opposite.bounce.x);
    close(path.bounce.y, opposite.bounce.y);
  }
});

test('the pressure coefficient attenuates once per reflection, preserving direct sound', () => {
  for (const reflection of [0, 0.5, 1]) {
    const paths = compute({ ...scene, reflection });
    close(paths[0].gain, 0.2);
    const diagonal = paths.find(path => path.ix === 1 && path.iy === 1);
    close(diagonal.gain, reflection * reflection / Math.sqrt(233));
    if (reflection === 0) assert.ok(paths.slice(1).every(path => path.gain === 0));
  }
});

test('coincident endpoints at a corner keep finite gains and valid wall contacts', () => {
  const corner = { x: 0, y: 0 };
  const paths = compute({ ...scene, source: corner, listener: corner });
  assert.equal(paths[0].order, 0);
  assert.equal(paths[0].distance, 0);
  assert.equal(paths[0].gain, 1);
  for (const path of paths) {
    assert.ok(Number.isFinite(path.time) && Number.isFinite(path.gain));
    if (path.order === 1) {
      assert.ok(path.bounce.x >= 0 && path.bounce.x <= scene.width);
      assert.ok(path.bounce.y >= 0 && path.bounce.y <= scene.depth);
    }
  }
});

test('decimal paths touching either corner tie exactly with the direct arrival', () => {
  for (const [corner, nearby, walls, distance] of [
    [{ x: 0, y: 0 }, { x: 0.001, y: 0.001 }, ['left', 'front'], Math.hypot(0.001, 0.001)],
    [{ x: 6, y: 4 }, { x: 5.999, y: 3.999 }, ['right', 'back'], Math.hypot(6 - 5.999, 4 - 3.999)]
  ]) {
    for (const [source, listener] of [[nearby, corner], [corner, nearby]]) {
      const paths = compute({ ...scene, width: 6, depth: 4, source, listener });
      assert.equal(paths[0].order, 0);
      assert.equal(paths[0].distance, distance);
      for (const wall of walls) {
        const reflected = paths.find(path => path.wall === wall);
        assert.equal(reflected.distance, distance);
        assert.equal(reflected.time, paths[0].time);
      }
      const doubleReflection = paths.find(path => path.order === 2 && path.distance === distance);
      assert.ok(doubleReflection, 'the image across both adjacent walls also ties exactly');
    }
  }
});

test('a short interior path retains its near-wall reflection distance at decimal coordinates', () => {
  const source = { x: 0.001, y: 0.001 };
  const listener = { x: 0.002, y: 0.003 };
  const paths = compute({ ...scene, width: 6, depth: 4, source, listener }, 1);
  const front = paths.find(path => path.wall === 'front');
  const left = paths.find(path => path.wall === 'left');
  assert.equal(front.distance, Math.hypot(0.001, 0.004));
  assert.equal(left.distance, Math.hypot(0.003, 0.002));
});
