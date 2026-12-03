'use strict';
const assert=require('node:assert/strict');
const E=require('../engine'),G=require('../game');
function action(a,b){return {from:E.square(a),to:E.square(b)}}
for(const [id,a,b,expected] of [
 ['beacon','e4','e7',[[36,'c7→c3'],[28,'']]],
 ['openlane','a5','b4',[[40,''],[38,'a2→a6']]],
]){
 const game=G.session(id),m=action(a,b);
 const before=JSON.stringify(G.pack(game));
 for(const shift of [false,true]){
  const branch=G.analyzeChoice(game,m,shift);
  assert.equal(JSON.stringify(G.pack(game)),before);
  const [n,key]=expected[Number(shift)];
  assert.equal(branch.tested,n);
  assert.deepEqual(branch.wins.map(G.moveKey),key?[key]:[]);
  // Replay full games through the public serialization and moves entry points.
  const projected=G.unpack(G.pack(game));
  G.apply(projected,m.from,m.to,shift);
  const observed=[];
  for(const r of E.all(projected.positions.at(-1))){
   for(const use of [false,true]){
    const replay=G.unpack(G.pack(projected));G.apply(replay,r.from,r.to,use);
    const end=replay.results.at(-1);
    if(end?.winner===2)observed.push([G.moveKey(r),use,end.why]);
   }
  }
  assert.deepEqual(branch.wins.flatMap(r=>r.choices.map(c=>[G.moveKey(r),c.shift,c.why])),observed);
  console.log(id,shift?'移标':'守标',n,'个完整回应，胜着',JSON.stringify(observed));
 }
}
const full=G.session(),cycle=[action('b8','h8'),action('a7','c7'),action('h8','b8'),action('c7','a7')];
for(const m of [...cycle,...cycle.slice(0,3)])G.apply(full,m.from,m.to,false);
let last=cycle.at(-1);
assert.deepEqual(G.analyzeChoice(full,last,false).end,{winner:0,why:'三次同局'});
assert.equal(G.analyzeChoice(full,last,true).end,null);
assert.equal(G.analyzeChoice(full,last,false).tested,0);
const single=G.session('single');assert.equal(G.analyzeChoice(single,action('c4','f4'),false).end.winner,1);
console.log('终局先于应手枚举；第三次同局只在守标分支生效；全部预演不改变真实棋谱');
