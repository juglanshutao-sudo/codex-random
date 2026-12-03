import assert from 'node:assert/strict';
import {acts} from '../playbill.mjs';
import {turn,pose} from '../geometry.mjs';
import {hintMap} from '../hints.mjs';
import {nearLamp,lampHeight} from '../optics.mjs';
for(const act of acts){
  const map=hintMap(act);
  assert.equal(map.size,5**act.target.length);
  let greatest=0;
  for(const [key,h] of map){
    const a=key.split(',').map(Number);
    greatest=Math.max(greatest,h.remaining);
    if(!h.remaining){assert.deepEqual(a,act.target);continue;}
    const cert=turn(act.panels,a,h.joint,h.value);
    assert.ok(cert.next && !cert.hit);
    assert.equal(map.get(String(cert.next)).remaining,h.remaining-1);
  }
  console.log(JSON.stringify({act:act.title,legalDescendingHints:map.size-1,maxDistance:greatest}));
}
const start=[-90,-45,-90,-90],caseHint=hintMap(acts[2]).get(String(start));
assert.notDeepEqual([caseHint.joint,caseHint.value],[1,-90]);
console.log(JSON.stringify({reviewPose:start,certifiedHint:caseHint}));
const frames=[{rings:[[[0,20,0],[30,20,0],[30,20,50],[0,20,50]]]}];
const actual=nearLamp(frames,0,400,200);
const m=600/420,p=actual.polygons[0][0][2];
assert.ok(Math.abs(p[0]-30*m)<1e-10 && Math.abs(p[1]-(lampHeight+20*m))<1e-10);
assert.ok(Math.abs(nearLamp(frames,0,1e12,200).maximum)<1e-7);
assert.throws(()=>nearLamp(frames,0,400,15));assert.throws(()=>nearLamp(frames,0,NaN,200));
for(const a of acts){
 const f=pose(a.panels,a.target);
 for(const axis of [0,1]){
   const center=nearLamp(f,axis,400,220);
   const bounds=nearLamp(f,axis,800,220);
   assert.ok(bounds.maximum < center.maximum && bounds.uncertainty < center.uncertainty);
   for(const dd of [-5,5])for(const ds of [-5,5]){
     const alt=nearLamp(f,axis,400+dd,220+ds).polygons.flat(2);
     const mid=center.polygons.flat(2);
     assert.ok(alt.every(([u,z],i)=>Math.hypot(u-mid[i][0],z-mid[i][1])<=center.uncertainty+1e-7));
   }
   console.log(JSON.stringify({paper:a.title,axis,D:400,S:220,vertexDriftMm:+center.maximum.toFixed(3),placementBoundMm:+center.uncertainty.toFixed(3)}));
 }
}
