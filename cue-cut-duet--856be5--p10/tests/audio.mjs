import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {BEAT,BPM,LENGTH,RATE,composition,gain,makeSample,position,render,validate,wav} from '../engine.mjs';
import {flipGate,setMidpoint} from '../performance.mjs';

const digest = bytes => createHash('sha256').update(bytes).digest('hex');
const root = new URL('../demo/',import.meta.url);
const put=(name,bytes)=>writeFileSync(new URL(name,root),bytes);
const fresh=composition(), reference=render(fresh,makeSample(0));
const rms=pcm=>Math.sqrt(pcm.reduce((sum,x)=>sum+x*x,0)/pcm.length);
function roundTrip(bytes,pcm) {
  const b=Buffer.from(bytes);
  assert.equal(b.toString('ascii',0,4),'RIFF'); assert.equal(b.toString('ascii',8,12),'WAVE');
  assert.equal(b.readUInt32LE(24),RATE); assert.equal(b.readUInt16LE(22),1);
  assert.equal(b.readUInt16LE(34),16); assert.equal(b.readUInt32LE(40),pcm.length*2);
  assert.equal(b.length,44+pcm.length*2);
  let error=0;
  for(let i=0;i<pcm.length;i++) {
    const actual=b.readInt16LE(44+i*2);
    assert.equal(actual,Math.round(pcm[i]*32767) || 0);
    error=Math.max(error,Math.abs(actual/32767-pcm[i]));
  }
  return error;
}
const variant={...fresh,gate:flipGate(fresh.gate,3)};
const edited=render(variant,makeSample(0));
const frameBeat=BEAT*RATE;
let differences=0, outsideDifferences=0;
for(let i=0;i<reference.length;i++) {
  if(reference[i]===edited[i]) continue;
  differences++;
  if(i<3*frameBeat || i>4*frameBeat+.003*RATE) outsideDifferences++;
}
assert(differences>frameBeat*.55); assert.equal(outsideDifferences,0);
const mid=setMidpoint(fresh.disc,2,.03);
for (let i=0;i<=200;i++) {
  const t=i/25;
  if (t<2 || t>3) assert(Math.abs(position(mid,t)-position(fresh.disc,t))<1e-10);
}
const samples=[0,1,2].map(i=>makeSample(i));
const sampleHashes=samples.map(s=>digest(Buffer.from(wav(s))));
assert.equal(new Set(sampleHashes).size,3);
for (const s of samples) assert(rms(s)>.08 && rms(s)<.6);
const examples=[['tide-dialogue',fresh,reference],['answer-cut',variant,edited]];
for(const [name,score,pcm] of examples) {
  assert.equal(pcm.length,RATE*LENGTH);
  put(name+'.json',JSON.stringify(score,null,2)+'\n'); put(name+'.wav',Buffer.from(wav(pcm)));
}
const bad=[null,{}, {...fresh,sample:3},{...fresh,bpm:BPM+1},{...fresh,gate:[[0,.3]]},{...fresh,disc:[[0,.1],[0,.3],[8,.4]]},{...fresh,disc:[[0,.1],[8,Infinity]]},{...fresh,disc:[[0,0],[9,1]]}];
bad.forEach(s=>assert.throws(()=>validate(s)));
const error=roundTrip(readFileSync(new URL('tide-dialogue.wav',root)),reference);
const metrics={sampleRate:RATE, frames:reference.length, seconds:LENGTH, writtenWavBytes:reference.length*2+44, maximumDecodedError:error, sampleHashes, originalRms:rms(reference), alternateRms:rms(edited), changedFrames:differences, unexpectedChangedFrames:outsideDifferences, rejectedScores:bad.length};
if(process.argv.length===4) {
  const s=validate(JSON.parse(readFileSync(process.argv[2])));
  const pcm=render(s,makeSample(s.sample));
  metrics.browserExportError=roundTrip(readFileSync(process.argv[3]),pcm);
  metrics.browserWavSha=digest(readFileSync(process.argv[3]));
}
console.log(JSON.stringify(metrics,null,2));
