const {compile,defaults,wav,render}=require('../engine.js');
const assert=require('node:assert/strict');
const results=[];
for(const terminal of ['answer','busy','ring']){
  const score=compile({...defaults,terminal});
  const stems=[0,1,2].map(i=>new Int16Array(wav(score,render(score,i)).buffer,44));
  const mix=new Int16Array(wav(score).buffer,44);
  let maxError=0, energy=[0,0,0];
  for(let i=0;i<mix.length;i++){
    maxError=Math.max(maxError,Math.abs(mix[i]-stems.reduce((s,x)=>s+x[i],0)));
    stems.forEach((s,ch)=>energy[ch]+=s[i]*s[i]);
  }
  assert.ok(maxError<=1);
  const first=score.events.find(e=>e.kind==='dial');
  assert.ok(stems[0].slice((first.frame+4000)*2,(first.frame+6000)*2).every(v=>v===0));
  assert.ok(stems[2].slice((first.frame+4000)*2,(first.frame+6000)*2).some(v=>v!==0));
  assert.ok(energy.every(v=>v>0));
  results.push({terminal,frames:score.frames,maxSumErrorLSB:maxError,
    rms:energy.map(e=>+(Math.sqrt(e/mix.length)/32768).toFixed(6))});
}
console.log(JSON.stringify(results,null,2));
