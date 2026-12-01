const { test } = require('node:test');
const assert = require('node:assert/strict');

require('../src/geometry.js');
require('../src/export.js');

const cylinder = globalThis.KilnGeometry.model({
  height: 100, radii: Array(7).fill(42), wall: 4
});
const pattern = (water, name = 'Tea bowl', glazeName = 'Blue ash') =>
  globalThis.KilnExport.svg(cylinder, { name, glazeName, water });

function attrs(tag) {
  return Object.fromEntries(Array.from(tag.matchAll(/([\w:-]+)\s*=\s*(["'])(.*?)\2/gs),
    ([, key, , value]) => [key, value]));
}

function element(svg, id) {
  const tag = Array.from(svg.matchAll(/<[\w:-]+\b[^>]*>/g), m => m[0])
    .find(tag => attrs(tag).id === id);
  assert.ok(tag, `Missing SVG element ${id}`);
  return attrs(tag);
}

function numbers(text) {
  return (text.match(/[+-]?(?:\d*\.\d+|\d+\.?\d*)(?:e[+-]?\d+)?/gi) || []).map(Number);
}

function near(actual, expected, label) {
  assert.ok(Math.abs(actual - expected) < 0.035, `${label}: expected ${expected}, got ${actual}`);
}

test('an A4 sheet maps drawing units to millimeters and includes a true 50 mm ruler', () => {
  const svg = pattern(200);
  const sheet = attrs(svg.match(/<svg\b[^>]*>/)[0]);
  assert.equal(sheet.xmlns, 'http://www.w3.org/2000/svg');
  assert.equal(sheet.width, '210mm');
  assert.equal(sheet.height, '297mm');
  assert.deepEqual(numbers(sheet.viewBox).slice(2), [210, 297]);
  const line = element(svg, 'calibration-bar');
  near(Math.hypot(line.x2 - line.x1, line.y2 - line.y1), 50, 'printed ruler length');
  assert.match(svg, /50\s*mm/i);
  assert.doesNotMatch(svg, /(?:href\s*=\s*["'](?:https?:|\/\/)|@import\b|url\(\s*["']?https?:)/i);
});

// Section paths are sampled polylines (absolute M/L pairs). Apply the section's
// coordinate transform before measuring so shrinking it to fit also fails the test.
function paperCoordinates(svg) {
  const { transform = '' } = element(svg, 'vessel-section');
  const transforms = Array.from(transform.matchAll(/([a-z]+)\(([^)]*)\)/gi),
    ([, command, args]) => [command, numbers(args)]).reverse();
  return (x, y) => {
    for (const [command, [a, b, c, d, e, f]] of transforms) {
      if (command === 'translate') [x, y] = [x + a, y + (b ?? 0)];
      else if (command === 'scale') [x, y] = [x * a, y * (b ?? a)];
      else if (command === 'matrix') [x, y] = [a * x + c * y + e, b * x + d * y + f];
      else assert.fail(`Unexpected section transform ${command}`);
    }
    return [x, y];
  };
}

function contourPoints(svg, id) {
  const { d } = element(svg, id);
  const coordinates = numbers(d);
  assert.ok(coordinates.length >= 6 && coordinates.length % 2 === 0);
  const points = [];
  const onPaper = paperCoordinates(svg);
  for (let i = 0; i < coordinates.length; i += 2) {
    points.push(onPaper(coordinates[i], coordinates[i + 1]));
  }
  return points;
}

function contourBox(svg, id) {
  const points = contourPoints(svg, id);
  const xs = points.map(p => p[0]);
  const ys = points.map(p => p[1]);
  return {
    left: Math.min(...xs), right: Math.max(...xs), top: Math.min(...ys), bottom: Math.max(...ys)
  };
}

test('both printed contours reproduce the physical vessel including the recessed floor', () => {
  const svg = pattern(200);
  const outer = contourBox(svg, 'outer-contour');
  const inner = contourBox(svg, 'inner-contour');
  assert.ok(outer.left >= 0 && outer.right <= 210 && outer.top >= 0 && outer.bottom <= 297);
  near(outer.right - outer.left, 84, 'external diameter');
  near(outer.bottom - outer.top, 100, 'external height');
  near(inner.left - outer.left, 4, 'left wall');
  near(outer.right - inner.right, 4, 'right wall');
  near(inner.top - outer.top, 0, 'open lip');
  near(outer.bottom - inner.bottom, 4, 'floor thickness');
});

test('a curved specimen prints both sides of its belly and narrow neck at the requested heights', () => {
  const vessel = globalThis.KilnGeometry.model({
    height: 100, radii: [32, 27, 36, 57, 45, 28, 30], wall: 4
  });
  const svg = globalThis.KilnExport.svg(vessel, { name: 'Bottle', glazeName: 'Ash', water: 0 });
  const section = contourPoints(svg, 'outer-contour');
  const { bottom } = contourBox(svg, 'outer-contour');
  for (const [z, expectedDiameter] of [[44, 114], [84, 56], [100, 60]]) {
    const xs = section.filter(([, y]) => Math.abs(bottom - y - z) < 0.035).map(([x]) => x);
    near(Math.max(...xs) - Math.min(...xs), expectedDiameter, `printed width at ${z} mm`);
  }
});

test('the printed waterline spans the cavity and moves to the rim when a pour overflows', () => {
  const mlAt64mm = 60 * Math.PI * 38 ** 2 / 1000;
  for (const [water, heightAboveFoot] of [[mlAt64mm, 64], [cylinder.capacity + 20, 100]]) {
    const svg = pattern(water);
    const { x1, y1, x2, y2 } = element(svg, 'waterline');
    const onPaper = paperCoordinates(svg);
    const a = onPaper(Number(x1), Number(y1));
    const b = onPaper(Number(x2), Number(y2));
    const outer = contourBox(svg, 'outer-contour');
    near(Math.abs(b[0] - a[0]), 76, 'waterline diameter');
    near(a[1], b[1], 'horizontal waterline');
    near(outer.bottom - a[1], heightAboveFoot, 'actual printed water level');
  }
  assert.doesNotMatch(pattern(0), /id\s*=\s*["']waterline["']/);
});

test('specimen and glaze labels retain their literal text inside standalone SVG', () => {
  const svg = pattern(75, 'Test <sample> & clay', 'Ash & <ochre>');
  assert.match(svg, /Test &lt;sample&gt; &amp; clay/);
  assert.match(svg, /Ash &amp; &lt;ochre&gt;/);
  assert.doesNotMatch(svg, /<(?:sample|ochre)>/);
});
