'use strict';
const assert=require('node:assert/strict'), E=require('../engine.js');
require('../assets/dialogue.js');
const good=require('../examples/ferry-perfect.json'), late=require('../examples/ferry-late.json');
function report(rec){
  const s=E.replay(rec),voice=SpeechMap[rec.film],total=E.summary(s,voice),diagnostics=E.diagnose(s,voice);
  for(const [all,side] of [['blank','blank'],['missing','missing'],['lostVoice','voice'],['repeated','repeated']]){
    assert.equal(diagnostics.reduce((v,j)=>v+j.out[side]+j.into[side],0),total[all]);
  }
  return {score:total.score,diagnostics};
}
const offsets=[0,1,2].map(n=>{
  const rec=structuredClone(good);rec.actions.filter(a=>a.kind!=='leader').forEach(a=>a.tick+=n);
  const result=report(rec), j=result.diagnostics[0];
  assert.equal(result.score,100-n);assert.equal(j.tick,196+n);assert.equal(j.out.blank,n);
  assert.equal(j.into.edge,0);assert.equal(j.into.blank,0);assert.equal(j.out.missing,0);
  return result;
});
const early=structuredClone(good);early.actions[2].tick-=6;
const cases={early:report(early),late:report(late),safety:report({...good,actions:[]})};
const a=cases.early.diagnostics[0],b=cases.late.diagnostics[0],c=cases.safety.diagnostics[0];
assert.deepEqual([a.out.missing,a.out.blank,a.into.blank,a.into.missing],[6,0,6,0]);
assert.deepEqual([b.out.missing,b.out.blank,b.into.blank,b.into.missing],[0,6,0,6]);
assert.deepEqual([c.auto,c.out.blank,c.into.blank,c.into.missing],[true,24,80,0]);
console.log(JSON.stringify({offsets,cases},null,2));
