const assert=require('node:assert/strict'),G=require('../game.js');
const plans=require('./strategies.js');
let s=G.initial(7);
assert.equal(G.focus(s),'Flora');
assert.deepEqual(G.tally(s,[{work:0,base:2},{work:1,base:2},null,null,{work:2,base:1},null]),{works:5,pairs:6,focus:0,links:[[0,1],[1,4]]});
assert.equal(G.tally({...s,turn:10},[{work:0,base:1},{work:4,base:1},{work:9,base:1},null,null,null]).focus,6);
const prev=G.project(s,0,0),t=G.close(s,0,0);
assert.equal(prev.fee,2);assert.equal(t.history[0].returned[0].reason,'Early');
assert.equal(s.wall[0].work,0);assert.deepEqual(t.total,prev.gain);
const pass=[[null,null],[null,null],[null,null]];
s=G.restore({v:1,seed:17,moves:pass});
assert.equal(s.turn,4);assert.equal(s.wall[0],null);assert.equal(s.history[2].shown[0].work,0);
assert.equal(s.history[2].returned[0].reason,'On time');assert.deepEqual(G.restore(G.pack(s)),s);
for(const seed of [0,7,17,213,1847,999999]){
  for(const policy of ['immediate','term-aware']){
    const run=plans(seed,policy),end=G.restore({v:1,seed,moves:run.moves});
    assert.equal(end.turn,13);assert.equal(end.wall.filter(Boolean).length,0);
    assert.equal(end.total,run.score);assert.deepEqual(G.restore(G.pack(end)),end);
    assert.equal(end.history.reduce((a,h)=>a+h.returned.length,0),2+run.moves.filter(m=>m[0]!==null).length);
    assert.throws(()=>G.close(end,null,null));
  }
}
for(const data of [{v:1,seed:-1,moves:[]},{v:1,seed:2,moves:[[4,1]]},{v:1,seed:2,moves:[[1,8]]},{v:0,seed:1,moves:[]},{v:1,seed:1,moves:[[null,2]]}])assert.throws(()=>G.restore(data));
assert.ok(plans(7,'term-aware').early>0);assert.ok(plans(17,'term-aware').score!==plans(17,'immediate').score);
console.log('Pass · scoring, orthogonal pairs, brief, fees, expiry, immutable previews, 12 policy replays, return conservation, terminal restore and invalid records');
