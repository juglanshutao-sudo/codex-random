const assert=require('node:assert/strict'), crypto=require('node:crypto');
const E=require('../synth.js');
const hash=r=>crypto.createHash('sha256').update(E.wav(r)).digest('hex');
const example=E.example(),original=hash(E.render(example));
const changed=E.example();changed.seed++;
const changedHash=hash(E.render(changed));assert.notEqual(original,changedHash);
const full=E.example();full.wind=full.wind.map(()=>[1,0]);full.strings=full.strings.map(()=>({angle:0,note:72}));
const loud=E.render(full);
let peak=0;for(let i=0;i<loud.left.length;i++)peak=Math.max(peak,Math.abs(loud.left[i]),Math.abs(loud.right[i]));
assert(peak>0.1&&peak<.999);assert(loud.left.at(-1)===0);
const reverse=E.example();reverse.strings=reverse.strings.map(()=>({angle:180,note:72}));reverse.wind=reverse.wind.map(()=>[1,0]);
assert(E.render(reverse).left.every(x=>x===0));
let invalid=0;
for(const mutation of [s=>s.wind.pop(),s=>s.wind[3][0]=NaN,s=>s.wind[1][1]=800,s=>s.seed=-1,s=>s.strings.pop(),s=>s.strings[0].note=73,s=>s.title='',s=>s.format='other']){
  const score=E.example();mutation(score);assert.throws(()=>E.validate(score));invalid++;
}
console.log(JSON.stringify({original,changedHash,allStringsMaximumWindPeak:peak,allReversedSilent:true,invalidInputsRejected:invalid},null,2));
