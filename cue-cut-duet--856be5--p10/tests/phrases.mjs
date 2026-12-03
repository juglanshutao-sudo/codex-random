import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {BEAT,RATE,composition,position,render,segment,validate,makeSample} from '../engine.mjs';
import {phraseEdit,gateDifferences,flipGate} from '../performance.mjs';

const source = composition(), sample = makeSample(0);
const snapshot = JSON.stringify(source);
const gate = (points,t) => points[segment(points,t)][1];
let cases = 0, probes = 0;
for (const length of [1,2,4,8]) {
  for (let start=0;start<=8-length;start++) {
    for (let from=0;from<=8-length;from++) {
      for (const reverse of [false,true]) {
        const next = validate(phraseEdit(source,{start,length,source:from,track:'both',reverse}));
        cases++;
        for (let n=0;n<1600;n++) {
          const t=(n+.37)/200, offset=t-start, inside=offset>=0 && offset<length;
          const expected = inside ? from+(reverse?length-offset:offset) : t;
          assert.equal(gate(next.gate,t),gate(source.gate,expected));
          const join = .012 / BEAT;
          if (!inside || (offset >= join || start === 0) && (offset <= length-join || start+length === 8)) {
            assert.ok(Math.abs(position(next.disc,t)-position(source.disc,expected))<1e-10);
          }
          probes++;
        }
      }
    }
  }
}
for (const track of ['disc','gate']) {
  const other=track==='disc'?'gate':'disc';
  assert.strictEqual(phraseEdit(source,{start:3,length:2,track,reverse:true})[other],source[other]);
}
assert.equal(JSON.stringify(source),snapshot);
assert.deepEqual(gateDifferences(source.gate,flipGate(source.gate,7)),[
  {beat:7,start:7,end:7.73,value:0},{beat:7,start:7.73,end:8,value:1}
]);
const next=phraseEdit(source,{start:3,length:2,track:'both',reverse:true});
const original=render(source,sample), edited=render(next,sample);
let changed=0, outside=0;
for(let i=0;i<edited.length;i++) if(edited[i]!==original[i]) {
  changed++;
  if(i<3*BEAT*RATE || i>(5*BEAT+.003)*RATE) outside++;
}
assert(changed>20000); assert.equal(outside,0);
if (process.argv.length === 3) {
  assert.deepEqual(JSON.parse(readFileSync(process.argv[2])),next);
}
console.log(JSON.stringify({cases,probes,unchangedSource:true,otherTrackPreserved:true,
  localSpliceMilliseconds:12,changedPcmFrames:changed,changedOutsideWindowAndGateRelease:outside},null,2));
