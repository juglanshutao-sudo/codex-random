'use strict';
const assert = require('node:assert/strict');
const Q = require('../engine.js');

// Enumerate collinear source/target pairs and use union–find for open sets.
// Neither the production ray traversal nor its flood-fill is called here.
function oracle(board,w) {
  const root = board.map((_,i)=>i);
  const find = i => i === root[i] ? i : (root[i] = find(root[i]));
  const votes = board.map(()=>[0,0,0]), groups = new Map(), score = [0,0,0];
  for (let i=0;i<board.length;i++) if (board[i]===0) {
    if (i%w>0 && board[i-1]===0) root[find(i)] = find(i-1);
    if (i>=w && board[i-w]===0) root[find(i)] = find(i-w);
    for (let j=0;j<board.length;j++) if (board[j]>0) {
      let step;
      if (Math.floor(i/w)===Math.floor(j/w)) step = Math.sign(j-i);
      else if (i%w===j%w) step = w*Math.sign(j-i);
      else continue;
      let clear = true;
      for (let k=i+step;k!==j;k+=step) if (board[k]!==0) clear=false;
      if (clear) votes[i][board[j]]++;
    }
  }
  board.forEach((v,i) => {
    if (v!==0) return;
    const id=find(i);
    if (!groups.has(id)) groups.set(id,[]);
    groups.get(id).push(i);
  });
  const partition = [];
  for (const g of groups.values()) {
    const red=g.reduce((s,i)=>s+votes[i][1],0), blue=g.reduce((s,i)=>s+votes[i][2],0);
    score[red===blue ? 0 : red>blue ? 1 : 2] += g.length;
    partition.push(g.join(','));
  }
  return {score,votes,partition:partition.sort()};
}
let tiedZones=0, cutZones=0;
for (let id=0;id<4096;id++) {
  const board=Array.from({length:6},(_,i)=>[-1,0,1,2][Math.floor(id/(4**i))%4]);
  const actual=Q.audit(board,3,2), ref=oracle(board,3);
  assert.deepEqual(actual.score,ref.score);
  assert.deepEqual(actual.votes,ref.votes);
  assert.deepEqual(actual.regions.map(r=>r.cells.slice().sort((a,b)=>a-b).join(',')).sort(),ref.partition);
  for (const r of actual.regions) {
    const originVotes=[0,0,0];
    for (const src of Q.voteSources(board,actual,r.id,3,2)) {
      assert.equal(board[src.origin],src.side);
      assert.equal(new Set(src.cells).size,src.cells.length);
      assert.ok(src.cells.every(i=>r.cells.includes(i)));
      originVotes[src.side]+=src.cells.length;
    }
    assert.deepEqual(originVotes,r.votes);
  }
  if (actual.regions.some(r=>!r.winner && r.votes[1]>0)) tiedZones++;
  if (actual.regions.length>1) cutZones++;
}
const opening = Q.audit(Q.initial());
assert.deepEqual(opening.score,[0,18,18]);
const gate=Q.audit(Q.position([22]));
assert.equal(gate.regions.length,3);
const draw=[0,48,2,46,7,41,14,34,16,32,15,33];
assert.equal(new Set(draw).size,12);
const ending=Q.audit(Q.position(draw));
assert.equal(ending.score[1],ending.score[2]);
assert.throws(()=>Q.position([0,0]));
assert.throws(()=>Q.position([3]));
assert.throws(()=>Q.position([8]));
assert.throws(()=>Q.position(Array(13).fill(0)));
// At the penultimate ply, enumerate every legal final response with the oracle.
const trap=[47,0,12,41,20,7,6,34,46,33], trial=Q.position(trap);
const differential = board => { const a=oracle(board,7).score; return a[1]-a[2]; };
const profile=[];
for (let i=0;i<trial.length;i++) if (trial[i]===0) {
  trial[i]=1;
  const immediate=differential(trial);
  let worst=Infinity;
  for (let j=0;j<trial.length;j++) if (trial[j]===0) {
    trial[j]=2; worst=Math.min(worst,differential(trial)); trial[j]=0;
  }
  trial[i]=0; profile.push({move:i,immediate,worst});
}
const greedy=profile.reduce((a,b)=>b.immediate>a.immediate?b:a);
const best=profile.reduce((a,b)=>b.worst>a.worst?b:a);
assert.equal(Q.choose(trial,10),best.move);
assert.deepEqual([greedy.move,greedy.worst,best.move,best.worst],[32,-7,29,7]);
console.log(JSON.stringify({smallBoards:4096,tiedPositiveVoteStates:tiedZones,disconnectedStates:cutZones,
  trap:{opening:trap.map(i=>Q.label(i)),greedy,best},opening:opening.score,afterB4:{regions:gate.regions.length,score:gate.score},draw:ending.score,drawMoves:draw.map(i=>Q.label(i))},null,2));
