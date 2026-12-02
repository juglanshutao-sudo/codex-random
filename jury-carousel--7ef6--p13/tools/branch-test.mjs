import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import * as game from '../engine.mjs';
const oracle=JSON.parse(readFileSync(0,'utf8'));
let checked=0;
for(const [i,level] of game.levels.entries()){
  const all=Object.keys(oracle).filter(k=>k.startsWith(i+':')).map(k=>k.split(':')[1]);
  const legal=all.filter(s=>[...s].filter(d=>d!=='0').length<=level.budget);
  const winning=legal.filter(s=>s.length===3 && [...s].every((_,j)=>{
    const votes=oracle[i+':'+s.slice(0,j+1)];
    return (votes.filter(v=>v===1).length>=3)===(level.goal[j]==='Y');
  }));
  for(const suffix of legal){
    const prefix=suffix.slice(0,-1);
    const state=game.decode('JC1.'+(i+1)+'.'+(prefix||'-'));
    const before=JSON.stringify(state);
    const b=game.rehearse(state,Number(suffix.at(-1))-1);
    assert.equal(b.wins,winning.filter(s=>s.startsWith(suffix)).length);
    assert.equal(b.paths,legal.filter(s=>s.length===3&&s.startsWith(suffix)).length);
    assert.equal(JSON.stringify(state),before);checked++;
  }
}
console.log(JSON.stringify({branchesCompared:checked}));
