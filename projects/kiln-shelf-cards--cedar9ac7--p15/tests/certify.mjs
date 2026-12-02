import assert from 'node:assert/strict';
import {cellName,change,goals,levels,report,solve} from '../engine.mjs';
const certificates=levels.map(l=>{
  const final=goals(l),witness=solve(l.start,final),state=[...l.start];
  const terminalDistances=final.map(g=>solve(l.start,[g]).length).sort((a,b)=>a-b);
  const steps=witness.map(({i,action},n)=>{
    state[i]=change(state[i],action);
    const remaining=solve(state,final).length;
    assert.equal(remaining,witness.length-n-1);
    return {cell:cellName(i),action,remaining};
  });
  assert(report(l,state).won);
  assert.equal(witness.length,terminalDistances[0]);
  return {shelf:l.title,start:l.start,terminalDistances,minimum:witness.length,steps,final:state};
});
console.log(JSON.stringify(certificates,null,2));
