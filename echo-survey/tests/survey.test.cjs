const test = require('node:test');
const assert = require('node:assert/strict');
require('../src/survey.js');

const stations = ['origin', 'east', 'north'];
const examples = [
  {
    id: 'folio', samples: [[616, 980, 1511, 2071], [896, 980, 1231, 2071], [616, 700, 1511, 2351]],
    solution: { north: 1, east: 2, south: 3, west: 0 }, width: 7.6, height: 10.9,
  },
  {
    id: 'gallery', samples: [[672, 854, 1399, 1567], [392, 854, 1399, 1847], [574, 672, 1567, 1679]],
    solution: { north: 1, east: 0, south: 2, west: 3 }, width: 8, height: 8.05,
  },
  {
    id: 'depot', samples: [[812, 1036, 1441, 2099], [756, 812, 1441, 2379], [1036, 1092, 1162, 2099]],
    solution: { north: 2, east: 1, south: 0, west: 3 }, width: 11.2, height: 8.05,
  },
];

function observed(example) {
  return Object.fromEntries(stations.map(station => [station, Survey.observe(example.id, station)]));
}

test('three dossiers expose only the survey metadata and known displacement vectors', () => {
  assert.ok(globalThis.Survey, 'global Survey model');
  assert.equal(Survey.rate, 48000);
  assert.deepEqual(Survey.cases.map(c => c.id), ['folio', 'gallery', 'depot']);
  assert.deepEqual(Survey.cases.map(c => c.title), ['档案阅览室', '长廊展厅', '旧仓库']);
  for (const entry of Survey.cases) {
    assert.deepEqual(Object.keys(entry).sort(), ['id', 'subtitle', 'title']);
    assert.ok(entry.subtitle.length > 0);
  }
  assert.deepEqual(stations.map(key => [Survey.stations[key].dx, Survey.stations[key].dy]), [[0, 0], [1, 0], [0, 1]]);
});

test('observations contain four anonymous quantized return times, including changed rank orders', () => {
  for (const example of examples) {
    stations.forEach((station, i) => {
      const reading = Survey.observe(example.id, station);
      assert.deepEqual(reading.map(p => p.sample), example.samples[i]);
      for (const p of reading) {
        assert.deepEqual(Object.keys(p).sort(), ['gain', 'sample']);
        assert.ok(p.gain > 0 && p.gain <= 1);
      }
      reading[0].sample = 0;
      assert.equal(Survey.observe(example.id, station)[0].sample, example.samples[i][0]);
    });
  }
});

test('either displaced reading leaves two hypotheses, and together they yield the unique assignment', () => {
  for (const example of examples) {
    const { origin, east, north } = observed(example);
    const all = Survey.candidates({ origin });
    assert.equal(all.length, 24);
    assert.equal(new Set(all.map(p => JSON.stringify(p))).size, 24);
    assert.equal(Survey.candidates({ origin, east }).length, 2);
    assert.equal(Survey.candidates({ origin, north }).length, 2);
    assert.deepEqual(Survey.candidates({ origin, east, north }), [example.solution]);
  }
});

test('partial assignments constrain the wall permutations and impossible or reused peaks are excluded', () => {
  const obs = observed(examples[0]);
  assert.equal(Survey.candidates({ origin: obs.origin }, { east: 2, south: null }).length, 6);
  assert.deepEqual(Survey.candidates(obs, { east: 2, north: null }), [examples[0].solution]);
  assert.deepEqual(Survey.candidates(obs, examples[0].solution), [examples[0].solution]);
  for (const assignment of [{ east: 2, west: 2 }, { south: 0 }, { north: 4 }, { north: -1 }, { east: 2.2 }]) {
    assert.deepEqual(Survey.candidates(obs, assignment), []);
  }
});

test('an uncatalogued observation with reversed amplitudes and crossed peak ranks is solved from timing alone', () => {
  const make = samples => samples.map((sample, i) => ({ sample, gain: [0.02, 0.93, 0.61, 0.01][i] }));
  // Original order E, N, W, S. Moving north brings N ahead of E.
  // Exercise both edges of the one-sample tolerance around the 280-sample shift.
  const obs = {
    origin: make([820, 1040, 1595, 2210]),
    east: make([541, 1040, 1876, 2210]),
    north: make([759, 820, 1595, 2489]),
  };
  const solution = { north: 1, east: 0, south: 3, west: 2 };
  assert.deepEqual(Survey.candidates(obs), [solution]);
  obs.north[0].sample -= 2;
  assert.deepEqual(Survey.candidates(obs), []);
});

test('each solved plan converts one-way wall ranges and both dimensions from round-trip samples', () => {
  for (const example of examples) {
    const origin = Survey.observe(example.id, 'origin');
    const plan = Survey.plan(origin, example.solution);
    for (const [wall, index] of Object.entries(example.solution)) {
      assert.ok(Math.abs(plan[wall] - example.samples[0][index] * 343 / 96000) < 1e-12);
    }
    assert.equal(plan.width, plan.west + plan.east);
    assert.equal(plan.height, plan.north + plan.south);
    assert.ok(Math.abs(plan.width - example.width) < 0.0036);
    assert.ok(Math.abs(plan.height - example.height) < 0.0036);
  }
});

test('reports require a complete bijection of walls to original peaks', () => {
  const origin = Survey.observe('folio', 'origin');
  for (const assignment of [{}, { ...examples[0].solution, north: null }, { ...examples[0].solution, east: 0 }]) {
    assert.throws(() => Survey.plan(origin, assignment), RangeError);
  }
});

test('trace emits the same damped ping at each observed sample, scaled by its gain', () => {
  for (const example of examples) {
    for (const reading of Object.values(observed(example))) {
      const trace = Survey.trace(reading);
      assert.ok(trace instanceof Float32Array);
      assert.deepEqual(trace, Survey.trace(reading));
      assert.equal(trace.length, reading.at(-1).sample + 48);
      const shape = trace.slice(reading[0].sample, reading[0].sample + 48);
      assert.ok(shape.some(x => x < 0));
      assert.ok(Math.abs(shape[46]) < shape[0] * 0.02);
      let cursor = 0;
      for (const pulse of reading) {
        assert.ok(pulse.sample >= cursor);
        assert.ok(trace.subarray(cursor, pulse.sample).every(x => x === 0));
        assert.ok(Math.abs(trace[pulse.sample] - pulse.gain) < 1e-7);
        for (let k = 0; k < shape.length; k++) {
          assert.ok(Math.abs(trace[pulse.sample + k] / pulse.gain - shape[k] / reading[0].gain) < 1e-6);
        }
        cursor = pulse.sample + 48;
      }
    }
  }
});
