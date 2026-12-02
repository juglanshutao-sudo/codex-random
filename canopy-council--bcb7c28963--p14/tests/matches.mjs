import assert from 'node:assert/strict';
import {initial,turn,step,moves,readRecord,settle,shade,outcome} from '../engine.mjs';
import {choose} from '../rival.mjs';
import fs from 'node:fs';
const write = process.argv.includes('--write');
function game(strategy,mode='duo'){
  const rec={game:'canopy-council',version:1,mode,moves:[]};
  let s=initial();
  while(!s.finished){
    const m=strategy(s);
    rec.moves.push(m);
    const old=JSON.stringify(s);s=step(s,m);assert.ok(old!==JSON.stringify(s));
    assert.ok(rec.moves.length<=24);
  }
  assert.equal(rec.moves.length,24);
  assert.deepEqual(readRecord(rec).states.at(-1),s);
  assert.throws(()=>step(s,{type:'rest'}));
  return {rec,s};
}
const alwaysRest=game(()=>({type:'rest'}));
assert.equal(outcome(alwaysRest.s),'双方平局');
const rivals=game(choose);
const results=[];
for(const side of [0,1]){
  for(let seed=1;seed<=4;seed++){
    let r=seed;
    const match=game(s=>{
      if(turn(s)===side)return choose(s);
      r=(Math.imul(1664525,r)+1013904223)>>>0;
      const legal=moves(s);return legal[r%legal.length];
    });
    results.push({side,seed,scores:match.s.scores});
  }
}
let wins=0;
for(const result of results)if(result.scores[result.side]>result.scores[1-result.side])wins++;
assert.ok(wins>=6,'computer must beat 6 of 8 deterministic legal-random rivals');
const synthetic=initial();
synthetic.board=Array(25).fill(null);
synthetic.board[7]={player:0,age:3};synthetic.board[11]={player:1,age:2};synthetic.board[12]={player:0,age:1};
assert.equal(shade(synthetic.board,12),2);
const after=settle(synthetic);
assert.equal(after.board[12].age,1);assert.equal(after.board[7],null);
for(const m of [{type:'sow',i:-1},{type:'sow',i:12},{type:'thin',i:13},{type:'rest',i:0},null])assert.throws(()=>step(initial(),m));
assert.throws(()=>readRecord({...rivals.rec,moves:Array(25).fill({type:'rest'})}));
assert.throws(()=>readRecord({...rivals.rec,version:95}));
assert.throws(()=>readRecord({...rivals.rec,moves:[{type:'rest'},{type:'sow',i:13}]}));
const stats={sixSeasonSelfPlay:rivals.s.scores,selfPlayMoves:rivals.rec.moves.length,drawByRest:alwaysRest.s.scores,
  computerWinsVersusSeededRandom:wins,results,simultaneousFallVerified:true,invalidMovesRejected:true};
if(write){
  fs.writeFileSync('examples/six-seasons.json',JSON.stringify(rivals.rec,null,2)+'\n');
  fs.writeFileSync('evidence/rules.json',JSON.stringify(stats,null,2)+'\n');
}
console.log(JSON.stringify(stats,null,2));
