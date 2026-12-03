import assert from 'node:assert/strict';
import {start,play,legal} from '../../engine.mjs';
import {compareMoves} from '../../tactics.mjs';
import {setup} from '../../strategy.mjs';
function truth(s,root,remaining){
  if(s.result)return s.result.winner===root ? 1 : -1;
  if(!remaining)return 0;
  const outcomes=new Set(legal(s).map(({d})=>truth(play(s,d),root,remaining-1)));
  return s.turn===root ? (outcomes.has(1)?1:outcomes.has(0)?0:-1) : (outcomes.has(-1)?-1:outcomes.has(0)?0:1);
}
const soc={positions:0,moves:0,solvedWin:0,solvedLoss:0,unresolved:0,maxNodes:0};
for(let i=0;i<23;i++){
  let s=setup(i%2?'midfield':'finish',501+i*19).reduce(play,start());
  for(let j=0;j<17&&!s.result;j++){
    const actual=compareMoves(s);
    assert.deepEqual(actual.moves.map(x=>x.d).sort(),legal(s).map(x=>x.d).sort());
    soc.maxNodes=Math.max(soc.maxNodes,actual.nodes);
    for (const a of actual.moves){
      const side=s.turn,first=play(s,a.d),v=truth(first,side,2);
      assert.equal(Math.sign(a.value),v);
      soc[v===1?'solvedWin':v===-1?'solvedLoss':'unresolved']++;
      const end=a.line.reduce(play,s);
      if(v!==0)assert.equal(end.result.winner,v===1?side:1-side);
      else assert.equal(end.result,null);
      assert.equal(a.line[0],a.d);assert.ok(a.line.length<=3);
      soc.moves++;
    }
    const m=legal(s);
    s=play(s,m[(61*i+j*37+j*j)%m.length].d);
    soc.positions++;
  }
}
console.log(JSON.stringify(soc, null, 2));
