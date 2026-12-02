import {test} from 'node:test';
import assert from 'node:assert/strict';
import {create,preview,step,pairs,score,rival,round,restore,record} from '../engine.js';
test('edge geometry excludes wrapping and diagonals',()=>{
  const s=create();
  assert.equal(pairs(s.board).length,40);
  for(const bad of [[4,5],[0,6],[0,0],[6,'7'],[-1,0],null]) assert.throws(()=>preview(s,bad));
});
test('a corner cut warms exactly three surviving side neighbors and ships a known order',()=>{
  const s=create();
  s.board=s.board.map(()=>({type:0,value:3}));
  s.players[0]={order:0,stock:[0,1,0],ships:0,base:0};
  s.board[5]={type:1,value:1};
  const out=step(s,[0,1]);
  assert.deepEqual(out.log[0].warmed.sort((a,b)=>a-b),[2,5,6]);
  assert.deepEqual(out.log[0].melted,[5]);
  assert.equal(out.board[2].value,2);
  assert.equal(out.board[7].value,3);
  assert.equal(out.board[5],null); assert.equal(s.board[5].value,1);
  assert.deepEqual(out.players[0].stock,[0,0,0]); assert.equal(score(out.players[0]),12);
});
test('single pair ends immediately after the human move; disconnected survivors cannot draft',()=>{
  let s=create();
  s.board=s.board.map((v,i)=>[0,1,4,20].includes(i)?v:null);
  s=round(s,[0,1]); assert.equal(s.log.length,1); assert.equal(rival(s),null);
});
test('durable deterministic matches and validated imports across 32 seeds',()=>{
  for(let n=0;n<32;n++){
    let s=create('ICE-'+n);
    while(pairs(s.board).length){
      const choices=pairs(s.board); s=round(s,choices[(n+s.log.length)%choices.length]);
      assert.deepEqual(restore(JSON.parse(JSON.stringify(record(s)))),s);
    }
    assert.ok(s.log.length>=4 && s.log.length<=12);
    assert.ok(s.players.every(p=>p.base>=0 && p.ships*3+p.stock.reduce((a,b)=>a+b,0)===s.log.filter(m=>m.actor===s.players.indexOf(p)).length*2));
  }
  for(const bad of [{},{format:'icehouse-draft/1',seed:'X',picks:[[0,5],[0,5]]},{format:'icehouse-draft/1',picks:[]},{format:'icehouse-draft/1',seed:'<bad>',picks:[]}]) assert.throws(()=>restore(bad));
});
