const test = require('node:test');
const assert = require('node:assert/strict');
require('../engine.js');
const { generate, evaluate, estimate, traits } = globalThis.MothEngine;

function key({ lobes, band, spots, tail }) {
  return [lobes, band, spots, tail].join('/');
}

test('a seed reproduces all specimens and observations, including their display angles', () => {
  for (const seed of [-27, 0, 1, 82, 4294967295]) {
    const survey = generate(seed);
    assert.equal(survey.seed, seed);
    assert.deepEqual(survey, generate(seed));
  }
  assert.notDeepEqual(generate(44).second, generate(45).second);
});

test('the closed population produces distinct, independently sampled moths on each night', () => {
  const seenTraits = new Set();
  const overlaps = new Set();
  const populationSizes = new Set();
  for (let seed = 0; seed < 700; seed++) {
    const { population, first, second } = generate(seed);
    assert.ok(Number.isInteger(population) && population >= 15 && population <= 24);
    populationSizes.add(population);
    assert.equal(first.length, 6);
    assert.equal(second.length, 5);
    for (const night of [first, second]) {
      assert.equal(new Set(night.map(moth => key(moth.specimen))).size, night.length);
      assert.equal(new Set(night.map(moth => moth.id)).size, night.length);
      for (const moth of night) {
        assert.equal(typeof moth.id, 'string');
        assert.ok(Number.isInteger(moth.angle) && Math.abs(moth.angle) <= 12);
        for (const [trait, count] of Object.entries({ lobes: 3, band: 3, spots: 3, tail: 2 })) {
          const value = moth.specimen[trait];
          assert.ok(Number.isInteger(value) && value >= 0 && value < count);
          assert.equal(typeof traits[trait][value], 'string');
        }
        seenTraits.add(key(moth.specimen));
      }
    }
    const original = new Set(first.map(moth => key(moth.specimen)));
    overlaps.add(second.filter(moth => original.has(key(moth.specimen))).length);
  }
  assert.equal(populationSizes.size, 10);
  assert.equal(seenTraits.size, 54);
  assert.ok(overlaps.has(0) && overlaps.has(1) && overlaps.has(2) && overlaps.has(3));
});

const specimen = (spots, tail, band = 0) => ({ lobes: 0, band, spots, tail });
function observation(id, marks) { return { id, specimen: marks, angle: 0 }; }
const survey = {
  seed: 7, population: 18,
  first: [
    observation('A01', specimen(0, 0)), observation('A02', specimen(0, 1)),
    observation('A03', specimen(1, 0)), observation('A04', specimen(1, 1)),
    observation('A05', specimen(2, 0)), observation('A06', specimen(2, 1))
  ],
  second: [
    observation('B01', specimen(1, 1)), observation('B02', specimen(2, 0, 1)),
    observation('B03', specimen(0, 1)), observation('B04', specimen(0, 0, 2)),
    observation('B05', specimen(2, 0, 2))
  ]
};

test('comparing four trait values records individual calls, true recaptures and both estimates', () => {
  const result = evaluate(survey, ['A03', 'A04', 'A02', 'new', 'new']);
  assert.deepEqual(result, {
    matches: 3, correct: 3, trueMatches: 2, estimate: 9.5, trueEstimate: 13,
    rows: [
      { answer: 'A03', truth: 'A04', correct: false },
      { answer: 'A04', truth: 'new', correct: false },
      { answer: 'A02', truth: 'A02', correct: true },
      { answer: 'new', truth: 'new', correct: true },
      { answer: 'new', truth: 'new', correct: true }
    ]
  });
  assert.equal(evaluate(survey, ['A04', 'new', 'A02', 'new', 'new']).correct, 5);
  const allNew = evaluate(survey, Array(5).fill('new'));
  assert.equal(allNew.matches, 0);
  assert.equal(allNew.estimate, 41);
  assert.equal(allNew.correct, 3);
});

test('observations may be new repeatedly, whereas an archived moth can be chosen only once', () => {
  for (const answers of [
    [], Array(5), null, 'new', Array(6).fill('new'),
    ['A04', 'A04', 'new', 'new', 'new'],
    ['A09', 'new', 'new', 'new', 'new'],
    ['constructor', 'new', 'new', 'new', 'new'],
    ['new', 'new', null, 'new', 'new']
  ]) {
    assert.equal(evaluate(survey, answers), null);
  }
});

test('Chapman estimates use both sample counts and round to one decimal, including zero overlap', () => {
  assert.deepEqual([0, 1, 2, 3, 4, 5].map(m => estimate(6, 5, m)), [41, 20, 13, 9.5, 7.4, 6]);
  assert.equal(estimate(10, 8, 2), 32);
  assert.equal(estimate(8, 10, 2), 32);
});
