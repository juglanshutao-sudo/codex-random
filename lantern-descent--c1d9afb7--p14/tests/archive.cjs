'use strict';
const assert=require('node:assert/strict');
const E=require('../engine.js');
const {demo}=require('../evidence/runs.json');
const raw=actions=>JSON.stringify({version:1,seed:'LIMESTONE',actions});
const legacy='{"version":1,"seed":"LIMESTONE","actions":[1,4,5]}';
const current=E.restore(legacy);
assert.equal(current.s.at,5);
assert.equal(current.s.oil,12);
assert.deepEqual(current.s.bag,['萤石','辰砂','石英']);
assert.equal(E.save(current.c,current.s),legacy);
assert.equal(E.readLog(legacy),null);
const expanded=E.cave('ß'.repeat(24));
assert.equal(expanded.seed.length,48);
assert.deepEqual(E.restore(E.save(expanded,E.start(expanded))).c,expanded);
const expected={
  walk:['win','surface',10,4],
  winch:['win','winch',11,3],
  early:['short','surface',13,1],
  loss:['lost','dark',0,0]
};
let checked=0;
for(const [name,[status,method,oil,delivered]] of Object.entries(expected)){
  const actions=demo[name];
  const {c,s,frames}=E.readLog(raw(actions));
  assert.equal(frames.length,actions.length+1);
  assert.deepEqual(s,E.restore(raw(actions)).s);
  assert.equal(s.status,status);assert.equal(s.method,method);assert.equal(s.oil,oil);
  assert.equal(s.status==='lost'?0:s.bag.length,delivered);
  for(let i=0;i<frames.length;i++){
    const frame=frames[i];
    assert.deepEqual(frame,E.restore(raw(actions.slice(0,i))).s);
    const route=E.returnRoute(c,frame);
    for(const id of route)assert(frame.seen.includes(id));
    if(route.length)assert.equal(route.at(-1),0);
    checked++;
  }
}
const cache=E.readLog(raw(['scout',2,6,10,14,10,14,'winch']));
assert(cache);
assert.equal(cache.frames[1].oil,14);
assert.deepEqual(cache.frames[1].scouted.sort((a,b)=>a-b),[1,2,3]);
assert.equal(cache.frames[5].oil-cache.frames[4].oil,4-E.exits(cache.c,10).find(x=>x.id===14).cost);
assert.equal(cache.frames[7].oil-cache.frames[6].oil,-1);
assert.equal(E.returnRoute(cache.c,cache.frames[5]).length,4);
const invalid=['{}','{',raw([]),raw([8]),raw([1,0,'surface',1]),raw(['scout','scout']),raw([0.5]),raw([true]),raw(Array(129).fill(0)),raw([1,'winch'])+' '.repeat(16384)];
for(const serialized of invalid)assert.equal(E.readLog(serialized),null);
assert.equal(E.restore(raw([8])),null);
const forged=JSON.parse(raw(demo.winch));forged.oil=999;forged.status='lost';forged.items=['伪造'];
assert.deepEqual(E.readLog(JSON.stringify(forged)).s,E.readLog(raw(demo.winch)).s);
console.log(JSON.stringify({legacyV1ExactRoundTrip:true,completedRuns:4,framesChecked:checked,scoutCacheRevisit:true,rejectedLogs:invalid.length,derivedStateRecomputed:true},null,2));
