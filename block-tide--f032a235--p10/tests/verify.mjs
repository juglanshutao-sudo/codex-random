import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {MOTIFS,RULES,LIMIT,newPlate,makeOrigin,pack,readPlate,record,step,strike,inspect} from '../core.mjs';
import {artwork} from '../print.mjs';
for(const motif of MOTIFS){
  const initial=makeOrigin(motif,42);
  assert.deepEqual(initial,makeOrigin(motif,42));
  assert.notDeepEqual(initial,makeOrigin(motif,331));
  for(const rule of Object.values(RULES))for(const phase of [0,1]){
    const p=readPlate({...record(newPlate(motif,42)),phase,rule});
    strike(p,17);
    const mother=pack(p.bits);
    for(let i=0;i<100;i++){step(p,1);if(i===2||i===58)strike(p,p.w*p.h-1);}
    const target=pack(p.bits);
    const loaded=readPlate(JSON.parse(JSON.stringify(record(p))));
    assert.deepEqual(loaded.bits,p.bits);
    for(let i=0;i<100;i++)step(p,-1);
    assert.equal(pack(p.bits),mother);
    for(let i=0;i<100;i++)step(p,1);
    assert.equal(pack(p.bits),target);
  }
  console.log(motif,'· all 3 rules × 2 initial phases × 100 steps + 3 timed strikes: exact replay');
}
const session=record(newPlate());
for(const patch of [{width:111},{generation:LIMIT+1},{phase:2},{origin:'0'},{origin:'b!00'},{rule:Array(16).fill(1)},{ink:'other'},{seed:-1},{format:'block-tide/0'},{strikes:[[3,0],[3,0]]},{strikes:[[2,999999]]}]){
  assert.throws(()=>readPlate({...session,...patch}));
}
const small=readPlate({...session,width:4,height:4,origin:'0000',generation:1,phase:0});
assert.deepEqual(inspect(small,0,0).pos,[15,12,3,0]);
const snap=record(small);
strike(small,11);strike(small,11);assert.deepEqual(record(small),snap);
step(small,-1);step(small,-1);assert.equal(small.t,0);
const end=readPlate({...snap,generation:LIMIT});step(end,1);assert.equal(end.t,LIMIT);
assert(artwork(small,false,true).includes(JSON.stringify(record(small))));
if(process.argv[2]){
  const example=readPlate(JSON.parse(readFileSync(process.argv[2],'utf8')));
  assert.equal(artwork(example,false,true),readFileSync(process.argv[3],'utf8'));
  console.log('Saved JSON reproduces the downloaded SVG byte-for-byte.');
}
console.log('Invalid files rejected: 11. Seam probe, strike cancellation, endpoints and SVG metadata verified.');
