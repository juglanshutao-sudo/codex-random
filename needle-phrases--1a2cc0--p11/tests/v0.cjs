const assert=require('node:assert/strict');
const {presets,render,sampleAt,check}=require('../dsp.js');
const score={...presets[0],bpm:120,gates:'1'.repeat(16)};
const ramp=Float32Array.from({length:17},(_,i)=>i/16);
function compare(name,positions,input,expected,gates=score.gates) {
  const result=render({...score,positions,gates},input,8,0);
  assert.equal(result.length,expected.length);
  let error=0;
  for(let i=0;i<result.length;i++) error=Math.max(error,Math.abs(result[i]-expected[i]));
  assert(error<1e-6,name); console.log(name, 'frames', result.length, 'max error',error);
}
const forward=Array.from({length:9},(_,i)=>i*12.5);
compare('forward',forward,ramp,Array.from({length:16},(_,i)=>i/16));
compare('reverse',[...forward].reverse(),ramp,Array.from({length:16},(_,i)=>(16-i)/16));
compare('half speed',forward.map(p=>p/2),ramp,Array.from({length:16},(_,i)=>i/32));
const impulse=new Float32Array(17);impulse[5]=1;
compare('reverse impulse',[...forward].reverse(),impulse,Array.from({length:16},(_,i)=>Number(i===11)));
compare('half speed impulse',forward.map(p=>p/2),impulse,[0,0,0,0,0,0,0,0,0,.5,1,.5,0,0,0,0]);
compare('stop',Array(9).fill(41),ramp,Array(16).fill(0));
compare('closed steps',forward,ramp,Array.from({length:16},(_,i)=>i%2?0:i/16),'10'.repeat(8));
assert.throws(()=>sampleAt(ramp,16.1));assert.throws(()=>check({...score,positions:forward.map(x=>x-1)}));
const p=render({...score,bpm:137},ramp,32000);assert.equal(p.length,Math.round(32000*240/137));
console.log('fractional tempo frames',p.length,'invalid positions rejected');
