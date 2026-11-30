(() => {
  'use strict';

  const traits = {
    lobes: ['圆翅', '尖翅', '波齿翅'],
    band: ['无横带', '单横带', '双横带'],
    spots: ['单眼斑', '双眼斑', '三眼斑'],
    tail: ['短尾突', '长尾突']
  };
  const traitNames = Object.keys(traits);

  function randomIndex(seed) {
    // Mulberry32 provides a reproducible stream of unsigned 32-bit integers.
    let state = seed >>> 0;
    return size => {
      const range = 0x100000000;
      const limit = range - (range % size);
      let draw;
      do {
        state = (state + 0x6d2b79f5) >>> 0;
        let word = Math.imul(state ^ (state >>> 15), state | 1);
        word ^= word + Math.imul(word ^ (word >>> 7), word | 61);
        draw = (word ^ (word >>> 14)) >>> 0;
      } while (draw >= limit);
      return draw % size;
    };
  }

  function sample(pool, count, draw) {
    const available = pool.slice();
    for (let i = 0; i < count; i++) {
      const pick = i + draw(available.length - i);
      [available[i], available[pick]] = [available[pick], available[i]];
    }
    return available.slice(0, count);
  }

  function generate(seed) {
    if (!Number.isSafeInteger(seed)) throw new TypeError('Seed must be an integer');
    const draw = randomIndex(seed);
    const population = 15 + draw(10);
    // Each integer indexes one of 3 × 3 × 3 × 2 distinct markings.
    const phenotypes = Array.from({ length: 54 }, (_, index) => index);
    const residents = sample(phenotypes, population, draw);
    function observe(count, prefix) {
      return sample(residents, count, draw).map((index, i) => ({
        id: prefix + String(i + 1).padStart(2, '0'),
        specimen: {
          lobes: Math.floor(index / 18),
          band: Math.floor(index / 6) % 3,
          spots: Math.floor(index / 2) % 3,
          tail: index % 2
        },
        angle: draw(25) - 12
      }));
    }
    return { seed, population, first: observe(6, 'A'), second: observe(5, 'B') };
  }

  function fingerprint(specimen) {
    if (!specimen) return null;
    for (const trait of traitNames) {
      const value = specimen[trait];
      if (!Number.isInteger(value) || value < 0 || value >= traits[trait].length) return null;
    }
    return traitNames.map(trait => specimen[trait]).join(',');
  }

  function indexNight(night, count) {
    if (!Array.isArray(night) || night.length !== count) return null;
    const marks = new Map();
    const ids = new Set();
    for (const observation of night) {
      if (!observation || typeof observation.id !== 'string' || !observation.id ||
          observation.id === 'new' || ids.has(observation.id)) return null;
      const key = fingerprint(observation.specimen);
      if (key === null || marks.has(key)) return null;
      marks.set(key, observation.id);
      ids.add(observation.id);
    }
    return { marks, ids };
  }

  function estimate(n1, n2, matches) {
    if (![n1, n2, matches].every(Number.isSafeInteger) || matches < 0 || matches > Math.min(n1, n2)) return null;
    return Math.round(10 * (((n1 + 1) * (n2 + 1)) / (matches + 1) - 1)) / 10;
  }

  function evaluate(survey, answers) {
    if (!Array.isArray(answers) || answers.length !== 5) return null;
    const first = indexNight(survey?.first, 6);
    const second = indexNight(survey?.second, 5);
    if (!first || !second) return null;
    const paired = new Set();
    for (const answer of answers) {
      if (answer === 'new') continue;
      if (!first.ids.has(answer) || paired.has(answer)) return null;
      paired.add(answer);
    }
    // Maps preserve observation order. Matching uses all four traits, independent of pose and ID.
    const rows = Array.from(second.marks.keys(), (key, index) => {
      const truth = first.marks.get(key) ?? 'new';
      const answer = answers[index];
      return { answer, truth, correct: answer === truth };
    });
    const matches = paired.size;
    const trueMatches = rows.filter(row => row.truth !== 'new').length;
    return {
      matches, correct: rows.filter(row => row.correct).length, trueMatches,
      estimate: estimate(first.ids.size, second.ids.size, matches),
      trueEstimate: estimate(first.ids.size, second.ids.size, trueMatches),
      rows
    };
  }

  globalThis.MothEngine = { traits, generate, evaluate, estimate };
})();
