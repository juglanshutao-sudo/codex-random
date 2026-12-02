'use strict';
const assert=require('node:assert/strict'), B=require('../score');
const scenarios=[
  ['default',B.initial().bars[0]],
  ['last subdivision','---------------A'],
  ['all on partner','BB-B------B--B--'],
  ['dense','ABABABABABABABAB']
];
const expectedFrame=(bpm,tick)=>Math.round(tick*22050*15/bpm);
for(const bpm of [45,113,173,200])for(const [kind,bar] of scenarios) for(const voice of ['A','B']) {
  const s={...B.initial(),bpm,bars:Array(4).fill(bar)};
  const {a,b,plan}=B.practice(s,2,voice), control=B.render(s,[2,2,2,2]);
  const target=voice==='A'?a:b, accomp=voice==='A'?b:a;
  assert.deepEqual(accomp,voice==='A'?control.b:control.a);
  const baseline=voice==='A'?control.a:control.b;
  assert.equal(target.length,expectedFrame(bpm,80));
  assert.deepEqual(target.subarray(0,expectedFrame(bpm,16)),baseline.subarray(0,expectedFrame(bpm,16)));
  for(const [j,pass] of plan.passes.entries()) {
    const tick=(j+1)*16, start=expectedFrame(bpm,tick), end=expectedFrame(bpm,tick+16);
    assert.equal(pass.frame,start);
    assert.equal(pass.entry,bar.includes(voice)?expectedFrame(bpm,tick+bar.indexOf(voice)):null);
    if(j===2)assert.ok(!target.subarray(start,end).some(x=>x));
    for(const [slot,c] of [...bar].entries())if(c===voice) {
      const pos=expectedFrame(bpm,tick+slot);
      // 18–28 ms is inside the attack but beyond possible spill from any previous sixteenth.
      for(let offset=400;offset<620;offset++) {
        const gain=[1,.25,0,1][j];
        assert.ok(Math.abs(target[pos+offset]-gain*baseline[pos+offset])<=1);
      }
    }
  }
  console.log(JSON.stringify({bpm,kind,voice,frames:target.length,mutedPassPeak:0,partnerMismatches:0,entrySamples:plan.passes.map(p=>p.entry)}));
}
assert.throws(()=>B.practice(B.initial(),4,'A'));assert.throws(()=>B.practice(B.initial(),0,'X'));
