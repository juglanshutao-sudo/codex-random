'use strict';
const assert=require('node:assert/strict'),E=require('../engine');
require('../assets/dialogue');
const results=[];
for(const f of E.films){
  const record={format:'second-cue/1',film:f.id,actions:[]};
  let start=0;
  for(let r=0;r<2;r++){
    const end=start+f.lengths[r];
    record.actions.push({tick:start+(r?8:0),kind:'leader',value:f.gaps[r]-f.pickup[r]/2},
      {tick:end-f.gaps[r],kind:'motor'},{tick:end-f.throw,kind:'throw'});
    start=end;
  }
  const voice=SpeechMap[f.id];
  for(const r of [0,1]){
    const damaged=structuredClone(record);damaged.actions[r*3+2].tick+=4;
    const before=E.replay(damaged), pristine=structuredClone(before.rows);
    const config=E.rehearsalSettings(before,r);config.throwLead=f.throw;
    const after=E.rehearse(before,r,config,voice);
    const saved=E.serialize(after),again=E.replay(saved);
    assert.deepEqual(before.rows,pristine);
    assert.deepEqual(after.rows,again.rows);assert.equal(E.summary(after,voice).score,100);
    const a=E.diagnose(before,voice)[1-r],b=E.diagnose(after,voice)[1-r];
    assert.deepEqual([a.out,a.into],[b.out,b.into]);
    results.push({film:f.id,join:r+1,before:E.summary(before,voice).score,after:E.summary(after,voice).score,
      preserved:{tick:b.tick,from:b.from,out:b.out,into:b.into},reproducedTicks:again.rows.length});
  }
}
const original=require('../examples/ferry-shifted.json');
const s=E.replay(original),voice=SpeechMap.ferry;
const t=E.rehearse(s,0,{leader:72,motorLead:80,throwLead:6},voice);
assert.equal(s.joins[1].tick,382);assert.equal(t.joins[1].tick,380);assert.equal(E.summary(t,voice).score,100);
assert.deepEqual(E.serialize(t),require('../examples/ferry-rehearsed.json'));
assert.throws(()=>E.rehearse(s,0,{leader:72,motorLead:0,throwLead:6},voice));
assert.throws(()=>E.rehearse(s,1,{leader:72,motorLead:2000,throwLead:6},voice));
const safety=E.replay({...original,actions:[]});
const repaired=E.rehearse(safety,0,{leader:72,motorLead:80,throwLead:6},voice);
assert.deepEqual(repaired.joins.map(j=>j.auto),[false,true]);
console.log(JSON.stringify({programmes:results,retimedFollowingJoin:[s.joins[1].tick,t.joins[1].tick],safetyAfterRetry:repaired.joins.map(j=>j.auto)},null,2));
