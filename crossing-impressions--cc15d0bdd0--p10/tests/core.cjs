const assert=require('node:assert/strict');
const {analyze,validateFile,family,motifs,palettes}=require('../core.js');
require('../print.js');
const triple=[[10,90],[50,50],[90,10]];
const a=analyze(triple);
assert.equal(a.events.length,1);
assert.equal(a.events[0].at,'1/2');
assert.deepEqual(a.events[0].pairs,[[0,1],[0,2],[1,2]]);
assert.deepEqual(a.slabs.map(s=>s.order),[[0,1,2],[2,1,0]]);
assert.deepEqual(analyze([[0,20],[20,0],[60,90],[90,60]]).events[0].pairs,[[0,1],[2,3]]);
assert.deepEqual(analyze([[0,30],[0,10],[10,20]]).slabs[0].order,[1,0,2]);
assert.equal(analyze([[0,10],[10,20]]).events.length,0);
assert.throws(()=>analyze([[10,20],[10,20]]));
assert.deepEqual(family(24),family(24));
let checked=0;
for(let seed=1;seed<=100;seed++){
  const lines=family(seed), {events,slabs}=analyze(lines);
  const inversions=lines.reduce((count,l,i)=>count+lines.slice(i+1).filter(r=>(l[0]-r[0])*(l[1]-r[1])<0).length,0);
  assert.equal(events.reduce((s,e)=>s+e.pairs.length,0),inversions);
  for(const s of slabs){
    const x=(s.a+s.b)/2;
    const ys=s.order.map(i=>lines[i][0]*(1-x)+lines[i][1]*x);
    assert.deepEqual(ys,[...ys].sort((a,b)=>a-b));checked++;
  }
}
const w={title:'折潮',lines:motifs[0].lines,inks:palettes[0].colors,scan:.78};
const obj={format:'crossing-impressions/1',work:w,proofs:[w]};
assert.deepEqual(validateFile(JSON.parse(JSON.stringify(obj))),obj);
assert.throws(()=>validateFile({...obj,proofs:[{...w,inks:['<svg>']}]}));
assert.equal(PressPrint.sheet(w),PressPrint.sheet(w));
assert.match(PressPrint.sheet(w,{plate:1}),/PLATE 2/);
assert.doesNotMatch(PressPrint.sheet({...w,scan:0}),/inkscape:groupmode=/);
console.log('PASS simultaneous, disjoint, endpoint, parallel, duplicate, deterministic seed, independent inversion oracle across 100 families / '+checked+' slabs, file validation, print plates.');
