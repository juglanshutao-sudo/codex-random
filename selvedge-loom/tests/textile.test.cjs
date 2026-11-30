'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
require('../textile.js');
global.Loom = {
  warpOnTop(draft, x, y) {
    return draft.tieUp[draft.treadling[y]][draft.threading[x]];
  }
};

function surface(width = 180, height = 120) {
  const canvas = { width, height };
  const context = {
    createImageData(w, h) { return { data: new Uint8ClampedArray(w * h * 4) }; },
    putImageData(image) { canvas.data = image.data; }
  };
  canvas.getContext = () => context;
  return canvas;
}

function draft() {
  return {
    threading: [0, 1, 2, 3], treadling: [0, 1, 2, 3],
    tieUp: Array.from({ length: 4 }, () => Array(4).fill(true)),
    warpColors: Array(4).fill('#d43830'), weftColors: Array(4).fill('#1841c1')
  };
}

function redMinusBlue(canvas) {
  let balance = 0;
  for (let i = 0; i < canvas.data.length; i += 4) {
    balance += (canvas.data[i] - canvas.data[i + 2]) * canvas.data[i + 3] / 255;
  }
  return balance;
}

test('both faces and in-place tie-up edits follow the interlacement', () => {
  const canvas = surface(), cloth = draft();
  Textile.render(canvas, cloth);
  assert.ok(redMinusBlue(canvas) > 0);
  Textile.render(canvas, cloth, { face: 'back' });
  assert.ok(redMinusBlue(canvas) < 0);
  cloth.tieUp.forEach((row) => row.fill(false));
  Textile.render(canvas, cloth);
  assert.ok(redMinusBlue(canvas) < 0);
});

test('unframed samples are deterministic and the frayed swatch has transparent margins', () => {
  const cloth = draft(), first = surface(), second = surface();
  Textile.render(first, cloth, { fringe: false, zoom: 2 });
  Textile.render(second, cloth, { fringe: false, zoom: 2 });
  assert.deepEqual(first.data, second.data);
  const bare = first.data.slice();
  Textile.render(first, cloth, { fringe: true, zoom: 2 });
  assert.notDeepEqual(first.data, bare);
  assert.equal(first.data[3], 0);
  assert.equal(first.data.at(-1), 0);
  const center = ((first.height / 2) * first.width + first.width / 2) * 4;
  assert.ok(first.data[center + 3] > 180);
});

test('turning an asymmetric swatch over reflects the warp order and complements every lift', () => {
  const cloth = draft();
  cloth.warpColors = ['#d43830', '#1841c1', '#d8b844', '#579549'];
  cloth.tieUp.forEach((row, i) => row.fill(false).fill(true, 0, i + 1));
  const inverted = { ...cloth, tieUp: cloth.tieUp.map(row => row.map(up => !up)) };
  const back = surface(131, 85), oppositeLifts = surface(131, 85);
  Textile.render(back, cloth, { face: 'back', zoom: 4 });
  Textile.render(oppositeLifts, inverted, { face: 'front', zoom: 4 });
  assert.notDeepEqual(back.data, oppositeLifts.data);
  const pixels = canvas => new Uint32Array(canvas.data.buffer);
  const observed = pixels(back), reference = pixels(oppositeLifts);
  for (let y = 0; y < back.height; y++) {
    for (let x = 0; x < back.width; x++) {
      assert.equal(observed[y * back.width + x], reference[y * back.width + back.width - 1 - x]);
    }
  }
});
