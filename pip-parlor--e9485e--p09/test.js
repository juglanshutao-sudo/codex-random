'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs');
const G=require('./game.js');
for(let f=1;f<=6;f++) {
  assert.equal(G.scoreColumn([f,f,f]),9*f);
  for(let v=1;v<=6;v++) for(let w=1;w<=6;w++) {
    const a=[f,v,w], expected=a.reduce((s,n)=>s+n*a.filter(y=>y===n).length,0);
    assert.equal(G.scoreColumn(a),expected);
  }
}
const starting=G.initial('study');
assert.deepEqual(G.scores(starting),[26,40]);
for(const [lane,score] of [[0,[46,40]],[1,[30,24]],[2,[30,40]]])
  assert.deepEqual(G.scores(G.place(starting,0,4,lane)),score);
assert.deepEqual(G.scores(starting),[26,40]);
let terminal=0;
for(let side=0;side<2;side++) for(let open=0;open<3;open++) for(let face=1;face<=6;face++) {
  const pos=[[[1,2,3],[1,2,3],[1,2,3]],[[4,4],[5,5],[6,6]]];
  pos[0][open].pop();
  if(side)pos.reverse();
  assert.deepEqual(G.legal(pos[side]),[open]);
  const finish=G.place(pos,side,face,open);
  assert.ok(G.full(finish));assert.equal(finish[1-side][open].filter(n=>n===face).length,0);
  assert.throws(()=>G.place(finish,1-side,1,0));terminal++;
}
function play(seed,mode='duel') {
  const rec=G.newRecord(mode,seed);
  let pos=G.initial(mode);
  while(!G.full(pos)) {
    const ply=rec.moves.length,side=ply%2, face=G.faceAt(rec,ply);
    const choices=G.legal(pos[side]);
    const lane=side?G.computer(pos,face):choices[0];
    pos=G.place(pos,side,face,lane);rec.moves.push(lane);
    assert.ok(ply<1000);
  }
  assert.deepEqual(G.at(G.validate(rec)),pos);
  assert.throws(()=>G.validate({...rec,moves:[...rec.moves,0]}));
  return rec;
}
for(let seed=0;seed<25;seed++)play(seed);
const example=play(111);
assert.deepEqual(G.scores(G.at(example)),[36,28]);
assert.equal(example.moves.length,19);
assert.deepEqual(example,JSON.parse(fs.readFileSync(__dirname+'/evidence/example.json','utf8')));
for(let i=0;i<=example.moves.length;i++) {
  const pos=G.at(example,i), a=pos.map(board=>board.flatMap(col=>col.map(v=>v*col.filter(other=>other===v).length)).reduce((x,y)=>x+y,0));
  assert.deepEqual(G.scores(pos),a);
}
assert.throws(()=>G.validate({version:1,mode:'duel',seed:-1,moves:[]}));
assert.throws(()=>G.validate({version:1,mode:'study',seed:42,moves:[]}));
assert.throws(()=>G.validate({version:1,mode:'duel',seed:111,moves:[3]}));
assert.throws(()=>G.validate({version:1,mode:'duel',seed:111,moves:[0,(example.moves[1]+1)%3]}));
console.log('216 three-die scores, '+terminal+' one-vacancy terminal continuations, 25 seeds, invalid saves and full 19-ply replay passed.');
console.log('Seed 111 | plies '+example.moves.length+' | totals '+G.scores(G.at(example)).join('–'));
