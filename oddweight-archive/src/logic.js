const Protocol = (() => {
  function exchange(grid, row, i, j) {
    const changed = grid[row].slice();
    [changed[i], changed[j]] = [changed[j], changed[i]];
    return grid.map((original, index) => index === row ? changed : original.slice());
  }

  function analyze(grid, missing = -1) {
    const worlds = [];
    const symbols = ['-', '=', '+'];
    const byKey = new Map();
    for (let coin = 0; coin < grid[0].length; coin++) {
      for (const sign of [1, -1]) {
        const word = grid.map(row => row[coin] === 0 ? 0 : row[coin] * sign);
        const world = { coin, sign, word };
        worlds.push(world);
        let key = '';
        for (let row = 0; row < word.length; row++) {
          if (row !== missing) key += symbols[word[row] + 1];
        }
        if (!byKey.has(key)) byKey.set(key, { key, worlds: [] });
        byKey.get(key).worlds.push(world);
      }
    }

    const groups = Array.from(byKey.values());
    let unique = 0;
    let collisionPairs = 0;
    for (const group of groups) {
      const size = group.worlds.length;
      if (size === 1) unique++;
      collisionPairs += size * (size - 1) / 2;
    }

    const rowPairs = grid.map(() => 0);
    let minDistance = grid.length + 1;
    let witness = null;
    for (let i = 0; i < worlds.length; i++) {
      const a = worlds[i];
      for (let j = i + 1; j < worlds.length; j++) {
        const b = worlds[j];
        const diffRows = [];
        for (let row = 0; row < grid.length; row++) {
          if (a.word[row] !== b.word[row]) diffRows.push(row);
        }
        if (diffRows.length < minDistance) {
          minDistance = diffRows.length;
          if (minDistance < 2) witness = { a, b, diffRows };
        }
        // A matching pair survives any erasure. A one-row difference survives that erasure alone.
        if (diffRows.length === 0) {
          for (let row = 0; row < grid.length; row++) rowPairs[row]++;
        } else if (diffRows.length === 1) {
          rowPairs[diffRows[0]]++;
        }
      }
    }

    return { worlds, groups, unique, collisionPairs, robust: minDistance >= 2,
      minDistance, witness, rowPairs };
  }

  return { analyze, exchange };
})();

const PLANS = (() => {
  // The columns of each reference matrix and their negatives are distinct codewords.
  // Every reference column has coordinate sum zero modulo three, so one lost
  // coordinate is determined by the sum of the surviving coordinates.
  function plan(id, title, en, rows, swaps) {
    const values = { '+': 1, '-': -1, '.': 0 };
    const good = rows.map(row => Array.from(row, symbol => values[symbol]));
    const initial = swaps.reduce((grid, [row, i, j]) => Protocol.exchange(grid, row, i, j), good);
    return { id, title, en, n: good[0].length, good, initial };
  }

  return [
    plan('primer', '三枚校样', 'Primer', [
      '+-.',
      '-.+',
      '.+-'
    ], [[2, 0, 1]]),
    plan('folio', '六枚校本', 'Folio', [
      '++--..',
      '+--.+.',
      '-.-.++',
      '-..++-'
    ], [[3, 1, 5], [1, 0, 5]]),
    plan('archive', '十二枚档案', 'Archive', [
      '++++----....',
      '++..++-.---.',
      '-.+-+.-.+-.+',
      '-++.-..+.-+-'
    ], [[2, 1, 8], [1, 3, 9], [3, 0, 7]])
  ];
})();
