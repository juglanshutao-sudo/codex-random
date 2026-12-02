const {test}=require('node:test');
const a=require('node:assert/strict');
const {tone,analysis,synthesize,wav}=require('./core.js');
const x=tone(16000,1,[[500,.3],[2500,.2]]);
const error=(x,y)=>Math.sqrt(x.reduce((s,v,i)=>s+(v-y[i])**2,0)/x.length);
test('unity reconstruction includes both endpoints',()=>{
 const y=synthesize(analysis(x),new Map());
 a.ok(error(x,y)<1e-6);
 a.ok(Math.abs(x.at(-1)-y.at(-1))<1e-6);
});
test('masked bins isolate a low tone',()=>{
 const s=analysis(x), mask=new Map();
 for(let f=0;f<s.frames.length;f++) for(let b=0;b<42;b++) mask.set(f*257+b,0);
 const y=synthesize(s,mask);
 a.ok(error(y,tone(16000,1,[[2500,.2]]))<.008);
});
test('WAV PCM layout and clipping',()=>{
 const b=new DataView(wav(Float32Array.of(-2,.5,2),16000));
 a.equal(b.getUint32(24,true),16000); a.equal(b.getUint32(40,true),6);
 a.equal(b.getInt16(44,true),-32768); a.equal(b.getInt16(48,true),32767);
});
