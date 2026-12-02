"use strict";
const assert = require("node:assert/strict");
const E = require("../engine"),
  J = require("../journal"),
  levels = require("../campaign");

// Different formulation: carry one seed at a time. Pick up another hand immediately
// when the last grain hits a previously occupied pit. Never bulk-distribute a lap.
function oracle(state, pit, dir) {
  const board = state.board.slice(),
    home = board.length - 1,
    total = E.sum(board);
  let hand = board[pit],
    pos = pit,
    drops = 0;
  board[pit] = 0;
  while (hand) {
    pos = dir === 1 ? (pos + 1) % board.length : pos === 0 ? home : pos - 1;
    hand--;
    board[pos]++;
    drops++;
    assert.equal(E.sum(board) + hand, total);
    // Locations advance continuously. Each full circuit adds a permanently banked seed.
    assert(
      drops <= (total + 1) * board.length,
      "a legal move cannot exceed this bound",
    );
    if (hand) continue;
    if (pos === home)
      return { outcome: board[home] === total ? "won" : "home", board };
    if (board[pos] === 1) return { outcome: "stranded", board };
    hand = board[pos];
    board[pos] = 0;
  }
}
let compared = 0,
  routeChecks = 0,
  uniqueReverse = [];
for (const level of levels) {
  const start = J.fresh(level).nodes[0].state,
    { root, graph } = E.analyse(start);
  const cert = E.certificate(start);
  assert(E.verify(cert));
  for (const { state, edges } of graph.values())
    for (const edge of edges) {
      const { pit, dir } = edge.action;
      const expected = oracle(state, pit, dir),
        actual = E.play(state, edge.action, true);
      assert.equal(actual.outcome, expected.outcome);
      assert.deepEqual(actual.state.board, expected.board);
      assert.equal(actual.state.turns, state.turns - (dir === -1 ? 1 : 0));
      actual.frames.forEach((frame) =>
        assert.equal(E.sum(frame.board) + frame.hand, E.sum(state.board)),
      );
      compared++;
    }
  if (level.turns) {
    assert.equal(E.analyse({ ...start, turns: 0 }).root.best, null);
    assert.equal(root.wins, 1);
    uniqueReverse.push(root.best.findIndex((a) => a.dir === -1) + 1);
  }
  const b = J.fresh(level);
  if (root.best) {
    for (const action of root.best) J.append(b, action);
    assert.equal(b.nodes[b.cursor].outcome, "won");
    assert.deepEqual(J.decode(J.encode(b), level), b);
    assert(!E.verify({ ...cert, moves: cert.moves.slice(0, -1) }));
    routeChecks++;
  } else {
    assert(cert.positions.length > 1);
    assert(!E.verify({ ...cert, positions: cert.positions.slice(0, -1) }));
    assert(!E.verify({ ...cert, positions: [] }));
  }
}
assert.deepEqual(uniqueReverse, [1, 2, 5]);
const b = J.fresh(levels[0]);
J.append(b, { pit: 2, dir: 1 });
b.cursor = 0;
J.append(b, { pit: 0, dir: 1 });
assert.equal(b.nodes[b.cursor].outcome, "stranded");
b.cursor = 0;
J.append(b, { pit: 2, dir: 1 });
assert.equal(b.cursor, 1);
assert.equal(b.nodes.length, 3);
assert.deepEqual(J.decode(J.encode(b), levels[0]), b);
assert.throws(() => J.decode({ ...J.encode(b), cursor: 91 }, levels[0]));
assert.throws(() =>
  J.decode({ moves: [[4, 0, 1]], cursor: 0, declared: false }, levels[0]),
);
assert.throws(() =>
  J.decode({ moves: [[0, 0, -1]], cursor: 0, declared: false }, levels[0]),
);
assert.throws(() =>
  J.decode({ moves: [], cursor: 0, declared: true }, levels[0]),
);
assert.throws(() =>
  E.play({ board: [1, 2, 3, 0], turns: 0 }, { pit: 3, dir: 1 }),
);
assert.throws(() =>
  E.play({ board: [1, 2, 3, 0], turns: 0 }, { pit: 0, dir: -1 }),
);
console.log(
  JSON.stringify(
    {
      campaign: levels.length,
      oracleCompared: compared,
      verifiedHarvests: routeChecks,
      provedImpossible: levels.length - routeChecks,
      uniqueReverseTurnNumbers: uniqueReverse,
      branchRoundtrip: true,
    },
    null,
    2,
  ),
);
