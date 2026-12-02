'use strict';
const assert=require('node:assert/strict');
const E=require('../rules.js'), oracle=require('../evidence/v0.json');
const original=E.start();
for (const example of oracle.openings) {
  const s=E.sow(original, example.origin);
  assert.deepEqual(s.path,example.path); assert.deepEqual(s.board,example.board); assert.equal(s.take,example.take);
}
assert.equal(original.board.reduce((a,b)=>a+b),20);
const around=E.sow({...original,board:[17,0,1,0,0,1,0,1]},0);
assert.deepEqual(around.path,[1,2,3,4,5,6,7,0,1,2,3,4,5,6,7,0,1]);
assert.throws(()=>E.move(original,0,0));
assert.throws(()=>E.replay(1,[[null,-1]]));
const replies=oracle.openings.map(o=>E.bot(E.move(original,o.origin,-1)));
assert.ok(new Set(replies.map(x=>x.pit)).size>1);
let games=0, won=[0,0,0], contracts=0;
for(let seed=1;seed<=24;seed++) for(let seat=0;seat<2;seat++){
  let s=E.start(seed), actions=[];
  while(s.turn<16){
    const a=E.bot(s,s.turn%2===seat?2:1);
    s=E.move(s,a.pit,a.slot); actions.push([a.pit,a.slot]);
    assert.ok(s.stock.flat().every(v=>v>=0)); assert.ok(s.board.every(n=>n>=0));
    const total=[...s.board,...s.stock.flat(),...s.spent].reduce((a,b)=>a+b,0);
    assert.equal(total,20); assert.ok(s.market.every(id=>E.orders[id]));
  }
  assert.deepEqual(E.replay(seed,actions),s);
  assert.throws(()=>E.move(s,0,-1));
  const diff=E.score(s,seat)-E.score(s,1-seat); won[diff>0?0:diff===0?1:2]++;
  contracts+=s.log.filter(a=>a.id!==null).length;
  games++;
}
console.log(JSON.stringify({openingsVerified:8,multiLap:true,replyPits:replies.map(a=>E.label(a.pit)),
  pairedGames:games,depthTwoVsOne:{wins:won[0],draws:won[1],losses:won[2]},contracts,
  conservationEveryTurn:true,replayEveryGame:true},null,2));
