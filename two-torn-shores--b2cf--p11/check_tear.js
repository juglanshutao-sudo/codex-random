'use strict';
const assert=require('node:assert/strict');
const E=require('./tear.js');
const {width:W,height:H}=E;
let pixelChecks=0, comparisons=0, changes=0;
for (const anchors of Object.values(E.samples)) {
  const {rows,fixed}=E.guided(anchors);
  const source=new Uint8ClampedArray(W*H*4);
  for(let i=0;i<source.length;i+=4) {source[i]=(i/4)%251;source[i+1]=(i/4)%239;source[i+2]=211;source[i+3]=255;}
  for (const seed of [0,2417,999999]) {
    const a=E.seam(anchors,seed),b=E.seam(anchors,seed);assert.deepEqual(a,b);
    const variation=E.seam(anchors,seed^4096);
    for(let y=0;y<H;y++) {assert.ok(Math.abs(a[y]-rows[y])<=15);if(fixed.has(y))assert.equal(a[y],rows[y]);}
    const differing=a.filter((x,y)=>x!==variation[y]).length;assert.ok(differing>200);changes+=differing;comparisons++;
    const [left,right]=E.split(source,a);
    for(let i=0;i<source.length;i+=4) {
      assert.equal(left[i+3]+right[i+3],255);
      for(let k=0;k<4;k++)assert.equal(left[i+k]+right[i+k],source[i+k]);pixelChecks++;
    }
  }
}
const base={format:'two-shores/1',scene:'departure',anchors:E.samples.line,seed:4,gap:1};
for (const bad of [{seed:-1},{seed:1.4},{gap:121},{scene:'x'},{anchors:[[.4,0],[.2,.0001],[.5,1]]},
                    {anchors:[[.5,0],[.3,.4]]},{anchors:[]},{anchors:[[.4,0],[1,1]]}])
  assert.throws(()=>E.validate({...base,...bad}));
console.log(JSON.stringify({pixelChecks,seedComparisons:comparisons,changedRows:changes,invalidInputs:8},null,2));
