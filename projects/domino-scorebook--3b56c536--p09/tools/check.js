const fs = require("node:fs");
const assert = require("node:assert/strict");
const E = require("../engine.js");
const sample = require("../evidence/probe.json");
const summary = [];
for(const board of E.boards){
  const expected = sample.deals[board.rack.length];
  assert.deepEqual(board.rack,expected.rack);
  assert.deepEqual(board.seed,expected.seed);
  const outcomes = [];
  function visit(state){
    const choices=E.moves(state);
    const prefix=state.history.map(m=>[m.tile,m.side]);
    const branches=E.compareMoves(state);
    assert.equal(branches.length,choices.length);
    for(const row of branches){
      const route=[...prefix,[row.tile,row.side]];
      const matching=expected.terminal_histories.filter(h=>
        route.every(([tile,side],i)=>h.moves[i]?.[0]===tile && h.moves[i]?.[1]===side));
      assert.equal(row.best,Math.max(...matching.map(h=>h.score)));
      assert.equal(row.loss,Math.max(...branches.map(m=>m.best))-row.best);
    }
    const open=E.ends(state);
    for(let i=1;i<state.chain.length;i++)assert.equal(state.chain[i-1].pips[1],state.chain[i].pips[0]);
    const burned=state.history.filter(m=>m.burned).length;
    assert.equal(state.slots.filter(s=>s==="burned").length,burned);
    assert.equal(state.slots.filter(s=>s==="played").length,state.history.length);
    if(!choices.length){
      assert.equal(state.slots.some((s,i)=>s==="live"&&open.some(end=>board.rack[i].includes(end))),false);
      const read=E.readReplay(E.writeReplay(state));
      assert.deepEqual(read,state);
      outcomes.push({score:state.score,moves:state.history.map(m=>[m.tile,m.side,m.burned,m.gain])});
    }
    for(const move of choices)visit(E.play(state,move));
  }
  visit(E.start(board));
  assert.deepEqual(outcomes,expected.terminal_histories);
  const best=E.solve(E.start(board));
  assert.equal(best.score,expected.best.score);
  assert.equal(E.replay(board,best.line).score,best.score);
  assert(expected.lower.score<best.score);
  summary.push([board.id,outcomes.length,best.score,expected.greedy.score]);
}
const start=E.start(E.boards[0]);
assert.equal(E.preview(start,{tile:"A",side:"L"}).burned,"B");
assert.equal(E.preview(start,{tile:"A",side:"R"}).burned,"E");
const after=E.play(start,{tile:"A",side:"R"});
assert.throws(()=>E.play(after,{tile:"E",side:"L"}),/burned/);
assert.throws(()=>E.play(after,{tile:"A",side:"R"}),/played/);
for(const invalid of ["{","null",'{"version":2}','{"version":1,"board":"missing","moves":[]}','{"version":1,"board":"opening","moves":[null]}']){
  assert.throws(()=>E.readReplay(invalid));
}
const final=sample.deals[9], topOpening=Math.max(...final.terminal_histories.map(h=>h.moves[0][3]));
const ceiling=Math.max(...final.terminal_histories.filter(h=>h.moves[0][3]===topOpening).map(h=>h.score));
assert(ceiling < final.best.score);
console.log("Chapter / terminal histories / optimum / greedy",summary);
console.log("Best final score after a highest-gain first action:",ceiling);
