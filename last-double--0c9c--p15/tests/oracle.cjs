// A second model maximizes the number of boxes the player to move will claim.
// The board is transcribed by hand and the oracle does not query production topology.
const assert = require('node:assert/strict');
const G = require('../engine.js');
const sides = [[0,2,6,7], [1,3,7,8], [2,4,9,10], [3,5,10,11]];
const masks = sides.map(box => box.reduce((mask, edge) => mask | (1 << edge), 0));
const full = (1 << 12) - 1;
const unclaimed = Array.from({length: full+1}, (_, drawn) =>
  masks.filter(box => (box & drawn) !== box).length);
const bestCount = new Uint8Array(full + 1);
let checked = 0;
for (let drawn = full; drawn >= 0; drawn--) {
  const b = G.make('small');
  const predicted = new Map();
  for (let id = 0; id < 12; id++) {
    if (drawn & (1 << id)) {
      G.place(b,id);
      continue;
    }
    const next = drawn | (1 << id);
    const scored = unclaimed[drawn] - unclaimed[next];
    const count = scored ? scored + bestCount[next] : unclaimed[drawn] - bestCount[next];
    predicted.set(id, 2 * count - unclaimed[drawn]);
    bestCount[drawn] = Math.max(bestCount[drawn], count);
  }
  assert.equal(b.scores[0]+b.scores[1],4-unclaimed[drawn]);
  const result = G.rank(b);
  assert.equal(result.options.length,predicted.size);
  for (const move of result.options) {
    assert.equal(move.value + 0, predicted.get(move.id), 'drawn '+drawn+' edge '+move.id);
    checked++;
  }
}
assert.equal(checked,24576);
console.log('PASS 4096 drawn-edge subsets × every legal first move: 24576 net margins agree.');
console.log('Empty 2x2 first player secures '+bestCount[0]+' of four boxes.');
