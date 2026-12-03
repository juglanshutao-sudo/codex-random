const assert = require('node:assert/strict');
const fs = require('node:fs');
const Draft = require('../draft.js'), Loom = require('../engine.js'), Paper = require('../render.js');
const sample = Draft.validate(Draft.sample());
assert.deepEqual(Draft.validate(JSON.parse(fs.readFileSync('examples/ravine.tablet.json'))),sample);
assert.equal(Paper.sheet(sample),fs.readFileSync('examples/ravine.score.html','utf8'));
let sequences=0;
for(const thread of ['S','Z']) for(let start=0;start<4;start++) for(let bits=0;bits<256;bits++){
  const turns=Array.from({length:8},(_,i)=>(bits>>i&1)?'F':'B');
  const p={cards:[{holes:[0,1,2,3],thread,start}],picks:turns};
  const run=Loom.simulate(p,2);let net=0,peak=0;
  for(const [i,turn] of [...turns,...turns].entries()){
    const prev=net;net+=turn==='F'?1:-1;peak=Math.max(peak,Math.abs(net));
    const s=run.rows[i][0],h=((start-Math.min(prev,net))%4+4)%4;
    assert.equal(s.hole,'ABCD'[h]);assert.equal(s.color,h);assert.equal(s.twist,net);
    assert.equal(s.reverse,i>0&&turn!==turns[(i-1)%8]);assert.equal(s.slant,(thread==='S')===(turn==='F')?'/':'\\');
  }
  assert.equal(run.peaks[0],peak);sequences++;
}
assert.deepEqual(Draft.groups('FFBFFB'),[{first:1,last:2,turn:'F'},{first:3,last:3,turn:'B'},{first:4,last:5,turn:'F'},{first:6,last:6,turn:'B'}]);
for(const patch of [{cards:[]},{picks:['FX']},{name:''},{format:'other'},{palette:[{name:'x',hex:'red'}]}])assert.throws(()=>Draft.validate({...sample,...patch}));
console.log(JSON.stringify({roundTrip:true,sequences,steps:16*sequences,invalidCases:5}));
