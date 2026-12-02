import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {newAtlas,portablePair} from '../src/model.mjs';
import {makeWitness,verifyWitness,readEndpoint} from '../src/recovery.mjs';
const plate=newAtlas().plates[0];
const a=portablePair(plate,-17), b=portablePair(plate,84);
for(const [end,other] of [[b,a],[a,b],[a,a]]){
  const report=makeWitness(end,other);
  assert.equal(report.result.matched,true);assert.deepEqual(report.result.reconstructed,other.pair);
  assert.deepEqual(verifyWitness(JSON.parse(JSON.stringify(report))),report.result);
}
const bad=structuredClone(a);bad.pair[0]='1'+bad.pair[0].slice(1);if(bad.pair[0]===a.pair[0])bad.pair[0]='0'+bad.pair[0].slice(1);
const mismatch=makeWitness(b,bad);assert.deepEqual(mismatch.result.mismatches,[[0],[]]);assert.equal(verifyWitness(mismatch).matched,false);
const forged=structuredClone(mismatch);forged.result.matched=true;assert.throws(()=>verifyWitness(forged));
assert.throws(()=>makeWitness(b,{...a,rule:(a.rule+1)%256}));assert.throws(()=>makeWitness(b,{...a,pair:['1','0']}));
assert.throws(()=>readEndpoint(newAtlas()));assert.throws(()=>readEndpoint({...a,pair:['101','22']}));
if(process.argv[2])assert.equal(verifyWitness(JSON.parse(readFileSync(process.argv[2]))).matched,true);
console.log('PASS: backward, forward and zero-distance recovery, exact mismatch index, independently recomputed witness, rejection of forged result, incompatible rules and widths, malformed endpoints.');
