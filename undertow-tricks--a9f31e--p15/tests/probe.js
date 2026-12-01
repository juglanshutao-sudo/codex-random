const assert=require("node:assert/strict");
const R=require("../engine.js"), AI=require("../pilot.js");
const out={deals:0,tricks:0,changedLead:0,decisionPoints:0,terminalReplays:0};
for(let i=0;i<36;i++){
  const s=R.create("probe-"+i);
  while(s.phase!=="end"){
    if(s.phase!=="play"){R.act(s,"next");continue;}
    const o=R.observe(s,s.turn), move=AI.choose(o);
    assert(!("seed" in o || "hands" in o || "contracts" in o));
    assert(R.legal(o.hand,o.lead[0]).includes(move));
    assert(s.hands[1-s.turn].every(c=>AI.possible(o).includes(c)));
    if(!o.lead.length && o.hand.length>1){
      out.decisionPoints++;
      const alternatives=[0,1,2].filter(n=>n!==o.contract);
      if(alternatives.some(contract=>AI.choose({...o,contract})!==move))out.changedLead++;
    }
    R.act(s,move);
  }
  assert.equal(new Set(s.history.flatMap(t=>t.cards)).size,24);
  assert.deepEqual(R.replay(R.record(s)),s);
  out.tricks+=s.history.length;out.deals++;out.terminalReplays++;
}
assert(out.changedLead>0);
console.log(JSON.stringify(out,null,2));
