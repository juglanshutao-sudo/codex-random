import assert from 'node:assert/strict';

function matrixDistance(a, b) {
  const rows = Array.from({ length: a.length + 1 }, () => Array(b.length + 1));
  for (let i = 0; i <= a.length; i++) rows[i][0] = i;
  for (let j = 0; j <= b.length; j++) rows[0][j] = j;
  for (let i = 1; i <= a.length; i++) {
    for (let j = 1; j <= b.length; j++) {
      rows[i][j] = Math.min(rows[i - 1][j] + 1, rows[i][j - 1] + 1,
        rows[i - 1][j - 1] + Number(a[i - 1] !== b[j - 1]));
    }
  }
  return rows[a.length][b.length];
}

function probe({ label, root, children, query, radius }) {
  const edges = children.map(word => [matrixDistance(root, word), word]);
  const distance = matrixDistance(root, query);
  const oracle = [root, ...children].filter(word => matrixDistance(query, word) <= radius).sort();
  const rules = {
    exact: edge => Math.abs(edge - distance) <= radius,
    cutoff: edge => Math.abs(edge - Math.min(distance, radius + 1)) <= radius,
    exclusive: edge => Math.abs(edge - distance) < radius,
  };
  const variants = Object.fromEntries(Object.entries(rules).map(([name, allowed]) => {
    const visited = [root, ...edges.filter(([edge]) => allowed(edge)).map(([, word]) => word)];
    return [name, {
      matches: visited.filter(word => matrixDistance(query, word) <= radius).sort(),
      visits: visited.length,
      skippedBranches: edges.filter(([edge]) => !allowed(edge)).map(([edge]) => edge),
    }];
  }));
  assert.deepEqual(variants.exact.matches, oracle);
  return { label, root, children, query, radius, distance, edges, oracle, variants };
}

const cutoff = probe({ label: 'full pivot distance', root: 'aaa', children: ['bbb'], query: 'bbb', radius: 0 });
assert.notDeepEqual(cutoff.variants.cutoff.matches, cutoff.oracle);
const inclusive = probe({ label: 'both inclusive edges', root: 'aaaa', children: ['aaab', 'abbb', 'bbbb'], query: 'aabb', radius: 1 });
assert.notDeepEqual(inclusive.variants.exclusive.matches, inclusive.oracle);
assert.deepEqual(inclusive.variants.exact.skippedBranches, [4]);
console.log(JSON.stringify([cutoff, inclusive], null, 2));
