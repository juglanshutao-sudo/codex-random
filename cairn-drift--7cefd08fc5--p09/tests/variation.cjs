const assert=require("node:assert/strict");
const C=require("../engine");

// Enumerate terminal scores with no search cache and no reliance on solve/bestReplies.
function value(state) {
  if (state.passes===2) {
    const score=C.scores(state.board);
    return score.W-score.B;
  }
  const values=C.actions(state).map(move=>value(C.step(state,move).state));
  return state.turn==="W"?Math.max(...values):Math.min(...values);
}
const report={};
for (const study of Object.keys(C.studies)) {
  const root=C.create(study), queue=[{state:root,moves:[]}],visited=new Set(),memo=new Map();
  let branches=0,plies=0;
  for (let j=0;j<queue.length;j++) {
    const {state,moves}=queue[j],key=JSON.stringify(state);
    if (visited.has(key)) continue;
    visited.add(key);
    for (const first of C.actions(state)) {
      const frames=C.variation(state,first,memo);
      const exact=value(C.step(state,first).state);
      assert.deepEqual(frames[0].move,first);
      let current=state;
      const replay=[...moves];
      for(const [i,frame] of frames.entries()){
        assert.equal(frame.actor,current.turn);
        const checked=C.step(current,frame.move);
        assert.deepEqual(frame.state,checked.state);
        assert.deepEqual(frame.lost,checked.lost);
        if(i>0) {
          const options=C.actions(current);
          const optimal=options.filter(move=>value(C.step(current,move).state)===value(current));
          assert.deepEqual(C.bestReplies(current,memo),optimal);
          assert.deepEqual(frame.move,optimal[0]);
        }
        current=checked.state;
        replay.push(frame.move);
        assert.deepEqual(C.readReplay({format:"cairn-drift/1",study,moves:replay}).state,current);
        assert.equal(value(current),exact);
      }
      assert.equal(current.passes,2);
      queue.push({state:frames[0].state,moves:[...moves,first]});
      branches++;plies+=frames.length;
    }
  }
  report[study]={states:visited.size,startingBranches:branches,verifiedFrames:plies};
}
const reference=C.create("fork");
const examples=Object.fromEntries(["C2","D3"].map(loc=>[loc,C.variation(reference,["C3",loc]).map(f=>({
  actor:f.actor,move:f.move,lost:Object.keys(f.lost).sort(),score:C.scores(f.state.board)}))]));
assert.deepEqual(examples.C2.map(row=>row.move),[["C3","C2"],["D3","E2"],["D4","E3"],null,null]);
assert.deepEqual(examples.D3.at(-1).score,{W:6,B:0});
assert.deepEqual(examples.C2.at(-1).score,{W:2,B:3});
console.log(JSON.stringify({report,examples},null,2));
