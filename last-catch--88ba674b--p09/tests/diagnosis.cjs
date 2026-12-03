const assert=require('node:assert/strict');
const E=require('../engine'),C=require('../diagnosis');
const cases=[
  ['late arm',0,[[300,360]],[180],'catcher',300,240],
  ['early arm',0,[[60,158]],[180],'catcher',60,240],
  ['missing arm',0,[],[180],'catcher',null,240],
  ['late flyer',0,[[240,338]],[240],'flyer',240,180],
  ['early flyer',0,[[240,338]],[120],'flyer',120,180],
  ['missing release',0,[[240,338]],[],'flyer',null,180],
  ['return assist',2,[[240,338],[720,818]],[180,660],'catcher',720,660],
  ['platform release',3,[[180,278]],[120,660],'flyer',660,600],
];
const output=[];
for(const [name,i,windows,drops,role,from,to] of cases){
  const a=E.acts[i],s=E.perform(a,windows,drops);assert.equal(s.status,'miss',name);
  const d=C.diagnose(a,windows,drops,s);assert.equal(d.kind,'single',name);
  const f=d.fix;assert.deepEqual([f.role,f.from,f.to],[role,from,to],name);
  if(f.role==='flyer')assert.deepEqual(f.windows,windows);
  else assert.deepEqual(f.drops,drops);
  const replay=E.perform(a,f.windows,f.drops);
  assert.ok(replay.marks.length>s.leg);
  output.push({name,leg:s.leg+1,role,from,to,originalStatus:s.status,correctedStatus:replay.status});
}
const act=E.acts[0],both=C.diagnose(act,[],[],E.perform(act,[],[]));
assert.equal(both.kind,'pair');assert.equal(E.perform(act,both.fixes[0].windows,both.fixes[1].drops).status,'won');
const impossible={...act,speedLimit:0};
const fail=E.perform(impossible,[[240,338]],[180]);
assert.equal(C.diagnose(impossible,[[240,338]],[180],fail).kind,'unknown');
assert.equal(C.diagnose(act,[[240,338]],[180],E.perform(act,[[240,338]],[180])),null);
console.log(JSON.stringify({repairs:output,combined:'replayed to won',unsolved:'unknown',successfulPerformance:'no advice'},null,2));
