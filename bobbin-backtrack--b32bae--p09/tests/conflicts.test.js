'use strict';
const assert=require('node:assert/strict'),L=require('../engine'),S=require('../samples');
const c=structuredClone(S.conflicting);
let audited=0;
function checkAgainstSubsets(input){
  const result=L.solve(input),audit=L.conflicts(input,result);
  assert.equal(result.candidates.length,0);
  const claims=[...input.observations.map(L.key),...(input.confirmed?['prefix']:[])];
  let best=Infinity;
  const sets=new Set();
  for(let mask=0;mask<2**claims.length;mask++){
    const removed=claims.filter((_,i)=>mask & 2**i);
    if(removed.length>best)continue;
    const working={...input,observations:input.observations.filter(o=>!removed.includes(L.key(o))),
      confirmed:removed.includes('prefix')?0:input.confirmed};
    if(!L.solve(working).candidates.length)continue;
    if(removed.length<best){best=removed.length;sets.clear();}
    sets.add(removed.sort().join(';'));
  }
  assert.equal(audit.minimum,best);
  assert.deepEqual(new Set(audit.groups.map(g=>[...g.mismatches.map(L.key),...(g.prefix?['prefix']:[])].sort().join(';'))),sets);
  audited++;return audit;
}
const a=checkAgainstSubsets(c);
assert.deepEqual(a.groups.map(g=>g.histories.map(h=>h.skip)),[[1],[5]]);
assert.deepEqual(a.groups.map(g=>g.mismatches.map(L.key)),[['5/direction/1'],['1/id/2']]);
const confirmed={...S.double,confirmed:2,observations:[...S.double.observations,{step:1,mode:'id',slot:2,value:'B'}]};
assert(checkAgainstSubsets(confirmed).groups.some(g=>g.prefix));
const wrong={...S.mono,observations:[1,2,3,4].map(slot=>({step:5,mode:'id',slot,value:'A'}))};
assert.equal(checkAgainstSubsets(wrong).minimum,3);
const anonymous={...S.mono,observations:[{step:1,mode:'direction',slot:1,value:'右压左'}]};
const anon=checkAgainstSubsets(anonymous);
assert.equal(anon.groups.length,1);
assert.deepEqual(anon.groups[0].histories.map(h=>h.skip),[0,1,2,3,4,5]);
assert.equal(L.conflicts(S.double,L.solve(S.double)),null);
console.log(JSON.stringify({subsetOracleCases:audited,tiedSets:a.groups.map(g=>g.mismatches.map(L.key)),threeConflictingClaims:3,identicalMismatchSetHistories:6,confirmedPrefixConsidered:true,result:'PASS'},null,2));
