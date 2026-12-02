import assert from "node:assert/strict";
import {
  start,
  advance,
  mass,
  wins,
  score,
  possible,
  replay,
} from "../model.mjs";
const actions = [
  "pump0",
  "pump1",
  "harvest",
  "ship0",
  "ship1",
  "ship2",
  "rest",
];
function beam(seed) {
  let states = [start(seed)],
    best = states[0];
  const weight = (g) =>
    score(g) +
    g.orders.filter(Boolean).length * 12 +
    Math.min(g.stock, 7) * 4 +
    Math.min(g.ponds[2].s, 7) * 2 +
    g.ponds[2].d * 0.4;
  for (let d = 0; d < 12; d++) {
    const candidates = new Map();
    for (const g of states)
      for (const a of actions) {
        if (!possible(g, a)) continue;
        const n = advance(g, a);
        assert.ok(Math.abs(mass(n) - mass(start(seed))) < 1e-7);
        assert.ok(
          n.ponds.every((p) => p.s >= -1e-8 && p.d >= -1e-8 && p.w >= 0),
        );
        if (
          Number(wins(n)) * 200 + score(n) >
          Number(wins(best)) * 200 + score(best)
        )
          best = n;
        const key = [
          n.orders.join(""),
          n.stock,
          ...n.ponds.flatMap((p) => [p.w, p.s, p.d].map((v) => v.toFixed(1))),
        ].join("/");
        candidates.set(key, n);
      }
    states = [...candidates.values()]
      .sort((a, b) => weight(b) - weight(a))
      .slice(0, 600);
  }
  const acts = best.history.map((h) => h.act);
  assert.deepEqual(replay(seed, acts), best);
  return { seed, score: score(best), won: wins(best), actions: acts };
}
for (const seed of ["ALBA", "TIDE", "SEL", "MARSH", "NOON", "MIST"]) {
  const result = beam(seed);
  console.log(JSON.stringify(result));
  assert.ok(result.won);
}
const idle = replay("ALBA", Array(12).fill("rest"));
assert.ok(idle.done && !wins(idle));
assert.equal(advance(idle, "rest"), null);
assert.equal(possible(start(), "ship0"), false);
console.log(
  "PASS: mass conservation, legal actions, six deterministic winning campaigns, idle loss, and terminal lock.",
);
