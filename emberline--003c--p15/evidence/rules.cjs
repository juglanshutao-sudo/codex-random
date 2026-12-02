const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const E = require("../engine.js");
const fixture = {map:["*.......","........","........","........","....1.2.","....3..."],turns:["NE","SE"],stock:1,goal:3};
const initial=E.start(fixture);
assert.deepEqual(E.forecast(fixture,initial),[1]); // North clips at the board edge.
const next=E.step(fixture,initial);
assert.equal(next.cells[0],"x");
assert.equal(next.cells[1],"*");
assert.equal(next.cells[2],"."); // No same-turn chain reaction.
assert.deepEqual(E.forecast(fixture,next),[2,9]);
assert.equal(initial.cells[0],"*"); // Replay roots stay immutable.
const quiet=E.step(fixture,initial,1);
assert.equal(quiet.stock,0);
assert.equal(quiet.cells[1],"=");
assert.ok(E.result(fixture,quiet).won);
assert.throws(()=>E.step(fixture,quiet));
assert.throws(()=>E.step(fixture,initial,0));
assert.throws(()=>E.replay(fixture,["Z9"]));
assert.throws(()=>E.replay(fixture,["E5"])); // Sites cannot become barriers.
const collision={...fixture,map:["........",".*......","*.......","........","....1.2.","....3..."],turns:["SE"]};
assert.equal(E.forecast(collision,E.start(collision)).filter(i=>i===17).length,1);
const witnesses=fs.readFileSync(path.join(__dirname,"baselines.jsonl"),"utf8").trim().split("\n").map(JSON.parse);
for(const [i,{noAction,witness}] of witnesses.entries()){
  const l=E.levels[i],s=E.replay(l,witness.moves);
  assert.deepEqual(E.result(l,s),{saved:witness.saved,ended:true,won:true,score:witness.score});
  assert.equal(noAction.won,false);
}
console.log("Rules verified: edges, simultaneous spread, immutable state, barrier legality, convergent fronts, early finish, malformed moves, campaign witnesses.");
const l=E.levels[0], loss=E.debrief(l,[null,null,null]);
assert.equal(loss.sites.find(s=>s.name==="Cabin").lostOn,3);
assert.equal(loss.forest,23);
assert.equal(loss.score,229);
const win=E.debrief(l,witnesses[0].witness.moves);
assert.equal(win.sites.filter(s=>s.lostOn===null).length,3);
assert.equal(win.forest,25);
assert.equal(win.score,325);
console.log("Counterfactual debrief verified against both histories: D3 falls on turn three only in the no-barrier patrol.");
