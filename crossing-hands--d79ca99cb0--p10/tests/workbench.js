"use strict";
const assert=require("node:assert/strict");
const H=require("../engine.js"), S=require("../score.js"), levels=require("../levels.js");
let paths=0,events=0;
function verify(l,plan){
  const states=H.trace(l,plan), saved=JSON.stringify(states);
  const beats=S.beats(l,plan,states);
  assert.equal(JSON.stringify(states),saved);
  assert.equal(beats[0].kind,"departure");
  let previous=beats[0];
  for(const e of beats.slice(1)){
    assert.equal(e.card,plan[e.leg-1]);
    if(e.kind==="exchange"){
      assert.deepEqual(e.before,previous.load);assert.deepEqual(e.load,[previous.load[1],previous.load[0]]);
      assert.deepEqual(e.progress,previous.progress);
    }else{
      assert.deepEqual(e.load,states[e.leg].load);assert.deepEqual(e.pos,states[e.leg].pos);
      assert.deepEqual(e.progress,states[e.leg].progress);
    }
    previous=e;
  }
  const firstWin=states.findIndex(H.solved);
  assert.equal(previous.leg,firstWin<0?plan.length:firstWin);
  paths++;events+=beats.length;
}
for(const l of levels){
  // Every legal prefix through four cards, plus every full winning program.
  function visit(prefix) {
    verify(l,prefix);
    if(prefix.length===Math.min(l.deck.length,4))return;
    l.deck.forEach((_,i)=>{if(!prefix.includes(i))visit([...prefix,i]);});
  }
  visit([]);
  H.enumerate(l).wins.forEach(plan=>verify(l,plan));
}
verify(levels[0],[1,0,2]);
console.log({paths,events,property:"ownership, progress, departure/arrival, source immutability and early completion: PASS"});
