import assert from 'node:assert/strict';
import { density, pressureFor, loadFolio, sample, grain, offset, mark } from '../engine.mjs';
const reach = p => [0,1,2,3].map(d => density(p,d) > 0);
assert.deepEqual(reach(.10), [true,false,false,false]);
assert.deepEqual(reach(.36), [true,true,false,false]);
assert.deepEqual(reach(.60), [true,true,true,false]);
assert.deepEqual(reach(1), [true,true,true,true]);
assert.deepEqual([0,1,2,3].map(d=>offset(d,0)), [[0,0],[0,0],[0,0],[0,0]]);
assert.equal(pressureFor('mouse',.5,.72,false),.72);
assert.equal(pressureFor('touch',.5,.72,false),.72);
assert.equal(pressureFor('touch',.5,.72,true),.5);
assert.equal(pressureFor('pen',.81,.72,false),.81);
assert.ok(grain(42,17,2,0) === grain(42,17,2,0));
assert.notEqual(grain(42,17,2,0), grain(43,17,2,0));
let doc=sample(); assert.deepEqual(loadFolio(JSON.stringify(doc)),doc);
let stroke={seed:5,origin:1,ink:0,width:3,points:[[20,20,.3],[40,40,.3]]};
assert.equal(mark(stroke,0,0,1),null);
assert.equal(mark(stroke,3,0,1),null);
assert.ok(mark(stroke,1,0,1));
assert.deepEqual(mark(stroke,1,0,1),mark(stroke,1,0,1));
for(const invalid of [null,{}, {...doc,version:99},{...doc,drift:-1},{...doc,strokes:[{...stroke,points:[[NaN,0,1]]}]}]){
  assert.throws(()=>loadFolio(JSON.stringify(invalid)));
}
console.log('V0 pass: 4 pressure bands; source layer exclusion; zero registration; pressure fallback; seeded replay; folio round trip and malformed imports.');
