const assert=require('node:assert/strict');
const G=require('../engine.js');
assert.deepEqual(G.options(16,[6,2,3]),[[6]]);
assert.deepEqual(G.options(16,[6,26,2,3]),[[6],[26]]);
assert.deepEqual(G.options(17,[0,2,3,4,6]),[[0,2,3],[0,6],[2,4]]);
assert.deepEqual(G.options(0,[12,13]),[[]]);
assert.equal(G.prime([6,15,20,34]).value,70);
assert.equal(G.prime([6,15,20]).value,null);
const tied=G.score({pile:[[6,15,25,36],[5,16,26,35]],sweeps:[[],[]]});
assert.deepEqual(tied.points,[[0,0,1,0,0],[0,0,0,0,0]]);
const short={stock:[],hands:[[],[22]],pile:[[],[]],table:[2],turn:1,last:0,sweeps:[[],[]],history:[]};
assert.equal(G.play(short,22,[2]).sweep,false);
const left={stock:[],hands:[[],[22]],pile:[[],[]],table:[9],turn:1,last:0,sweeps:[[],[]],history:[]};
assert.deepEqual(G.play(left,22,[]).leftovers,[9,22]);
assert.deepEqual(left.pile[0],[9,22]);
console.log('Exact singles, three competing sums, discard, prime=70, missing suit, ties, final sweep and leftovers: PASS');
for (let i=0;i<120;i++){
  const s=G.start('quay-'+i);
  function check(){assert.deepEqual([...s.table,...s.stock,...s.hands.flat(),...s.pile.flat()].sort((a,b)=>a-b),Array.from({length:40},(_,i)=>i));}
  check();
  while(!s.done){ const m=G.choose(G.visible(s)); G.play(s,m.card,m.take); check(); }
  assert.equal(s.history.length,36); assert.deepEqual(G.replay(G.record(s)),s);
}
assert.throws(()=>G.replay({format:"sette-sweep/1",seed:"X",moves:[{card:99,take:[]}]}),/第 1 手/);
console.log('120 seeded full deals; 4,320 moves checked for 40-card conservation; 120 exact full replays: PASS');
