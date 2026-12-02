"use strict";
const assert = require("node:assert/strict");
const E = require("../engine");
let boards = 0,
  actions = 0,
  relays = 0,
  dead = 0,
  closed = 0,
  longest = 0;
for (let a = 0; a < 4; a++)
  for (let b = 0; b < 4; b++)
    for (let c = 0; c < 4; c++)
      for (let d = 0; d < 4; d++) {
        const state = { board: [a, b, c, d, 0], turns: 0 };
        const total = E.sum(state.board);
        if (!total) continue;
        boards++;
        const proof = E.certificate(state);
        assert(E.verify(proof));
        closed += Number(proof.type === "closed");
        for (const action of E.choices(state)) {
          const r = E.play(state, action, true);
          actions++;
          assert.equal(E.sum(r.state.board), total);
          r.frames.forEach((f) => assert.equal(E.sum(f.board) + f.hand, total));
          assert(r.outcome !== "cycle");
          longest = Math.max(longest, r.legs.length);
          if (r.legs.length > 1) relays++;
          if (r.outcome === "stranded") dead++;
        }
      }
console.log(
  JSON.stringify({ boards, actions, relays, dead, closed, longest }, null, 2),
);
