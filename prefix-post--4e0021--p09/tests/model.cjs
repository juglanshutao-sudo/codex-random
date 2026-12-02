"use strict";
const assert = require("node:assert/strict"),
  fs = require("node:fs"),
  path = require("node:path");
const P = require("../engine");
let positions = 0,
  campaigns = 0,
  differs = 0;
const finishes = { win: 0, loss: 0, draw: 0 };
function audit(s) {
  const codes = [...s.leaves.map((l) => l.code), ...s.sent.map((m) => m.code)];
  assert.equal(new Set(codes).size, codes.length);
  for (const a of codes)
    for (const b of codes) if (a !== b) assert(!b.startsWith(a));
  assert.equal(
    codes.reduce((x, c) => x + 2 ** (P.OFFICES[s.chapter].depth - c.length), 0),
    2 ** P.OFFICES[s.chapter].depth,
  );
  for (const m of s.sent) {
    const o = s.deck[m.order - 1];
    assert(o.district === "*" || m.code.startsWith(o.district));
  }
  const totals = [0, 0];
  for (const r of s.log) {
    if (r.action.mode !== "pass") {
      const o = s.deck[r.action.id - 1];
      totals[r.actor] += o.fee - o.frequency * r.code.length;
    }
  }
  assert.deepEqual(s.scores, totals);
  positions++;
}
function oracle(s, d, p) {
  if (!d || P.ended(s)) return s.scores[p] - s.scores[1 - p];
  const values = P.legal(s).map((m) => oracle(P.apply(s, m), d - 1, p));
  return (P.seat(s) === p ? Math.max : Math.min)(...values);
}
for (let i = 0; i < 36; i++) {
  const legs = [];
  for (let c = 0; c < 3; c++) {
    let s = P.start(`CAL-${i}`, c);
    assert.deepEqual(s, P.start(`CAL-${i}`, c));
    audit(s);
    while (!P.ended(s)) {
      const ms = P.legal(s);
      let a;
      if (s.tick % 2 === 1) a = P.choose(s);
      else if (i % 3 === 0) a = P.choose(s, 1);
      else if (i % 3 === 1) a = ms[(i * 13 + s.tick * 7) % ms.length];
      else a = P.choose(s, 2);
      if (i < 5 && s.tick < 3) {
        assert.equal(
          oracle(P.apply(s, P.choose(s, 2)), 1, P.seat(s)),
          oracle(s, 2, P.seat(s)),
        );
      }
      if (s.tick % 2 === 1 && P.key(P.choose(s, 1)) !== P.key(P.choose(s, 2)))
        differs++;
      const prev = JSON.stringify(s);
      const ns = P.apply(s, a);
      assert.equal(JSON.stringify(s), prev);
      s = ns;
      audit(s);
    }
    legs.push(s);
    assert.throws(() => P.apply(s, { mode: "pass" }));
  }
  assert.deepEqual(P.restore(JSON.parse(JSON.stringify(P.pack(legs)))), legs);
  const d = legs.reduce((d, s) => d + s.scores[0] - s.scores[1], 0);
  finishes[d === 0 ? "draw" : d > 0 ? "win" : "loss"]++;
  campaigns++;
}
const opening = P.start("BRACKEN-17");
const branch = P.legal(opening).find((m) => m.mode === "branch");
const one = P.apply(opening, branch),
  held = branch.code + "1";
assert(!P.legal(one).some((a) => a.code === held));
const two = P.apply(one, { mode: "pass" });
assert(P.legal(two).some((a) => a.code === held));
const three = P.apply(two, { mode: "pass" });
assert(
  P.usable(
    three,
    three.leaves.find((l) => l.code === held),
  ),
);
for (const invalid of [
  null,
  {},
  { ...P.pack([opening]), seed: " " },
  { ...P.pack([opening]), legs: [[{ mode: "direct", id: 999, code: "1" }]] },
  { ...P.pack([opening]), legs: [[], []] },
])
  assert.throws(() => P.restore(invalid));
const tied = Array.from({ length: 3 }, (_, c) => {
  let s = P.start("ALL PASS", c);
  while (!P.ended(s)) s = P.apply(s, { mode: "pass" });
  return s;
});
assert(tied.every((s) => s.scores[0] === s.scores[1]));
// Choose a readable full campaign with both kinds of service, in addition to the study above.
const demo = Array.from({ length: 3 }, (_, c) => {
  let s = P.start("BRACKEN-17", c);
  while (!P.ended(s)) {
    let a = P.choose(s);
    if (s.tick < 4 && s.tick % 2 === 0)
      a = P.legal(s).find((m) => m.mode === "branch") || a;
    s = P.apply(s, a);
  }
  return s;
});
if (process.argv.includes("--write-demo"))
  fs.writeFileSync(
    path.join(__dirname, "../evidence/sample-edition.json"),
    JSON.stringify(P.pack(demo), null, 2) + "\n",
  );
assert.deepEqual(
  P.restore(
    JSON.parse(
      fs.readFileSync(
        path.join(__dirname, "../evidence/sample-edition.json"),
        "utf8",
      ),
    ),
  ),
  demo,
);
assert(differs > 0);
assert(finishes.win && finishes.loss);
console.log(
  JSON.stringify(
    {
      campaigns,
      positions,
      heuristicDisagreements: differs,
      finishes,
      allPassDraw: true,
      sample: demo.map((s) => ({ turns: s.tick, scores: s.scores })),
      invariants:
        "prefix, capacity, district, independent profits, deadlines via legal replay, immutable moves, portable all-office round trip",
      horizon2:
        "compared with exhaustive independent minimax on opening positions",
    },
    null,
    2,
  ),
);
