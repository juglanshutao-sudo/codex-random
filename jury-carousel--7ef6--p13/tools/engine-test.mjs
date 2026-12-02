import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import * as game from '../engine.mjs';
const probe=JSON.parse(readFileSync(new URL('../evidence/v0.json',import.meta.url)));
const oracle=JSON.parse(readFileSync(0,'utf8'));
let count=0, ballots=0;
for(const [i,level] of game.levels.entries()){
  const raw=probe[i].results[level.goal];
  assert.equal(raw.minimum,level.budget);
  const solution=game.decode(game.encode(i,raw.witness));
  assert.equal(solution.log.filter((r,j)=>r.pass=== (level.goal[j]==='Y')).length,3);
  const stats={};
  function enumerate(state,moves){
    if(moves.length===3){
      const key=state.log.map(r=>r.pass?'Y':'N').join('');
      const cost=moves.filter(m=>m>=0).length;
      stats[key]??={count:0,min:Infinity};
      stats[key].count++; stats[key].min=Math.min(stats[key].min,cost);count++;return;
    }
    for(let m=-1;m<5;m++){
      const before=JSON.stringify(state);
      const f=game.forecast(state,m),next=game.commit(state,m);
      const key=i+':'+[...moves,m].map(k=>k+1).join('');
      assert.deepEqual(next.memory,oracle[key]);
      assert.deepEqual(f,next.log.at(-1));assert.equal(JSON.stringify(state),before);
      for(const v of f.votes)assert.equal(v.yes,v.taste+v.neighbour+v.memory>0);
      ballots++;enumerate(next,[...moves,m]);
    }
  }
  // Lift budget only for comparison with the independent V0 enumeration.
  enumerate({...game.start(i),left:3},[]);
  for(const [k,v] of Object.entries(probe[i].results)){
    assert.deepEqual(stats[k],{count:v.paths,min:v.minimum});
  }
}
for(const code of ['','JC1.4.-','JC1.1.1111','JC1.1.66','JC1.1.11','JC1.1.5X','JC1.2.','junk'])assert.throws(()=>game.decode(code),undefined,code);
console.log(JSON.stringify({completeHistories:count,forecastCommitComparisons:ballots,winningWitnesses:3,malformedOrImpossibleRejected:8}));
