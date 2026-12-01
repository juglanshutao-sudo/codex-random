import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {create,round,step,score} from '../engine.js';
import {solveEndgame} from '../endgame.js';

// Independent exhaustive oracle. Separately generates pairs, checks the
// Manhattan geometry and settles points and orders without production helpers.
function oracle(board,players,actor){
  let best=null;
  for(let a=0;a<25;a++)for(let b=a+1;b<25;b++){
    const distance=(p,q)=>Math.abs(Math.floor(p/5)-Math.floor(q/5))+Math.abs(p%5-q%5);
    if(!board[a]||!board[b]||distance(a,b)!==1)continue;
    const n=board.map((tile,i)=>{
      if(!tile||i===a||i===b)return null;
      const val=tile.value-Number(distance(a,i)===1||distance(b,i)===1);
      return val?{type:tile.type,value:val}:null;
    });
    const ps=players.map(p=>({...p,stock:[...p.stock]}));
    const p=ps[actor],t=(p.order+1)%3;
    p.base+=board[a].value+board[b].value;
    p.stock[board[a].type]++;p.stock[board[b].type]++;
    const filled=Math.min(Math.floor(p.stock[p.order]/2),p.stock[t]);
    p.stock[p.order]-=filled*2;p.stock[t]-=filled;p.ships+=filled;
    const future=oracle(n,ps,1-actor);
    best=best===null?future:actor?Math.min(best,future):Math.max(best,future);
  }
  return best??players.reduce((v,p,i)=>v+(i?-1:1)*(p.base+6*p.ships),0);
}
test('opening limit, terminal margin and immutability',()=>{
  const s=create();assert.throws(()=>solveEndgame(s),/12/);
  s.board=Array(25).fill(null);
  s.players[1].ships=1;
  assert.deepEqual(solveEndgame(s),{actor:0,remaining:0,positions:1,margin:-6,choices:[]});
});
test('31 small charts agree with independent full-tree scoring, both actors',()=>{
  for(let n=1;n<32;n++){
    const s=create('TABLE-'+n);
    s.board=s.board.map((b,i)=> ((i*13+n*3)%25<6 || i===4||i===9||i===14)?b:null);
    s.players[0].stock[s.players[0].order]=1;
    s.players[1].stock[(s.players[1].order+1)%3]=1;
    s.turn=n%2;
    const before=JSON.stringify(s);
    const table=solveEndgame(s);
    assert.equal(table.margin,oracle(s.board,s.players,s.turn));
    assert.equal(JSON.stringify(s),before);
    for(const choice of table.choices){
      const after=step(s,choice.pair);
      assert.equal(choice.margin,oracle(after.board,after.players,after.turn));
      const final=choice.line.reduce(step,s);
      assert.equal(score(final.players[0])-score(final.players[1]),choice.margin);
    }
  }
});
test('recorded endgame has different guaranteed margins',()=>{
  const file=JSON.parse(readFileSync(new URL('../evidence/sample-match.json',import.meta.url)));
  const s=file.picks.slice(0,3).reduce(round,create(file.seed));
  const table=solveEndgame(s);
  assert.ok(new Set(table.choices.map(c=>c.margin)).size>1);
  assert.equal(table.margin,oracle(s.board,s.players,s.turn));
});
