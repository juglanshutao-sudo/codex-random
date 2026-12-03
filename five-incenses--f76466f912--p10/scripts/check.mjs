import assert from 'node:assert/strict';
import {patterns,canonical,serial,judge,samples,deal} from '../core.mjs';
const ids=new Set();
for(const p of patterns){
  ids.add(serial(p));
  for(const q of patterns) assert.equal(judge(p,q).score===10,serial(p)===serial(q));
  assert.equal(judge(p,p.map(v=>13-2*v)).score,10);
}
assert.equal(ids.size,52);assert.equal(judge(patterns[0],patterns.at(-1)).score,0);
assert.throws(()=>judge(patterns[0],[0,null,1,1,1]));
const metrics=[];
for(let id=0;id<5;id++){
  const a=samples(id,48000),rms=Math.sqrt(a.reduce((s,v)=>s+v*v,0)/a.length);
  assert.ok(Math.abs(rms-.115)<1e-6);assert.ok(Math.max(...a)<1);
  metrics.push({voice:id,rms,peak:Math.max(...a)});
}
for(let i=0;i<200;i++){
 const a=deal(0),b=deal(1,[serial(a)]),c=deal(2,[serial(a),serial(b)]);
 assert.equal(new Set(a).size,2);assert.equal(new Set(b).size,3);
 assert.equal(new Set([a,b,c].map(serial)).size,3);
}
console.log(JSON.stringify({partitions:ids.size,pairComparisons:2704,deals:200,waveforms:metrics},null,2));
