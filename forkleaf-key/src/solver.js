(() => {
  'use strict';

  function validateMatrix(matrix) {
    if (!Array.isArray(matrix) || !matrix.length || matrix.length > 8 || !Array.isArray(matrix[0])) {
      throw new TypeError('The trait matrix needs between one and eight records.');
    }
    const width = matrix[0].length;
    if (width > 10) throw new RangeError('The matrix supports up to ten traits.');
    for (const row of matrix) {
      if (!Array.isArray(row) || row.length !== width) {
        throw new TypeError('All records must have the same traits.');
      }
      for (const value of row) {
        if (value !== 0 && value !== 1) throw new TypeError('Each trait must be 0 or 1.');
      }
    }
    return width;
  }

  function recordIndices(matrix, indices) {
    if (indices === undefined) return matrix.map((_, row) => row);
    if (!Array.isArray(indices) || new Set(indices).size !== indices.length) {
      throw new TypeError('Provide each record index only once.');
    }
    for (const row of indices) {
      if (!Number.isInteger(row) || row < 0 || row >= matrix.length) {
        throw new RangeError('Record index outside the matrix.');
      }
    }
    return indices.slice();
  }

  function validateTrait(width, trait) {
    if (!Number.isInteger(trait) || trait < 0 || trait >= width) {
      throw new RangeError('Question index outside the matrix.');
    }
  }

  function partition(matrix, rows, trait) {
    const groups = [[], []];
    for (const row of rows) groups[matrix[row][trait]].push(row);
    return groups;
  }

  function createSearch(matrix, width) {
    const cache = new Map();
    function solve(rows) {
      // Restricting a candidate set preserves its input order. Its membership
      // mask therefore identifies the same subproblem on every path to it.
      const mask = rows.reduce((bits, row) => bits | (1 << row), 0);
      if (cache.has(mask)) return cache.get(mask);
      const choices = [];
      for (let trait = 0; trait < width; trait++) {
        const [noRows, yesRows] = partition(matrix, rows, trait);
        if (!yesRows.length || !noRows.length) continue;
        const yes = solve(yesRows);
        const no = solve(noRows);
        const depth = 1 + Math.max(yes.depth, no.depth);
        const cost = rows.length + yes.cost + no.cost;
        const option = { trait, yesCount: yesRows.length, noCount: noRows.length, depth, cost };
        choices.push({ option, yes, no });
      }
      choices.sort(({ option: a }, { option: b }) =>
        a.depth - b.depth || a.cost - b.cost || a.trait - b.trait);
      const best = choices[0];
      const node = {
        indices: rows,
        depth: best?.option.depth ?? 0,
        cost: best?.option.cost ?? 0,
        trait: best?.option.trait ?? null,
        yes: best?.yes ?? null,
        no: best?.no ?? null,
        options: choices.map(choice => choice.option)
      };
      cache.set(mask, node);
      return node;
    }
    return solve;
  }

  function analyze(matrix, indices) {
    const solve = createSearch(matrix, validateMatrix(matrix));
    return solve(recordIndices(matrix, indices));
  }

  function adversary(matrix, indices, trait) {
    const width = validateMatrix(matrix);
    validateTrait(width, trait);
    const groups = partition(matrix, recordIndices(matrix, indices), trait);
    if (groups.some(rows => !rows.length)) throw new RangeError('Question must split the remaining records.');
    const solve = createSearch(matrix, width);
    const [no, yes] = groups.map(solve);
    const harderYes = yes.depth > no.depth ||
      (yes.depth === no.depth && yes.indices.length > no.indices.length);
    const branch = harderYes ? yes : no;
    return { value: Number(harderYes), indices: branch.indices, depth: branch.depth };
  }

  function candidates(matrix, history = []) {
    const width = validateMatrix(matrix);
    if (!Array.isArray(history)) throw new TypeError('Answer history must be a list.');
    for (const answer of history) {
      validateTrait(width, answer?.trait);
      if (answer.value !== 0 && answer.value !== 1) throw new TypeError('An answer must be 0 or 1.');
    }
    return matrix.map((_, i) => i).filter(i => history.every(({ trait, value }) => matrix[i][trait] === value));
  }

  const api = Object.freeze({ analyze, candidates, adversary });
  globalThis.ForkSolver = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})();
