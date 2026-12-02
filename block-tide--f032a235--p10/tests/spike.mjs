import assert from 'node:assert/strict';
import {transform,inverse,pack,unpack,positions,blockAt} from '../core.mjs';
const table=Array.from({length:16},(_,i)=>(i+1)%16);
assert.notDeepEqual(table,inverse(table));
const fixture='f10a', torus=unpack(fixture);
const seam=positions(4,4,3,3);
assert.deepEqual(seam,[15,12,3,0]);
const seamBefore=blockAt(torus,seam);
transform(torus,4,4,1,table);
assert.equal(blockAt(torus,seam),table[seamBefore]);
console.log('4×4 double seam:',seam.join(','),'block',seamBefore,'→',table[seamBefore]);
for(const phase of [0,1]){
  const bits=unpack(fixture);
  for(let t=0;t<100;t++)transform(bits,4,4,(phase+t)%2,table);
  const middle=pack(bits);
  for(let t=99;t>=0;t--)transform(bits,4,4,(phase+t)%2,inverse(table));
  assert.equal(pack(bits),fixture);
  console.log('phase',phase,fixture,'→',middle,'→',pack(bits),'(100+100 steps)');
}
