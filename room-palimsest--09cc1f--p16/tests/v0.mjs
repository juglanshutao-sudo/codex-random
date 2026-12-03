import assert from 'node:assert/strict';
import {RATE,ROOMS,STOPS,convolve,generations,levels,original,response,fft} from '../dsp.mjs';

const phrase=original();
const identity=convolve(phrase,Float32Array.of(1));
let err=0;
for(let i=0;i<phrase.length;i++) err=Math.max(err,Math.abs(identity[i]-phrase[i]));
assert(err<1e-6);
const signal=Float32Array.from({length:RATE},(_,i)=>.1*(Math.sin(2*Math.PI*500*i/RATE)+Math.sin(2*Math.PI*2000*i/RATE)));
const filter=new Float32Array(65);
for(let i=0;i<filter.length;i++){
  const taper=.5-.5*Math.cos(2*Math.PI*i/64);
  filter[i]=taper*(Math.cos(2*Math.PI*500*i/RATE)+.8*Math.cos(2*Math.PI*2000*i/RATE));
}
function magnitudeAt(x,f){let re=0,im=0;for(let i=0;i<x.length;i++){const a=2*Math.PI*f*i/RATE;re+=x[i]*Math.cos(a);im+=x[i]*Math.sin(a);}return Math.hypot(re,im);}
const two=generations(signal,filter);
const ratios=STOPS.map(g=>magnitudeAt(two.get(g),500)/magnitudeAt(two.get(g),2000));
assert(ratios.every((x,i)=>i===0||x>ratios[i-1]));
assert(Math.abs(ratios[3]-1.25**8)<.01);
function bandFraction(x,center){
  const n=2**Math.ceil(Math.log2(x.length)), re=new Float64Array(n), im=new Float64Array(n);
  re.set(x);fft(re,im);let total=0,band=0;
  for(let k=1;k<n/2;k++){const p=re[k]**2+im[k]**2;total+=p;if(Math.abs(k*RATE/n-center)<15)band+=p;}
  return band/total;
}
const real={};
for(const [id,room] of Object.entries(ROOMS)){
  const gens=generations(phrase,response(room));
  real[id]=STOPS.map(g=>{const y=gens.get(g), l=levels(y), band=bandFraction(y,room.modes[0][0]);assert(l.peak<=.881&&l.rms>.005);assert(y.length<=phrase.length+2*RATE);return {generation:g,samples:y.length,rms:l.rms,peak:l.peak,primaryBandFraction:band};});
  assert(real[id][3].primaryBandFraction>real[id][0].primaryBandFraction+.2);
}
assert.deepEqual([...generations(new Float32Array(20),Float32Array.from([1,.4])).get(8)],Array(28).fill(0));
const truncated=convolve(Float32Array.from({length:1300},()=>1),Float32Array.of(1,1),1100);
assert.equal(truncated.length,1100);assert.equal(truncated.at(-1),0);
console.log(JSON.stringify({identityMaxAbsError:err,twoToneAmplitudeRatios:ratios,real,zeroAndCutoff:'pass'},null,2));
