import assert from 'node:assert/strict';
import {read,render,angleDelta,BEAT} from '../engine.mjs';
const r=8000, input=new Float32Array(8001);
input[1999]=.2; input[2000]=1; input[2001]=.4;
const peaks=[], gate=[[0,1]];
for(const [from,to,seconds] of [[0,1,1],[1,0,1],[0,1,.5]]){
 const pcm=render({disc:[[0,from],[seconds/BEAT,to]],gate},input,0,r,r);
 peaks.push(pcm.indexOf(Math.max(...pcm)));
}
assert.deepEqual(peaks,[2000,6000,1000]);
const gated=render({disc:[[0,0],[1/BEAT,1]],gate:[[0,1],[.2/BEAT,0],[.3/BEAT,1]]},new Float32Array(8001).fill(1),0,r,r);
assert(gated.slice(1630,2400).every(x=>x===0));
assert(render({disc:[[0,.5],[8,.5]],gate},input,0,r,r).every(x=>x===0));
assert.equal(read(input,-1),input[0]); assert.equal(read(input,2),input.at(-1));
const turn=angleDelta(-Math.PI+.01,Math.PI-.01);
assert(Math.abs(turn-.02)<1e-10);
console.log(JSON.stringify({rate:r,observedPeaks:peaks,closedFramesZero:770,wrapRadians:turn,stillSilent:true}));
