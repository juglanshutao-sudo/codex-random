// Synthetic tree-ring widths, in millimeters. The master and specimen share
// regional conditions, with separate growth trends and local variability.
(function () {
  'use strict';

  function standardize(widths) {
    const changes = [];
    for (let i = 1; i < widths.length; i++) changes.push(Math.log(widths[i] / widths[i - 1]));
    if (!changes.length) return [];
    const mean = changes.reduce((sum, value) => sum + value, 0) / changes.length;
    const centered = changes.map(value => value - mean);
    const sd = Math.sqrt(centered.reduce((sum, value) => sum + value * value, 0) / centered.length);
    return sd < 1e-12 ? changes.map(() => 0) : centered.map(value => value / sd);
  }

  function pearson(a, b) {
    if (a.length !== b.length) throw new RangeError('Expected paired observations');
    if (a.length < 2) return 0;
    // Center around an observed value first so decimal-valued flat series
    // retain exactly zero variance in floating-point arithmetic.
    const offsetA = a.reduce((sum, value) => sum + (value - a[0]), 0) / a.length;
    const offsetB = b.reduce((sum, value) => sum + (value - b[0]), 0) / b.length;
    let varA = 0;
    let varB = 0;
    let covariance = 0;
    for (let i = 0; i < a.length; i++) {
      const da = a[i] - a[0] - offsetA;
      const db = b[i] - b[0] - offsetB;
      varA += da * da;
      varB += db * db;
      covariance += da * db;
    }
    if (varA === 0 || varB === 0) return 0;
    return Math.min(1, Math.max(-1, covariance / Math.sqrt(varA * varB)));
  }

  function possibleStarts(sample) {
    const count = sample.reference.length - sample.years.length + 1;
    return Array.from({ length: count }, (_, index) => sample.firstYear + index);
  }

  function compare(sample, startYear) {
    const offset = startYear - sample.firstYear;
    if (!Number.isInteger(startYear) || offset < 0 || offset + sample.years.length > sample.reference.length) {
      throw new RangeError('Date must fit every specimen ring inside the reference');
    }
    const reference = sample.reference.slice(offset, offset + sample.years.length);
    let matched = 0;
    const pairs = sample.years.map((width, i) => {
      if (i > 0 && Math.sign(width - sample.years[i - 1]) === Math.sign(reference[i] - reference[i - 1])) {
        matched++;
      }
      return { year: startYear + i, sample: width, reference: reference[i] };
    });
    return {
      r: pearson(standardize(sample.years), standardize(reference)),
      agreement: pairs.length > 1 ? matched / (pairs.length - 1) : 0,
      pairs
    };
  }

  function randomFrom(seed) {
    let state = seed >>> 0;
    return () => {
      state = (Math.imul(1664525, state) + 1013904223) >>> 0;
      return 2 * state / 4294967296 - 1;
    };
  }

  function makeSample(info, referenceCount, specimenCount, start, echo, initial) {
    const random = randomFrom(info.seed);
    const weather = [];
    let previous = 0;
    for (let i = 0; i < referenceCount; i++) {
      previous = 0.28 * previous + 0.37 * random();
      weather.push(previous);
    }
    // Several dry years leave memorable narrow rings. A partially similar
    // interval elsewhere in the climate record makes a believable decoy.
    for (const index of info.marks) {
      const i = start + index;
      weather[i] = Math.min(weather[i - 1], weather[i + 1]) - 0.42 - 0.09 * Math.abs(random());
    }
    for (let j = 0; j < specimenCount; j++) {
      weather[echo + j] = 0.45 * weather[start + j] + 0.55 * weather[echo + j];
    }
    const roundWidth = logWidth => Math.round(100 * Math.exp(logWidth)) / 100;
    const reference = weather.map((value, i) =>
      roundWidth(1.02 - 0.004 * i + value + 0.05 * random()));
    const years = weather.slice(start, start + specimenCount).map((value, i) =>
      roundWidth(0.71 + 0.17 * (info.seed % 3) - 0.012 * i + 0.87 * value + 0.095 * random()));
    return { ...info, years, reference, answer: info.firstYear + start, initial: info.firstYear + initial };
  }

  const samples = [
    makeSample({ id: 'north-slope', name: '北坡残桩', english: 'North Slope Stump',
      code: 'NS-01', kind: 'pine', seed: 1429, firstYear: 1892, marks: [3, 10],
      description: '坡面上的松木残桩。两道明显收紧的窄轮之间，夹着几年的宽轮。' }, 56, 16, 8, 34, 4),
    makeSample({ id: 'river-bend', name: '河湾倒木', english: 'Riverbend Log',
      code: 'RB-02', kind: 'cedar', seed: 3241, firstYear: 1901, marks: [4, 9, 15],
      description: '取自河湾一段倒木。沿着木芯，有三处生长放缓的痕迹。' }, 60, 19, 32, 5, 5),
    makeSample({ id: 'stone-valley', name: '石谷旧梁', english: 'Stone Valley Timber',
      code: 'SV-03', kind: 'larch', seed: 5138, firstYear: 1883, marks: [5, 13, 17],
      description: '谷中旧屋的落叶松梁。外缘的两处窄轮相隔较近，可用来辨认这一段。' }, 65, 21, 18, 41, 30)
  ];

  const api = { samples, standardize, pearson, possibleStarts, compare };
  if (typeof module === 'object' && module.exports) module.exports = api;
  else globalThis.TreeLab = api;
}());
