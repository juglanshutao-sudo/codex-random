'use strict';
const assert=require('node:assert/strict'), E=require('../engine.js'), fs=require('node:fs');
require('../assets/dialogue.js');
const exact=require('../examples/ferry-perfect.json');
const late=require('../examples/ferry-late.json');
function result(rec){const s=E.replay(rec);return {joins:s.joins,summary:E.summary(s,SpeechMap[s.film.id]),ticks:s.rows.length};}
const variants={perfect:exact,lateThrow:late};
for(const [name,i,tick] of [['earlyThrow',2,184],['lateMotor',1,122]]){
  const r=structuredClone(exact);r.actions[i].tick=tick;variants[name]=r;
}
const ferry={};
for(const [name,record] of Object.entries(variants)){ferry[name]=result(record);}
assert.equal(ferry.perfect.ticks,472);
assert.deepEqual(ferry.perfect.joins.map(j=>[j.tick,j.outgoing,j.incoming]),[[196,196,0],[380,184,0]]);
assert.deepEqual([ferry.lateThrow.summary.blank,ferry.lateThrow.summary.missing],[6,6]);
assert.deepEqual([ferry.earlyThrow.summary.blank,ferry.earlyThrow.summary.missing],[6,6]);
// Delayed B shifts its reel's own second cue. Retiming the NEXT two actions
// by six keeps that join clean, isolating the first join's leader event.
let lateMotor=structuredClone(variants.lateMotor);lateMotor.actions[4].tick+=6;lateMotor.actions[5].tick+=6;
assert.deepEqual([result(lateMotor).summary.blank,result(lateMotor).summary.missing],[6,0]);
const programmes=[];
for(const f of E.films){
  const rec={format:'second-cue/1',film:f.id,actions:[]};
  let end=0;
  for(let i=0;i<2;i++){
    const start=end;end+=f.lengths[i];
    rec.actions.push({tick:start+(i?1:0),kind:'leader',value:f.gaps[i]-f.pickup[i]/2},
      {tick:end-f.gaps[i],kind:'motor'},{tick:end-f.throw,kind:'throw'});
  }
  const good=E.replay(rec), bad=E.replay({...rec,actions:[]});
  assert.equal(E.summary(good,SpeechMap[f.id]).score,100);
  assert.equal(E.summary(bad,SpeechMap[f.id]).win,false);
  assert.equal(bad.joins.filter(j=>j.auto).length,2);
  let expected=0;
  const boundary=[0,f.lengths[0],f.lengths[0]+f.lengths[1]];
  for(const row of good.rows){assert.equal(row.reel>=0&&row.valid,true);assert.equal(boundary[row.reel]+row.pos,expected++);}
  programmes.push({film:f.id,ticks:expected,perfect:result(rec).summary,safety:result({...rec,actions:[]}).summary});
}
// Play the same timestamped input stream through different paint schedules.
function cadenced(hz){
  const s=E.state(E.films[0]);let i=0;
  function advance(ms){const target=E.stepped(ms);while(!s.done&&s.t<target)E.step(s);}
  for(let frame=0;!s.done;frame++){
    const at=frame*1000/hz;
    while(i<late.actions.length && late.actions[i].tick*1000/24<=at){
      const a=late.actions[i++];advance(a.tick*1000/24);assert.ok(E.command(s,a.kind,a.value));
    }
    advance(at);
  }
  return s.rows;
}
const a=cadenced(30),b=cadenced(60),c=cadenced(7);
assert.deepEqual(a,b);assert.deepEqual(a,c);assert.deepEqual(a,E.replay(late).rows);
for(const invalid of [{...exact,film:'bad'},{...exact,actions:[{tick:-1,kind:'motor'}]},{...exact,actions:[{tick:1,kind:'throw'}]},{...exact,actions:[{tick:0,kind:'leader',value:2}]}])assert.throws(()=>E.replay(invalid));
console.log(JSON.stringify({ferry,isolatedLateMotor:result(lateMotor),programmes,identicalCadences:[7,30,60],comparedRows:a.length},null,2));
