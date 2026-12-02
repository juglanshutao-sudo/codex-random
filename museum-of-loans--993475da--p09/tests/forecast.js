const assert=require('node:assert/strict');
const G=require('../game.js');

// A quarter change and the March due date reverse the immediate ranking in edition 0.
const feb=G.close(G.initial(0),null,null);
const before=JSON.stringify(feb);
const inverse=G.compareHang(feb,1,0);
assert.equal(JSON.stringify(feb),before);
assert.deepEqual(inverse.rows.map(r=>[r.turn,r.keep.gain,r.draft.gain,r.delta]),[
  [2,5,3,-2],[3,5,5,0],[4,1,5,4]
]);
assert.equal(inverse.delta,2);
assert.equal(inverse.rows[0].draft.returned[0].reason,'Early');
assert.equal(inverse.rows[1].keep.returned[0].reason,'On time');
assert.deepEqual(G.compareHang(G.restore(G.pack(feb)),1,0),inverse);

// Every branch's first score, final display and returns match a literal sequence of turns.
let cases=0;
for(const seed of [0,7,1847]){
  let state=G.initial(seed);
  while(state.turn<=12){
    const menu=G.offers(state);
    for(let pick=0;pick<menu.length;pick++)for(let at=0;at<6;at++){
      const forecast=G.compareHang(state,pick,at);
      assert.equal(forecast.rows.length,Math.min(3,13-state.turn));
      let keep=state,draft=state;
      forecast.rows.forEach((row,i)=>{
        keep=G.close(keep,null,null);
        draft=G.close(draft,i===0?pick:null,i===0?at:null);
        assert.deepEqual(row.keep,keep.history.at(-1));
        assert.deepEqual(row.draft,draft.history.at(-1));
      });
      assert.equal(forecast.delta,draft.total-keep.total);cases++;
    }
    state=G.close(state,state.turn%menu.length,state.turn%6);
  }
  assert.throws(()=>G.compareHang(state,0,1));
}
console.log(JSON.stringify({branches_checked:cases,edition:0,after_january:'keep',february:'Earthen Bowl at A1 replaces Evening Estuary',keep:inverse.keep,draft:inverse.draft,rows:inverse.rows.map(r=>({month:G.months[r.turn-1],keep:r.keep.gain,draft:r.draft.gain,delta:r.delta})),immutable:true,restored:true},null,2));
