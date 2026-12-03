import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {initial,normal,alive,choices,coverage,play,replay,targets,describe} from '../rules.mjs';
import {lessons} from '../lessons.mjs';
const sample=JSON.parse(readFileSync(new URL('../examples/match.json',import.meta.url)));
const states=replay(sample);
assert.ok(states.at(-1).winner);
const position=(pieces,side)=>{const board=Array(25).fill(0);for(const [p,n] of pieces)board[p]=n;return {board,side,winner:0,reason:''};};
assert.equal(play(position([[18,2],[5,-3]],1),0,18,24).reason,'抵达对角');
assert.equal(play(position([[18,-2],[12,3]],-1),0,18,12).reason,'清空对手');
assert.equal(play(position([[6,-2],[12,3]],-1),0,6,0).reason,'抵达对角');
assert.throws(()=>play(position([[18,2],[5,-3]],1),2,18,24));
assert.throws(()=>initial([[1,1,2,3,4,5],normal[1]]));
assert.throws(()=>replay({...sample,moves:[...sample.moves,[1,0,1]]}));
assert.throws(()=>replay({...sample,moves:[[1,0,19]]}));
assert.throws(()=>replay({...sample,moves:[],pending:7}));
assert.deepEqual(targets(4,1),[9]);assert.deepEqual(targets(20,-1),[15]);
assert.deepEqual(choices(position([[7,1],[8,4],[23,6],[4,-1]],1),3),[1,4]);
for(let i=0;i<states.length;i++) assert.deepEqual(replay({...sample,moves:sample.moves.slice(0,i),pending:null}).at(-1),states[i]);
const expect=[
 [[4,5,6],[2,3,4,5,6]],
 [[5,6],[3,4,5,6]],
 [[6],[3,4,5,6]]
];
for(const [i,l] of lessons.entries()){
  const initial=l.state, side=initial.side,num=i===1?5:6;
  const sacrifice=play(initial,l.roll,l.from,i===2?6:l.to);
  assert.deepEqual(coverage(alive(initial.board,side),num),expect[i][0]);
  assert.deepEqual(coverage(alive(sacrifice.board,side),num),expect[i][1]);
  assert.match(describe(initial,[l.roll,l.from,i===2?6:l.to]).capture,/收己/);
  if(i===1)assert.deepEqual(choices({...sacrifice,side},3),[2,5]);
  if(i===2){
    assert.equal(play(initial,l.roll,l.from,l.to).reason,'清空对手');
    assert.deepEqual(choices(sacrifice,0),[4]);
    assert.equal(play(sacrifice,0,5,0).reason,'抵达对角');
  }
  console.log('Study',i+1,'before',expect[i][0].join(','),'after',expect[i][1].join(','));
}
console.log('Both victory conditions, both orientations, lone stone, self-capture, invalid inputs, three studies and',states.length,'sample snapshots verified.');

const second=JSON.parse(readFileSync(new URL('../examples/last-stone.json',import.meta.url)));
for (const game of [sample,second]) {
  // Direct transcript auditor using a map of coordinates instead of the engine's board mutator.
  const ledger=new Map();
  const corners=[0,1,2,5,6,10];
  corners.forEach((pos,i)=>{ledger.set(pos,game.layout[0][i]);ledger.set(24-pos,-game.layout[1][i]);});
  const checked=replay(game);
  game.moves.forEach(([die,from,to],idx)=>{
    const sign=idx%2===0?1:-1, moving=ledger.get(from);
    assert.equal(Math.sign(moving),sign);
    const own=[...ledger.values()].filter(n=>Math.sign(n)===sign).map(Math.abs);
    if(own.length===1) assert.equal(die,0);
    else {
      assert.ok(die>=1&&die<=6);
      assert.ok(!own.some(n=>n!==Math.abs(moving)&&n>=Math.min(die,Math.abs(moving))&&n<=Math.max(die,Math.abs(moving))));
    }
    const dx=(to%5-from%5)*sign,dy=(Math.floor(to/5)-Math.floor(from/5))*sign;
    assert.ok([0,1].includes(dx)&&[0,1].includes(dy)&&dx+dy>0);
    ledger.delete(from);ledger.set(to,moving);
    assert.deepEqual(Array.from({length:25},(_,i)=>ledger.get(i)??0),checked[idx+1].board);
  });
}
assert.equal(replay(second).at(-1).reason,'清空对手');
console.log('Independent coordinate ledger verified all 33 moves across both complete transcripts.');
