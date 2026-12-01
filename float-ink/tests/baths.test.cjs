const test = require('node:test');
const assert = require('node:assert/strict');
const { presets, render } = require('../src/baths.js');

test('the plates match the four bath controls', () => {
  assert.deepEqual(presets.map(({ id, name }) => [id, name]), [
    ['stone', '涡石'], ['feather', '孔雀羽'], ['tide', '赤潮'], ['clear', '清水']
  ]);
});

test('a stored seed replays opaque pigment and returns independent pixels', () => {
  for (const { id } of presets) {
    const first = render(id, 1847, 42, 28);
    const other = render(id, 92, 42, 28);
    const replay = render(id, 1847, 42, 28);
    assert.ok(first instanceof Uint32Array);
    assert.equal(first.length, 42 * 28);
    assert.ok(first.every(pixel => pixel >>> 24 === 255));
    assert.notDeepEqual(first, other);
    assert.deepEqual(first, replay);
    first.fill(0);
    assert.deepEqual(render(id, 1847, 42, 28), replay);
  }
});

test('a small preview shows the same spatial distribution of colors as the larger print', () => {
  const width = 75, height = 50, scale = 4;
  for (const { id } of presets) {
    const small = render(id, 1847, width, height);
    const big = render(id, 1847, scale * width, scale * height);
    let totalDifference = 0;
    for (let y = 0; y < height; y++) {
      for (let x = 0; x < width; x++) {
        for (const shift of [0, 8, 16]) {
          let sum = 0;
          for (let row = 0; row < scale; row++) {
            for (let col = 0; col < scale; col++) {
              const index = (scale * y + row) * scale * width + scale * x + col;
              sum += (big[index] >>> shift) & 255;
            }
          }
          totalDifference += Math.abs(sum / (scale * scale) - ((small[y * width + x] >>> shift) & 255));
        }
      }
    }
    const meanChannelDifference = totalDifference / (small.length * 3);
    assert.ok(meanChannelDifference < 6, id + ' mean channel difference was ' + meanChannelDifference);
  }
});

test('clear water stays pale, while the tide visibly favors warm pigment', () => {
  const clear = render('clear', 'new-bath', 60, 40);
  const tide = render('tide', 'new-bath', 60, 40);
  assert.ok(clear.every(p => (p & 255) > 226 && ((p >>> 8) & 255) > 213));
  assert.ok(tide.filter(p => (p & 255) - ((p >>> 8) & 255) > 40).length > tide.length / 2);
  assert.throws(() => render('missing', 1847, 30, 20), RangeError);
  assert.throws(() => render('stone', 1847, 0, 20), RangeError);
});
