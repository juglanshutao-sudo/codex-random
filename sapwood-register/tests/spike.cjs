const { performance } = require('node:perf_hooks');
const assert = require('node:assert/strict');
const lib = require('../engine.js');

for (const sample of lib.samples) {
  const search = () => lib.possibleStarts(sample).map(year => ({
    year, ...lib.compare(sample, year)
  })).sort((a, b) => b.r - a.r);
  search();
  const times = [];
  let results;
  for (let run = 0; run < 9; run++) {
    const start = performance.now();
    results = search();
    times.push(performance.now() - start);
  }
  times.sort((a, b) => a - b);
  const [best, next] = results;
  const gap = best.r - next.r;
  console.log(sample.name, results.length, 'alignments, best', best.year, best.r.toFixed(3),
    'runner-up', next.year, next.r.toFixed(3), 'gap', gap.toFixed(3),
    'median', times[4].toFixed(2), 'ms, max', times[8].toFixed(2), 'ms');
  assert.equal(best.year, sample.answer);
  assert.ok(gap > 0.12 && next.r > 0.45);
  assert.ok(times[8] < 20);
}
assert.equal(new Set(lib.samples.map(s => s.answer)).size, 3);
