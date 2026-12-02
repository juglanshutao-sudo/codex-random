const assert = require("node:assert/strict");
const f = require("../model.js");
const r = {left:17.25, top:48.5, width:311.5, height:249.2};
for (let y=0; y<f.H; y++) for(let x=0; x<f.W; x++){
  assert.deepEqual(f.cell(r.left+(x+.5)*r.width/f.W,r.top+(y+.5)*r.height/f.H,r),[x,y]);
}
assert.equal(f.cell(r.left+r.width,r.top,r),null);
assert.equal(f.cell(r.left-0.01,r.top,r),null);
const p=f.make("Three holds",[f.blank(40),f.blank(373),f.blank(87)]);
const m=f.timing(p);
assert.deepEqual([0,39,40,412,413,499,500].map(t=>f.frameAt(t,m)),[0,0,1,1,2,2,0]);
let points=[]; f.line([1,2],[4,5],(x,y)=>points.push([x,y]));
assert.deepEqual(points,[[1,2],[2,3],[3,4],[4,5]]);
console.log("PASS 1280 fractional-scale pointer cell centres; right/outside excluded.");
console.log("PASS 7 unequal hold boundaries and wrap, including 373ms blank.");
console.log("PASS sparse pointer samples interpolate the diagonal.");
