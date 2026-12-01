const assert = require('node:assert/strict');
const test = require('node:test');
globalThis.TreeLab = require('../engine.js');
require('../chart.js');
const { plot, report } = globalThis.TreeChart;
const lab = globalThis.TreeLab;

test('curves use independent local means and the cursor uses specimen ring indices', () => {
  const sample = { id: 'fixture', firstYear: 1700, years: [1, 2, 3], reference: [6, 4, 2] };
  const svg = plot(sample, 1700, 1);
  const coords = id => svg.match(new RegExp('<polyline points="([^"]+)"[^>]*data-series="' + id + '"'))[1];
  // The two middle points sit at 1.0, with the outer points equally far apart.
  assert.equal(coords('sample'), '48,156.33 342,111 636,65.67');
  assert.equal(coords('reference'), '48,65.67 342,111 636,156.33');
  assert.match(svg, /<svg[^>]*data-ring-index="1"/);
  assert.match(svg, /data-selected="reference" cx="342" cy="111"/);
  assert.match(svg, /data-series="sample"[^>]*stroke-dasharray/);
  assert.doesNotMatch(svg, /data-series="reference"[^>]*stroke-dasharray/);
});

test('every report row carries the current candidate year and both raw measurements', () => {
  for (const specimen of lab.samples) {
    const start = specimen.initial + 1;
    const ring = specimen.years.length - 1;
    const svg = report(specimen, { id: specimen.id, start, ring, trials: [specimen.initial], solved: false });
    const { pairs, r, agreement } = lab.compare(specimen, start);
    const rows = [...svg.matchAll(/<g data-ring-index="(\d+)" data-year="(\d+)" data-sample-mm="([\d.]+)" data-reference-mm="([\d.]+)"/g)];
    assert.equal(rows.length, pairs.length);
    rows.forEach((row, i) => assert.deepEqual(row.slice(1).map(Number), [i, pairs[i].year, pairs[i].sample, pairs[i].reference]));
    assert.ok(svg.includes(r.toFixed(3)));
    assert.ok(svg.includes((agreement * 100).toFixed(1) + '%'));
    assert.ok(svg.includes('选中第 ' + pairs.length + ' 轮'));
    assert.doesNotMatch(svg, /NaN|Infinity|undefined/);
    assert.ok(svg.startsWith('<svg xmlns="http://www.w3.org/2000/svg"'));
    assert.ok(svg.endsWith('</svg>'));
  }
});

test('reports distinguish a checked mismatch, an unsubmitted guess and a checked match', () => {
  const specimen = lab.samples[0];
  const record = { id: specimen.id, start: specimen.initial, ring: 2, trials: [], solved: false };
  // The answer falls outside this candidate interval and must never appear as a hint.
  const last = lab.possibleStarts(specimen).at(-1);
  const unsolved = report(specimen, { ...record, start: last });
  assert.doesNotMatch(unsolved, new RegExp('>' + specimen.answer + '<'));
  assert.match(unsolved, /data-status="unconfirmed"/);
  assert.match(report(specimen, { ...record, start: specimen.answer }), /data-status="unconfirmed"/);
  const solved = { ...record, trials: [specimen.initial, specimen.answer], solved: true };
  assert.match(report(specimen, solved), /data-status="mismatch"/);
  assert.match(report(specimen, { ...solved, start: last }), /data-status="unconfirmed"/);
  assert.match(report(specimen, { ...solved, start: specimen.answer }), /data-status="confirmed"/);
});

test('empty measurements have explicit placeholders and specimen text is XML-escaped', () => {
  const sample = { id: 'empty', name: 'A < B & C', code: 'X"01', firstYear: 1800, reference: [], years: [] };
  const svg = report(sample, { id: sample.id, start: 1800, ring: 0, trials: [], solved: false });
  assert.ok(svg.includes('暂无轮宽观测'));
  assert.ok(svg.includes('A &lt; B &amp; C'));
  assert.ok(svg.includes('X&quot;01'));
  assert.doesNotMatch(svg, /NaN|Infinity|undefined|选中第|0\.0%|已确认定年/);
  assert.throws(() => report(sample, { id: 'other' }), RangeError);
});

test('compact plot keeps both ends and the cursor legible without duplicate year labels', () => {
  const specimen = lab.samples.at(-1);
  const n = specimen.years.length;
  for (let ring = 0; ring < n; ring++) {
    const svg = plot(specimen, specimen.initial, ring, true);
    assert.match(svg, /data-left="41" data-right="334" viewBox="0 0 360 218"/);
    assert.equal(svg.match(/data-selected=/g).length, 2);
    const ticks = [...svg.matchAll(/<text x="([\d.]+)" y="(\d+)" font-size="(\d+)"[^>]*>(\d{4})<\/text>/g)]
      .map(([, x, y, size, year]) => ({ x: +x, y: +y, size: +size, year: +year }));
    const years = new Set([specimen.initial, specimen.initial + ring, specimen.initial + n - 1]);
    assert.equal(ticks.length, years.size);
    assert.deepEqual(new Set(ticks.map(t => t.year)), years);
    for (const a of ticks) {
      assert.ok(a.size * 290 / 360 >= 12);
      assert.ok(a.x - 23 >= 0 && a.x + 23 <= 360);
      for (const b of ticks) {
        if (a !== b && a.y === b.y) assert.ok(Math.abs(a.x - b.x) > 46);
      }
    }
  }
  const desktop = plot(specimen, specimen.initial, 3);
  assert.match(desktop, /data-left="48" data-right="636" viewBox="0 0 660 238"/);
});
