import assert from 'node:assert/strict';
import {advance,choose,decode,encode,legal,replay,side} from '../engine.mjs';
import {analyze,lessons} from '../study.mjs';
const expected=[
  ['turn',2,'four','tilt',1],
  ['trap',1,'four','tilt',1],
  ['cross',4,'double','tilt',0],
  ['cross',3,'four','drop',1]
];
for(const [id,oneBased,reason,phase,winner] of expected) {
  const state=replay(decode(lessons[id].code)), snapshot=JSON.stringify(state);
  const result=analyze(state,oneBased-1);
  assert.equal(result.next.outcome.reason,reason);
  assert.equal(result.next.outcome.phase,phase);
  assert.equal(result.next.outcome.winner,winner);
  assert.equal(state.board[result.dropIndex],0);
  assert.equal(result.next.dropped[result.dropIndex],state.count+1);
  assert.equal(result.next.board[result.finalIndex],state.count+1);
  assert.equal(result.shifted,result.next.dropped.filter((token,i)=>token && result.next.board[i]!==token).length);
  assert.equal(JSON.stringify(state),snapshot);
}
let total=0,immediateReplies=0;
for(const {code} of Object.values(lessons)){
 const moves=decode(code),state=replay(moves),snapshot=JSON.stringify(state),beforeChoice=choose(state,'club');
 for(const lane of legal(state)){
   const forecast=analyze(state,lane),committed=advance(state,lane);
   assert.deepEqual(forecast.next,committed);
   assert.deepEqual(encode([...moves,lane]),code+(lane+1));
   const replyPlayer=side(committed.count+1);
   const replyWins=legal(committed).filter(l=>advance(committed,l).outcome?.winner===replyPlayer).sort((a,b)=>a-b);
   assert.deepEqual(forecast.replyWins,replyWins);
   total++;immediateReplies+=replyWins.length;
 }
 assert.equal(JSON.stringify(state),snapshot);assert.equal(beforeChoice,choose(state,'club'));
}
assert.ok(immediateReplies>0);
console.log(JSON.stringify({hand_checked_decisions:4,all_legal_decisions:total,immediate_reply_wins:immediateReplies,read_only:true}));
