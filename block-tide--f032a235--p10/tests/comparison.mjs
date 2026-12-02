import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {readPlate,step,strike,record} from '../core.mjs';
import {reference,compare} from '../compare.mjs';

const edition=JSON.parse(readFileSync(new URL('../examples/worked-plate.json',import.meta.url)));
const p=readPlate(edition);
const counts=()=>{const d=compare(p,reference(p));return [d.added,d.removed];};
for(const expected of [[1,0],[1,0],[1,0],[1,0],[2,1],[4,2],[5,4]]){
  assert.deepEqual(counts(),expected);
  step(p,1);
}
while(p.t>6)step(p,-1);
assert.deepEqual(counts(),[0,0]);
step(p,1);
assert.deepEqual(counts(),[1,0]);
strike(p,4089);
assert.deepEqual(counts(),[0,0]);

const tiny=readPlate({...edition,width:2,height:2,phase:1,origin:'0',generation:0,strikes:[[0,3],[2,1]]});
assert.deepEqual(compare(tiny,reference(tiny)),{added:1,removed:0,left:1,top:1,right:1,bottom:1});
for(let i=0;i<5;i++)step(tiny,1);
const expected=readPlate({...record(tiny),strikes:[]});
assert.deepEqual(reference(tiny).bits,expected.bits);
console.log('PASS baseline sync through skipped and reversed frames, cancellation, new imported dimensions, phase, and generation-zero strikes.');
