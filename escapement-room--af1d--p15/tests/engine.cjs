"use strict";
const assert = require("node:assert/strict");
const {levels, defaults, normalize, simulate, judge} = require("../engine.js");
const expected = [
  "A4 A8 A12", "A2-4 A6-8 A10-12", "B3 A4 B6 A8 B9 A12 B12",
  "A2 A6 B6 A10 A14 B14", "A6 A9 B9 A12 A15 B15 A21 A24 B24"
];
function* combinations(level, cfg = defaults(level), i = 0) {
  if (i === level.wheels.length) {
    for (const route of level.routes) yield {...cfg, route};
    return;
  }
  for (const r of level.wheels[i].ratios) for (const p of level.wheels[i].phases) {
    cfg.ratios[i] = r;
    cfg.phases[i] = p;
    yield* combinations(level, cfg, i + 1);
  }
}
const distributions = [];
for (const [i, level] of levels.entries()) {
  assert.equal(level.goals.map(g => g.bell + (g.early === g.due ? g.due : g.early + "-" + g.due)).join(" "), expected[i]);
  assert.equal(judge(level.goals, simulate(level, defaults(level)).events).stars, 0);
  const scores = [0,0,0,0];
  for (const config of combinations(level)) {
    const run = simulate(level, config);
    assert.deepEqual(run, simulate(level, config));
    assert.ok(run.frames.length === level.ticks);
    for (const frame of run.frames) for (const [j, s] of frame.stages.entries()) {
      assert.equal(s.input, j === 0 || config.route === "master" || frame.stages[0].strike);
      assert.equal(s.strike, s.open && s.release);
      if (!s.input) assert.equal(s.release, false);
    }
    scores[judge(level.goals, run.events).stars]++;
  }
  assert.ok(scores[3] > 0);
  distributions.push(scores);
  console.log(level.title, scores, "(fail / one / two / three stars)");
}
assert.deepEqual(distributions[1],[1,1,1,1]);
const level = levels[3];
const cascade = simulate(level, {route:"brass", ratios:[2,2],phases:[0,0]});
assert.equal(cascade.frames[3].stages[0].release,true);
assert.equal(cascade.frames[3].stages[0].strike,false);
assert.equal(cascade.frames[3].stages[1].input,false);
assert.deepEqual(cascade.events.filter(s => s.bell === "B").map(s => s.tick),[6,14]);
const target = [{bell:"A",early:3,due:4}];
for (const [events,reason] of [
  [[], "missing"], [[{bell:"B",tick:4}], "bell"], [[{bell:"A",tick:2}], "early"],
  [[{bell:"A",tick:5}], "late"], [[{bell:"A",tick:4},{bell:"B",tick:4}], "extra"]
]) assert.equal(judge(target,events).reason,reason);
assert.deepEqual(normalize(level,{route:"?",ratios:["2",-2],phases:[99,null]}), defaults(level));
console.log("Frozen score, solvability, routing, gate rejection, verdict and deterministic replay checks passed.");
