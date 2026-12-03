const assert=require('node:assert/strict'), {createHash}=require('node:crypto');
const E=require('../synth.js'), s=E.example();
const digest=r=>createHash('sha256').update(E.wav(r)).digest('hex');
function caseAt(angle,power){
  const score=structuredClone(s);score.wind=score.wind.map(()=>[power,angle]);
  return E.render(score);
}
const rms=(arr,a,b)=>Math.sqrt(arr.subarray(a*E.RATE,b*E.RATE).reduce((s,v)=>s+v*v,0)/((b-a)*E.RATE));
const power=r=>[rms(r.left,5,6),rms(r.right,5,6)];
const north=caseAt(0,.8),east=caseAt(90,.8),quiet=caseAt(0,0), e=power(east),n=power(north);
const tail=rms(north.left,16,16.5),end=rms(north.left,18.8,19);
assert(n[0]/n[1]>2&&e[1]/e[0]>2&&tail>.01&&end<.001);
assert.equal(rms(quiet.left,0,19)+rms(quiet.right,0,19),0);
let reg=2;const regs=Array.from({length:120},(_,i)=>reg=E.register(reg,.51+.02*Math.sin(i)));
assert.deepEqual([...new Set(regs)],[2]);
const a=digest(north),b=digest(caseAt(0,.8));assert.equal(a,b);
console.log(JSON.stringify({rate:E.RATE,northLR:n,eastLR:e,quietLR:power(quiet),firstHalfSecondOfRelease:tail,last200ms:end,boundaryOscillationRegisters:[...new Set(regs)],repeatWavHashes:[a,b]},null,2));
