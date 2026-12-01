const assert = require('node:assert/strict');
const test = require('node:test');
const { pearson, standardize, compare, possibleStarts, samples } = require('../engine.js');

function close(actual, expected) {
  assert.ok(Math.abs(actual - expected) < 1e-9, actual + ' differs from ' + expected);
}

test('seasonal variation uses changes of log width and removes constant growth trends', () => {
  const widths = [1, 2, 2, 4];
  const expected = [Math.SQRT1_2, -Math.SQRT2, Math.SQRT1_2];
  standardize(widths).forEach((value, index) => close(value, expected[index]));
  const aged = widths.map((w, i) => w * 2.2 * Math.exp(-0.08 * i));
  const result = standardize(aged);
  assert.equal(result.length, expected.length);
  result.forEach((v, i) => close(v, expected[i]));
  assert.deepEqual(standardize([1, 2, 4, 8]), [0, 0, 0]);
});

test('Pearson correlation retains sign and handles series without usable variation', () => {
  close(pearson([1, 3, 7], [16, 12, 4]), -1);
  close(pearson([3, 0, 5], [7, 1, 11]), 1);
  assert.equal(pearson([1, 1, 1], [1, 2, 3]), 0);
  assert.equal(pearson([0.1, 0.1, 0.1], [0.2, 0.2, 0.2]), 0);
  assert.equal(pearson([], []), 0);
});

test('only complete overlaps can be compared and UI pairs retain raw millimeters', () => {
  const specimen = { firstYear: 1900, years: [2, 4, 2], reference: [0.5, 1, 2, 1, 1] };
  assert.deepEqual(possibleStarts(specimen), [1900, 1901, 1902]);
  const aligned = compare(specimen, 1901);
  assert.deepEqual(aligned.pairs, [
    { year: 1901, sample: 2, reference: 1 },
    { year: 1902, sample: 4, reference: 2 },
    { year: 1903, sample: 2, reference: 1 }
  ]);
  close(aligned.r, 1);
  assert.equal(aligned.agreement, 1);
  assert.equal(compare(specimen, 1902).agreement, 0);
  for (const year of [1899, 1901.25, 1903, '1901']) assert.throws(() => compare(specimen, year), RangeError);
});

test('each specimen contains a unique best alignment, a decoy and distinct narrow rings', () => {
  assert.equal(samples.length, 3);
  assert.equal(new Set(samples.map(s => s.answer)).size, 3);
  for (const s of samples) {
    const starts = possibleStarts(s);
    assert.ok(starts.includes(s.initial) && s.initial !== s.answer);
    assert.ok(s.years.length >= 14 && s.years.length <= 22);
    assert.ok(s.reference.length >= 50 && s.reference.length <= 65);
    assert.ok([...s.years, ...s.reference].every(x => Number.isFinite(x) && x > 0));
    assert.ok(s.marks.length >= 2 && s.marks.length <= 3);
    for (const index of s.marks) {
      assert.ok(s.years[index] < s.years[index - 1] && s.years[index] < s.years[index + 1]);
    }
    const ranked = starts.map(year => ({ year, r: compare(s, year).r })).sort((a, b) => b.r - a.r);
    assert.equal(ranked[0].year, s.answer);
    assert.ok(ranked[0].r > ranked[1].r + 0.12 && ranked[1].r > 0.45);
  }
});

test('the offline browser script regenerates the same widths and comparisons', () => {
  const vm = require('node:vm');
  const { readFileSync } = require('node:fs');
  const code = readFileSync(require.resolve('../engine.js'), 'utf8');
  const context = vm.createContext({});
  vm.runInContext(code, context);
  const { TreeLab } = context;
  assert.equal(JSON.stringify(TreeLab.samples), JSON.stringify(samples));
  for (const s of samples) {
    const browserSample = TreeLab.samples.find(candidate => candidate.id === s.id);
    assert.equal(JSON.stringify(TreeLab.compare(browserSample, s.initial)), JSON.stringify(compare(s, s.initial)));
  }
});
