import fs from 'node:fs';
import assert from 'node:assert/strict';
import {RATE,ROOMS,STOPS,original,response,generations} from '../dsp.mjs';
import {decodeWav,encodeWav,programme,spectrogram} from '../media.mjs';
const source=original(),gens=generations(source,response(ROOMS.stair));
const p=programme(gens,8),wav=encodeWav(p);
assert.equal(p.length,STOPS.reduce((n,g)=>n+gens.get(g).length,0)+3*.35*RATE);
const q=new DataView(wav);
let offset=0,error=0;
for(const g of STOPS){
 const x=gens.get(g);
 for(let i=0;i<x.length;i++)error=Math.max(error,Math.abs(q.getInt16(44+2*(offset+i),true)/32767-x[i]));
 offset+=x.length;
 if(g!==8){assert(p.subarray(offset,offset+.35*RATE).every(v=>v===0));offset+=.35*RATE;}
}
assert(error<=.5/32767);
assert.throws(()=>decodeWav(new Uint8Array(1).buffer),/RIFF/);
assert.throws(()=>decodeWav(encodeWav(new Float32Array(8*RATE+1))),/8 秒/);
assert.throws(()=>decodeWav(encodeWav(new Float32Array(3)).slice(0,47)),/完整/);
assert(decodeWav(encodeWav(new Float32Array(1))).every(v=>v===0));
const plot=spectrogram(new Float32Array(20),20);
assert(plot.values.every(v=>v===0));
fs.writeFileSync(new URL('../samples/door-original.wav',import.meta.url),Buffer.from(encodeWav(source)));
fs.writeFileSync(new URL('../samples/stair-generation-8.wav',import.meta.url),Buffer.from(encodeWav(gens.get(8))));
console.log(JSON.stringify({wavFrames:p.length,sampleRate:RATE,maxPcmError:error,exportDuration:p.length/RATE,additionalChecks:'RIFF, duration, truncation, silence, spectral floor, intermission samples'},null,2));
