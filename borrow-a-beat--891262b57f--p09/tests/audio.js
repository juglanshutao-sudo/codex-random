'use strict';
const assert=require('node:assert/strict'), Beat=require('../score');
const initial=Beat.initial();
for(const bpm of [45,90,113,200]) for(const voices of [['wood','rim'],['palm','tap']]) {
  const score={...initial,bpm,voices};
  for(const bars of [[0,1,2,3],[3]]) {
    const {a,b,notes}=Beat.render(score,bars), objective=[];
    bars.forEach((bar,j)=>[...score.bars[bar]].forEach((c,i)=>{
      if(c!=='-')objective.push([Math.round((16+16*j+i)*22050*60/(4*bpm)),c]);
    }));
    assert.deepEqual(notes.map(n=>[n.frame,n.owner]),objective);
    assert.equal(a.length,Math.round((1+bars.length)*4*22050*60/bpm));
    const start=Beat.frame(bpm,16);
    assert.deepEqual(a.subarray(0,start),b.subarray(0,start));
    const oneBeat=Beat.frame(bpm,4);
    assert.ok(a.subarray(0,oneBeat).some(x=>x!==0));
    for(const [sample,owner] of objective) {
      const plane=owner==='A'?a:b;
      assert.ok(plane.subarray(sample+1,sample+35).some(x=>x!==0));
    }
    const duet=Beat.wav([a,b]), left=Beat.wav([a]),right=Beat.wav([b]);
    const mix=new DataView(duet.buffer),l=new DataView(left.buffer),r=new DataView(right.buffer);
    assert.equal(mix.getUint16(22,true),2);
    for(let i=0;i<a.length;i++) {
      assert.equal(mix.getInt16(44+4*i,true),l.getInt16(44+2*i,true));
      assert.equal(mix.getInt16(46+4*i,true),r.getInt16(44+2*i,true));
    }
    console.log(JSON.stringify({bpm,voices,bars:bars.length,events:notes.length,frames:a.length,unequalSamples:0}));
  }
}
const dense={...initial,bars:Array(4).fill('A'.repeat(16))};
assert.ok(Beat.valid(dense));
const allA=Beat.render({...dense,bpm:200});
assert.ok(!allA.b.subarray(Beat.frame(200,16)).some(x=>x));
assert.equal(Beat.stats(dense).count,64);
assert.equal(Beat.transfer(dense,0,0).bars[0][0],'B');
assert.equal(Beat.changeMotif(dense,3).bars[3][3],'-');
assert.throws(()=>Beat.changeMotif({...initial,bars:Array(4).fill('A'+'-'.repeat(15))},0));
assert.throws(()=>Beat.clean({...initial,bars:['-'.repeat(16),...initial.bars.slice(1)]}));
assert.throws(()=>Beat.clean({...initial,bpm:0}));
assert.throws(()=>Beat.clean({...initial,voices:['__proto__','rim']}));
assert.ok(Beat.paper(dense,'B').includes('休止整小节，继续数四拍'));
