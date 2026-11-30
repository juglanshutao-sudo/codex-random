const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');

const filename = path.join(__dirname, '../src/solver.js');
const { analyze, candidates, adversary } = require(filename);

const cube = Array.from({ length: 8 }, (_, i) => [i >> 2, (i >> 1) & 1, i & 1]);

function leafFor(node, profile) {
  while (node.trait !== null) node = profile[node.trait] ? node.yes : node.no;
  return node;
}

test('three independent binary traits distinguish every cube corner in exactly three questions', () => {
  const tree = analyze(cube);
  assert.equal(tree.trait, 0);
  assert.equal(tree.depth, 3);
  assert.equal(tree.cost, 24);
  assert.deepEqual(tree.options.map(option => option.trait), [0, 1, 2]);
  cube.forEach((row, i) => assert.deepEqual(leafFor(tree, row).indices, [i]));
});

test('an uneven split beats the perfectly balanced split on worst-case depth', () => {
  const matrix = [[1,1,1],[0,0,1],[0,0,1],[0,0,1],[0,0,1],[1,1,0],[1,0,0],[1,1,0]];
  const tree = analyze(matrix);
  assert.deepEqual(tree.options, [
    { trait: 1, yesCount: 3, noCount: 5, depth: 2, cost: 16 },
    { trait: 2, yesCount: 5, noCount: 3, depth: 2, cost: 16 },
    { trait: 0, yesCount: 4, noCount: 4, depth: 3, cost: 15 }
  ]);
  assert.equal(tree.trait, 1);
  assert.deepEqual(leafFor(tree, matrix[3]).indices, [1, 2, 3, 4]);
  assert.deepEqual(leafFor(tree, matrix[7]).indices, [5, 7]);
});

test('equal-depth roots rank by the total number of questions across records', () => {
  const tree = analyze([[0,0,0],[1,0,0],[0,1,0],[0,0,1],[0,0,1],[0,0,1]]);
  assert.equal(tree.trait, 2);
  assert.deepEqual(tree.options.map(({trait, depth, cost}) => [trait, depth, cost]),
    [[2, 3, 11], [0, 3, 13], [1, 3, 13]]);
});

test('constant traits cannot separate identical records, including in a restricted subset', () => {
  const matrix = [[1,1],[0,1],[1,1]];
  const tied = analyze(matrix, [2, 0]);
  assert.deepEqual(tied, { indices: [2, 0], depth: 0, cost: 0, trait: null, yes: null, no: null, options: [] });
  assert.deepEqual(analyze(matrix).options, [{trait: 0, yesCount: 2, noCount: 1, depth: 1, cost: 3}]);
  assert.equal(analyze([[0],[0],[0]]).trait, null);
  assert.deepEqual(analyze(matrix, []).indices, []);
});

// Independent feasibility oracle: for a fixed question budget, exhaustively try
// every trait until both answers can succeed. It never scores or ranks a trait.
function solvable(profiles, budget) {
  if (profiles.every(row => row.join() === profiles[0].join())) return true;
  if (budget === 0) return false;
  return profiles[0].some((_, trait) => {
    const yes = profiles.filter(row => row[trait]);
    const no = profiles.filter(row => !row[trait]);
    return yes.length && no.length && solvable(yes, budget - 1) && solvable(no, budget - 1);
  });
}

test('every nonempty subset of the cube attains its exhaustively verified minimum depth', () => {
  for (let mask = 1; mask < 256; mask++) {
    const indices = cube.map((_, i) => i).filter(i => mask & (1 << i));
    const rows = indices.map(i => cube[i]);
    const { depth } = analyze(cube, indices);
    assert.ok(solvable(rows, depth), 'budget must distinguish subset ' + mask);
    if (depth > 0) assert.equal(solvable(rows, depth - 1), false, 'unnecessary question for subset ' + mask);
  }
});

test('answer history intersects constraints and keeps duplicate and contradictory paths explicit', () => {
  const matrix = [[0,1],[1,1],[0,1],[1,0]];
  assert.deepEqual(candidates(matrix, []), [0,1,2,3]);
  assert.deepEqual(candidates(matrix, [{trait: 1, value: 1}, {trait: 0, value: 0}]), [0,2]);
  assert.deepEqual(candidates(matrix, [{trait: 1, value: 1}, {trait: 1, value: 0}]), []);
});

test('invalid profiles, duplicate subset entries and unsupported answers fail before traversal', () => {
  for (const invalid of [[], [[1],[0,1]], [[true]], [[2]], Array(9).fill([0]), [Array(11).fill(0)]]) {
    assert.throws(() => analyze(invalid));
  }
  for (const invalid of [[-1], [8], [1,1], [1.5]]) assert.throws(() => analyze(cube, invalid));
  assert.throws(() => candidates(cube, [{trait: 3, value: 1}]));
  assert.throws(() => candidates(cube, [{trait: 0, value: true}]));
});

test('a classic browser script exposes the same pure entry points as CommonJS', () => {
  const env = {};
  vm.runInNewContext(fs.readFileSync(filename, 'utf8'), env);
  assert.equal(env.ForkSolver.analyze(cube).cost, analyze(cube).cost);
  assert.deepEqual(Array.from(env.ForkSolver.candidates(cube, [{trait: 2, value: 0}])), [0,2,4,6]);
});

test('a curator keeps the harder branch, even when the other branch has more specimens', () => {
  // Five equivalent records are already resolved. The three distinct ones
  // require two more questions, so answering yes is the adversarial choice.
  const matrix = [[0,0,0],[0,0,0],[0,0,0],[0,0,0],[0,0,0],[1,0,0],[1,0,1],[1,1,0]];
  assert.deepEqual(adversary(matrix, undefined, 0), {value: 1, indices: [5,6,7], depth: 2});
});

test('equally numerous distinct profiles can require different numbers of observations', () => {
  const matrix = [
    [0,0,0,0],[0,0,1,0],[0,0,0,1],[0,0,1,1],
    [1,0,0,0],[1,1,0,0],[1,0,1,0],[1,0,0,1]
  ];
  assert.ok(solvable(matrix.slice(0, 4), 2));
  assert.equal(solvable(matrix.slice(4), 2), false);
  assert.deepEqual(adversary(matrix, undefined, 0), {value: 1, indices: [4,5,6,7], depth: 3});
});

test('curator ties prefer the larger branch, then no, and preserve all previous answers', () => {
  const matrix = [[0,0],[1,0],[1,0],[1,0]];
  assert.deepEqual(adversary(matrix, [3,2,1,0], 0), {value: 1, indices: [3,2,1], depth: 0});
  const history = [];
  for (const [trait, indices, depth] of [[0,[0,1,2,3],2], [2,[0,2],1], [1,[0],0]]) {
    const result = adversary(cube, candidates(cube, history), trait);
    assert.deepEqual(result, {value: 0, indices, depth});
    history.push({trait, value: result.value});
    assert.deepEqual(candidates(cube, history), indices);
  }
});

test('all splitting queries select the hardest surviving feasible budget across generic subsets', () => {
  for (const matrix of [cube, [[1,0,1,0],[1,1,0,0],[0,0,1,1],[1,0,1,0],[0,1,0,0]]]) {
    for (let mask = 1; mask < (1 << matrix.length); mask++) {
      const rows = matrix.map((_, i) => i).filter(i => mask & (1 << i));
      for (let trait = 0; trait < matrix[0].length; trait++) {
        const branches = [0, 1].map(value => {
          const indices = rows.filter(row => matrix[row][trait] === value);
          let depth = 0;
          while (!solvable(indices.map(i => matrix[i]), depth)) depth++;
          return {value, indices, depth};
        });
        if (branches.some(branch => !branch.indices.length)) continue;
        branches.sort((a, b) => b.depth - a.depth || b.indices.length - a.indices.length || a.value - b.value);
        assert.deepEqual(adversary(matrix, rows, trait), branches[0]);
      }
    }
  }
});

test('curator rejects invalid or nonsplitting questions on the current candidates', () => {
  assert.throws(() => adversary(cube, [0,1], 0), /split/i);
  for (const trait of [-1, 3, '1', 1.5]) assert.throws(() => adversary(cube, [0,1], trait), /trait|question/i);
  assert.throws(() => adversary(cube, [0,10], 0));
});
