const test = require('node:test');
const assert = require('node:assert/strict');
const M = require('./model.js');
const T = require('./telemetry.js');

test('the printable card plots both solved paths at the same physical scale', () => {
  const offsets = [1, -2, 3, -4, 5, -6, 7, -8];
  const run = M.solve(offsets), baseline = M.solve();
  const svg = T.card(run, baseline, offsets);
  for (const [line, result] of [['current', run], ['baseline', baseline]]) {
    const path = svg.match(new RegExp('<path data-line="' + line + '" d="([^"]+)"'))[1];
    assert.ok(path.endsWith('Z'));
    const points = [...path.matchAll(/[ML]([\d.\-]+),([\d.\-]+)/g)];
    assert.equal(points.length, M.center.length);
    points.forEach((p, i) => {
      assert.ok(Math.abs(Number(p[1]) - result.points[i].x) <= 0.00501);
      assert.ok(Math.abs(Number(p[2]) - result.points[i].y) <= 0.00501);
    });
  }
});

test('the card records signed offsets, both lap times and signed time difference', () => {
  const offsets = [8, 0, 6, -4, -3, 2, 1, -11];
  const run = M.solve(offsets), baseline = M.solve();
  const svg = T.card(run, baseline, offsets);
  const text = [...svg.matchAll(/<text\b[^>]*>([^<]+)<\/text>/g)].map(m => m[1]);
  M.gates.forEach((gate, i) => {
    const row = text.indexOf(gate.name);
    const sign = offsets[i] < 0 ? '−' : offsets[i] > 0 ? '+' : '';
    assert.deepEqual(text.slice(row - 1, row + 2), [
      'T0' + (i + 1), gate.name, sign + Math.abs(offsets[i]) + ' m'
    ]);
  });
  assert.ok(text.includes(run.lap.toFixed(3)));
  assert.ok(text.includes(baseline.lap.toFixed(3)));
  const delta = run.lap - baseline.lap;
  assert.ok(text.includes((delta < 0 ? '−' : '+') + Math.abs(delta).toFixed(3)));
  assert.doesNotMatch(svg, /<(?:script|image|foreignObject)\b|(?:href|src)=|NaN|Infinity/i);
});
