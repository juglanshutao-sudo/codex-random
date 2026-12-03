"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),G=require("./engine.js");
const fixtures=JSON.parse(fs.readFileSync(path.join(__dirname,"evidence","positions.json")));
const counts={};
function check(s,name) {
  const result=G.analyze(s), p=s.moves.length%2;
  let branches=0;
  // Check every reply to every offer, including each feasible player's seal.
  for(const a of result.actions) for(const [i,c] of a.offer.entries()){
    const trace=G.variation(s,a,c,result.horizon);
    assert.equal(trace.line.length,result.horizon);
    assert.equal(trace.margin,s.scores[p]-s.scores[1-p]+a.replies[i]);
    const clone=G.load(G.record(s,"local"));
    for(const m of trace.line){
      G.apply(clone,m);
      assert.equal(clone.moves.at(-1).faces.length,m.gain);
    }
    assert.deepEqual(clone.scores,trace.scores);
    branches++;
  }
  counts[name]={horizon:result.horizon,exact:result.exact,branches};
}
for(const [i,f] of fixtures.entries()) check(G.load(f.opening),"midgame_"+(i+1));
check(G.setup(7),"large_opening");
const match=JSON.parse(fs.readFileSync(path.join(__dirname,"evidence","match.json")));
check(G.load(match,4),"replay_both_seals_spent");
console.log(JSON.stringify(counts,null,2));
