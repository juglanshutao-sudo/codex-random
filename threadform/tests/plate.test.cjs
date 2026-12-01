'use strict';

const { test } = require('node:test');
const assert = require('node:assert/strict');
const plate = require('../src/plate.js');
const solver = require('../src/solver.js');

test('thread length follows the first N chords on the physical 200 mm pitch circle', () => {
  for (const pinCount of [96, 144, 192]) {
    const path = [0, pinCount / 2, pinCount / 4];
    assert.equal(plate.length(path, pinCount, 0), 0);
    assert.ok(Math.abs(plate.length(path, pinCount, 1) - .2) < 1e-12);
    const expected = .2 + Math.SQRT2 / 10;
    assert.ok(Math.abs(plate.length(path, pinCount) - expected) < 1e-12);
    assert.equal(plate.length(path, pinCount, 500), plate.length(path, pinCount, 2));
  }
});

test('standalone SVG uses clockwise physical pin positions and independently composited chords', () => {
  const options = { pinCount: 96, path: [0, 24, 48, 72], step: 2, title: 'A < B & "C"\u0000' };
  const svg = plate.svg(options);
  assert.match(svg, /width="210mm" height="210mm" viewBox="-105 -105 210 210"/);
  assert.match(svg, /id="pin-001" cx="0" cy="-100"/);
  assert.match(svg, /id="pin-025" cx="100" cy="0"/);
  assert.match(svg, /id="pin-049" cx="0" cy="100"/);
  assert.equal((svg.match(/id="pin-/g) || []).length, 96);
  assert.match(svg, /<text x="0" y="-102.55"[^>]*>001<\/text>/);
  assert.match(svg, /<text x="102.55" y="0"[^>]*>025<\/text>/);
  assert.deepEqual([...svg.matchAll(/<text [^>]*>(\d+)<\/text>/g)].map(match => match[1]),
    ['001', '013', '025', '037', '049', '061', '073', '085']);
  assert.match(svg, /<line x1="0" y1="-100" x2="100" y2="0"/);
  assert.match(svg, /<line x1="100" y1="0" x2="0" y2="100"/);
  assert.equal((svg.match(/<line /g) || []).length, 2);
  const stroke = svg.match(/id="thread"[^>]*stroke-width="([\d.]+)"[^>]*stroke-opacity="([\d.]+)"/);
  assert.ok(stroke, 'thread uses per-stroke opacity');
  assert.ok(Math.abs(Number(stroke[1]) - solver.LINE_WIDTH * 100 / .49) < .00001);
  assert.equal(Number(stroke[2]), solver.LINE_OPACITY);
  assert.match(svg, /A &lt; B &amp; &quot;C&quot;/);
  assert.doesNotMatch(svg, /\u0000/);
  assert.equal((plate.svg({ ...options, step: 0 }).match(/<line /g) || []).length, 0);
});

test('CSV keeps winding order and prefix lengths, quotes titles, and neutralizes formula prefixes', () => {
  const options = { pinCount: 96, path: [0, 48, 24, 72], step: 2, title: 'Study "A", 2' };
  const text = plate.csv(options);
  const [header, first, second] = text.trimEnd().split('\r\n');
  assert.equal(header, 'step,from_pin,to_pin,chord_mm,cumulative_cm,source');
  assert.equal(first, '1,001,049,200.00,20.00,"Study ""A"", 2"');
  assert.equal(second, '2,049,025,141.42,34.14,"Study ""A"", 2"');
  assert.equal(text.trimEnd().split('\r\n').length, 3);
  for (const title of ['=2+2', '   @SUM(A1)', '+12', '-1', '\tlink', '\n=1']) {
    assert.ok(plate.csv({ ...options, step: 1, title }).includes(',"\'' + title + '"'));
  }
  assert.equal(plate.csv({ ...options, step: 0 }).trimEnd(), header);
});

const repairExample = {
  pinCount: 96,
  path: [0, 48, 23, 72, 12, 60],
  original: [0, 48, 24, 72, 12, 60],
  blocked: [24, 37, 55, 66, 80],
  lock: 1
};

test('repair table includes original endpoints even when only the departure changes', () => {
  const lines = plate.csv({ ...repairExample, step: 4 }).trimEnd().split('\r\n');
  assert.equal(lines[0], 'step,from_pin,to_pin,chord_mm,cumulative_cm,source,original_from_pin,original_to_pin,revision,locked_steps,closed_pins');
  assert.match(lines[1], /^1,001,049,.*?,001,049,locked,1,"025 038 056 067 081"$/);
  assert.match(lines[2], /^2,049,024,.*?,049,025,rerouted,1,"025 038 056 067 081"$/);
  assert.match(lines[3], /^3,024,073,.*?,025,073,rerouted,1,"025 038 056 067 081"$/);
  assert.match(lines[4], /^4,073,013,.*?,073,013,retained,1,"025 038 056 067 081"$/);
  assert.equal(lines.length, 5);
  assert.equal(lines[4].split(',')[4], (plate.length(repairExample.path, 96, 4) * 100).toFixed(2));
  assert.doesNotMatch(plate.csv({ ...repairExample, original: undefined }), /locked_steps|rerouted/);
});

test('repair SVG preserves individual strokes, flags closed pins and prints replacement locations', () => {
  const svg = plate.svg({ ...repairExample, step: 3 });
  assert.match(svg, /<metadata id="repair" data-locked-steps="1" data-closed-pins="025 038 056 067 081"/);
  assert.equal((svg.match(/<line /g) || []).length, 3);
  assert.equal((svg.match(/data-revision="rerouted"/g) || []).length, 2);
  assert.equal((svg.match(/data-revision="locked"/g) || []).length, 1);
  assert.deepEqual([...svg.matchAll(/id="closed-(\d+)"/g)].map(match => match[1]), ['025', '038', '056', '067', '081']);
  assert.match(svg, /id="replacement-024"/);
  assert.doesNotMatch(svg, /id="replacement-073"/);
  const earlier = plate.svg({ ...repairExample, step: 1 });
  assert.doesNotMatch(earlier, /id="replacement-024"/);
  assert.match(earlier, /id="closed-025"/);
  assert.doesNotMatch(plate.svg({ ...repairExample, original: undefined }), /id="repair"|id="closed-025"/);
});
