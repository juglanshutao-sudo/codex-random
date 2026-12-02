const assert = require("node:assert/strict");
const K = require("../engine.js");
// Whole-position bitmask oracle. It knows neither runs, xor nor the game engine's move generator.
const memo = [0];
function oracle(mask) {
  if (memo[mask] !== undefined) return memo[mask];
  const reachable = new Set();
  for (let bit = 1; bit <= mask; bit *= 2) {
    if (!(mask & bit)) continue;
    reachable.add(oracle(mask ^ bit));
    if (mask & (bit * 2)) reachable.add(oracle(mask ^ (3 * bit)));
  }
  let g = 0;
  while (reachable.has(g)) g++;
  return (memo[mask] = g);
}
let positions = 0,
  moves = 0;
for (let mask = 0; mask < 4096; mask++) {
  const row = mask.toString(2).padStart(12, "0");
  for (const board of [[row], [row.slice(0, 5), row.slice(5)]]) {
    positions++;
    assert.equal(K.value(board), oracle(parseInt(board.join("0"), 2)));
    const options = K.choices(board);
    assert.equal(
      options.length,
      (board.join("0").match(/1/g) || []).length +
        (board.join("0").match(/(?=11)/g) || []).length,
    );
    for (const { move, after } of options) {
      assert.equal(after, oracle(parseInt(K.play(board, move).join("0"), 2)));
      moves++;
    }
    if (K.value(board)) assert.equal(K.best(board).after, 0);
  }
}
assert.equal(K.legal(["101"], [0, 0, 2]), false);
assert.equal(K.legal(["1", "1"], [0, 0, 2]), false);
for (const act of K.acts.keys()) {
  const game = K.fresh(act);
  while (K.best(K.at(game))) game.moves.push(K.best(K.at(game)).move);
  assert.deepEqual(K.decode(JSON.stringify(game)), game);
}
for (const raw of [
  "null",
  "{}",
  "{",
  "x".repeat(12001),
  JSON.stringify({
    ...K.fresh(),
    moves: [
      [0, 0, 1],
      [0, 0, 1],
    ],
  }),
  JSON.stringify({ ...K.fresh(), act: -1 }),
])
  assert.throws(() => K.decode(raw));
console.log(
  "Whole-board oracle:",
  positions,
  "positions and",
  moves,
  "move values agree. Every nonzero position has a zero reply.",
);
console.log(
  "Fixed adjacency, six complete replay round trips and malformed input checks passed.",
);
console.log(
  "Opening nim-values:",
  K.acts.map((_, i) => K.value(K.initial(i))).join(", "),
);
let lines = 0,
  misses = 0;
for (const act of K.acts.keys()) {
  const initial = K.initial(act);
  assert.notEqual(
    K.value(initial),
    0,
    "A campaign opening must have a winning route.",
  );
  for (const { move } of K.choices(initial)) {
    const review = K.inspect(initial, move),
      child = K.play(initial, move);
    assert.deepEqual(initial, K.initial(act));
    assert.equal(review.after, K.value(child));
    if (review.missed) {
      misses++;
      assert.equal(K.value(K.play(initial, review.alternative)), 0);
    }
    const path = K.continuation(child),
      terminal = path.reduce(K.play, child);
    assert.equal(K.choices(terminal).length, 0);
    assert.equal(
      path.length % 2,
      review.after === 0 ? 0 : 1,
      "Continuation ends with the predicted winner.",
    );
    const game = K.fresh(act);
    game.moves.push(move, ...path);
    assert.equal(K.firstMiss(game), review.missed ? 1 : null);
    lines++;
  }
}
console.log(
  "Counterfactuals:",
  lines,
  "campaign opening moves played to blackout;",
  misses,
  "missed wins had a verified alternative.",
);
