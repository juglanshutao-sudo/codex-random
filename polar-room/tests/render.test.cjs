const { test } = require('node:test');
const assert = require('node:assert/strict');
const { existsSync } = require('node:fs');
const { join } = require('node:path');
const { color } = require('../optics.js');

const filename = join(__dirname, '../render.js');
assert.ok(existsSync(filename), 'the polygon renderer must be loadable');
const { prepare, paint, hitTest } = require(filename);

function rectangle(x1, y1, x2, y2, axis, opd) {
  return { p: [[x1,y1], [x2,y1], [x2,y2], [x1,y2]], axis, opd };
}
function surface() {
  const context = {
    createImageData(w, h) {
      return { width: w, height: h, data: new Uint8ClampedArray(4*w*h) };
    },
    putImageData(img) { this.frame = img; }
  };
  return { getContext: () => context, context };
}
function rgb(canvas, x, y) {
  const {data, width} = canvas.context.frame;
  const i = 4*(x+y*width);
  assert.equal(data[i+3], 255);
  return Array.from(data.subarray(i, i+3));
}
function nearColor(actual, expected) {
  assert.ok(actual.every((v, i) => Math.abs(v - expected[i]) < 38), `pixel ${actual}, expected approximately ${expected}`);
}

test('picking respects concavity, translation, stacking and empty field', () => {
  const upper = { id: 'elbow', dx: 40, dy: -10, shapes: [{p:[[10,20],[120,20],[120,50],[50,50],[50,100],[10,100]]}] };
  const lower = { id: 'sheet', shapes: [rectangle(0,0,200,150,0,0)] };
  assert.equal(hitTest([lower, upper], 80, 80), 'elbow');
  assert.equal(hitTest([lower, upper], 120, 80), 'sheet');
  assert.equal(hitTest([upper, lower], 80, 80), 'sheet');
  assert.equal(hitTest([upper], 20, 30), null);
});

test('clipped layer stacks are sampled back-to-front at pixel centers', () => {
  const lower = { id: 'a', axis: 15, gain: 2, shapes: [rectangle(-10,-50,600,600,15,440)] };
  const upper = { id: 'b', dx: 300, dy: 100, shapes: [rectangle(0,0,600,480,61,305)] };
  const a = { axis: 30, opd: 880 }, b = { axis: 61, opd: 305 };
  const prepared = prepare([lower, upper], 80, 48);
  const canvas = surface();
  for (const angle of [0,35,90]) {
    paint(canvas, prepared, angle);
    nearColor(rgb(canvas, 0, 0), color([a], angle));
    nearColor(rgb(canvas, 43, 24), color([a,b], angle));
    nearColor(rgb(canvas, 79, 47), color([b], angle));
    nearColor(rgb(canvas, 79, 0), color([], angle));
  }
});

test('area shared only along a polygon edge gets exactly one retarder', () => {
  const p = [[0,0],[800,0],[800,480]], q = [[0,0],[800,480],[0,480]];
  const group = { id: 'tiled', shapes: [p,q].map(p => ({p, axis:45, opd:895})) };
  const canvas = surface();
  paint(canvas, prepare([group], 10, 10), 90);
  for (let i=0; i<10; i++) nearColor(rgb(canvas,i,i), color([{axis:45, opd:895}], 90));
});

test('grain is stable across analyzer motion and preparations', () => {
  const groups = [{id: 'fiber', shapes: [rectangle(0,0,800,480,45,715)]}];
  const canvas = surface();
  const prepared = prepare(groups, 200, 120);
  paint(canvas, prepared, 90);
  const original = Buffer.from(canvas.context.frame.data);
  const shades = new Set();
  for (let x = 20; x < 150; x++) shades.add(rgb(canvas,x,65).join(','));
  assert.ok(shades.size > 3);
  paint(canvas, prepared, 40);
  assert.notDeepEqual(Buffer.from(canvas.context.frame.data), original);
  paint(canvas, prepare(groups, 200, 120), 90);
  assert.deepEqual(Buffer.from(canvas.context.frame.data), original);
});

test('opposite windings give an identical subpixel intersection on a shared facet edge', () => {
  const join = 49.41379310344828;
  const left = [[0,1],[1,1],[join,37],[0,37]], right = [[1,1],[60,1],[60,37],[join,37]];
  const group = {id:'facets', shapes:[left,right].map(p => ({p, axis:45, opd:895}))};
  const canvas = surface();
  paint(canvas, prepare([group], 800, 480), 90);
  nearColor(rgb(canvas,20,15), color([{axis:45, opd:895}], 90));
});
