const { test } = require('node:test');
const assert = require('node:assert/strict');
const { simulate, constants } = require('../src/physics.js');
const presets = require('../src/layouts.js');

function bar(id, x, y, length, angle = 0, pitch = 2) {
  return { id, x, y, length, angle, pitch };
}

test('an empty score traces ballistic free fall to the open bottom', () => {
  const result = simulate({ sourceX: 100, bars: [] });
  assert.deepEqual(result.hits, []);
  for (const frame of result.frames) {
    const analyticY = 32 + 0.5 * constants.gravity * frame.t ** 2;
    assert.ok(Math.abs(frame.y - analyticY) < 0.1);
  }
  assert.ok(Math.abs(result.duration - Math.sqrt(2 * (468 - 32) / constants.gravity)) < 0.025);
  assert.equal(result.frames.at(-1).t, result.duration);
});

test('the first horizontal rail rings at its upper face, at the predicted time', () => {
  const score = { sourceX: 160, bars: [bar('ref', 345, 160, 340)] };
  const [hit] = simulate(score).hits;
  assert.equal(hit.barId, 'ref');
  assert.equal(hit.pitch, 2);
  const expected = Math.sqrt(2 * (160 - 9 - 8 - 32) / constants.gravity);
  assert.ok(Math.abs(hit.t - expected) < 0.025);
  assert.ok(Math.abs(hit.y - (160 - 9)) < 0.1);
  assert.ok(hit.strength > 0 && hit.strength <= 1);
});

test('a rounded end can ring beyond the rail axis', () => {
  // At y=143 the ball is 10px past the left tip, but still enters its round cap.
  const t = Math.sqrt(2 * (143 - 32) / constants.gravity);
  const tipX = 100 + constants.launchVX * t + 10;
  const score = { sourceX: 100, bars: [bar('cap', tipX + 50, 160, 100)] };
  const [hit] = simulate(score).hits;
  assert.equal(hit.barId, 'cap');
  assert.ok(hit.x < tipX);
});

test('side walls reflect a launch so a source near the right edge stays in the field', () => {
  const { frames } = simulate({ sourceX: 785, bars: [] });
  assert.ok(frames.every(frame => frame.x >= 8 - 0.01 && frame.x <= 792 + 0.01));
  assert.ok(frames.at(-1).x < 700);
});

test('the opening score plays a spread of notes and responds to a 12-degree tilt', () => {
  const score = presets[0].score;
  const result = simulate(score);
  assert.deepEqual(result, simulate(score));
  const order = result.hits.map(hit => hit.barId);
  assert.ok(new Set(order).size >= 4, 'four different physical rails must ring');
  assert.ok(Math.max(...result.hits.map(h => h.x)) - Math.min(...result.hits.map(h => h.x)) > 280);
  assert.ok(result.hits.every((hit, i, hits) => i === 0 || hit.t - hits[i - 1].t > 0.09));
  const tilted = { ...score, bars: score.bars.map(b => b.id === order[0] ? { ...b, angle: b.angle + 12 } : b) };
  assert.notDeepEqual(simulate(tilted).hits.map(hit => hit.barId).slice(1), order.slice(1));
});

test('each authored score exits at the bottom and has its own note sequence', () => {
  const melodies = new Set();
  assert.deepEqual(presets.map(p => p.id), ['cascade', 'skipping', 'echo']);
  for (const { id, score } of presets) {
    assert.equal(id, score.presetId);
    const result = simulate(score);
    assert.ok(result.hits.length >= 3, id);
    assert.ok(result.frames.at(-1).y >= 467.99, id);
    assert.ok(result.duration <= 8);
    melodies.add(result.hits.map(hit => hit.pitch).join(','));
    assert.ok(result.frames.every((frame, i, frames) =>
      Number.isFinite(frame.x + frame.y) && (i === 0 || frame.t > frames[i - 1].t)));
  }
  assert.equal(melodies.size, 3);
});
