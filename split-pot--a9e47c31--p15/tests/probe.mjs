import assert from 'node:assert/strict';

// Independent exhaustive experiment: six distinct goods, three unlabeled crates.
const values = [5, 3, 1, 4, 2, 3];
const seen = new Set();
let bestFirst = -Infinity;
let bestSecond = -Infinity;
for (let code = 0; code < 3 ** 6; code++) {
  const groups = [[], [], []];
  let digits = code;
  for (let i = 0; i < 6; i++) {
    groups[digits % 3].push(i);
    digits = Math.floor(digits / 3);
  }
  if (groups.some(g => !g.length)) continue;
  const canonical = groups.map(g => g.join('')).sort().join('/');
  if (seen.has(canonical)) continue;
  seen.add(canonical);
  const scores = groups.map(g => g.reduce((sum, i) => sum + values[i], 0)).sort((a, b) => b - a);
  bestFirst = Math.max(bestFirst, scores[0] - scores[1]);
  bestSecond = Math.max(bestSecond, scores[1] - scores[0]);
}
assert.equal(seen.size, 90);
assert(bestFirst - bestSecond > 4);
console.log(JSON.stringify({partitions:seen.size, dividerFirstMargin:bestFirst, dividerSecondMargin:bestSecond,
  experiment:'equal valuations; 6 goods; exhaustive legal partitions; future priority can offset a four-point concession'}, null, 2));
