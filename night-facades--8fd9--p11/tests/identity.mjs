import assert from 'node:assert/strict';
import {street,moment,validate,DEFAULT} from '../src/model.mjs';
let rooms=0;
for(let i=0;i<64;i++) {
 const seed=`鹭湾街 / ${i}`;
 const a=street(seed), b=street(seed);
 assert.deepEqual(a,b);assert.notDeepEqual(a.buildings,street(seed+'a').buildings);
 assert.equal(new Set(a.rooms.map(w=>w.id)).size,a.rooms.length);
 for(const room of a.rooms){
   const times=[0,1,2,3].map(t=>moment(room,t));
   assert.equal(new Set(times.map(t=>t.name)).size,1);assert.equal(new Set(times.map(t=>t.story)).size,4);assert.equal(new Set(times.map(t=>t.lit)).size,2);
   rooms++;
 }
}
assert.deepEqual(validate(DEFAULT),DEFAULT);
for(const x of [{...DEFAULT,frames:[]},{...DEFAULT,seed:''},{...DEFAULT,time:4}]) assert.throws(()=>validate(x));
console.log(`PASS 64 seeded streets / ${rooms} window identities × 4 times; deterministic geometry, stable occupations, distinct text and varying lights. Invalid settings rejected.`);
