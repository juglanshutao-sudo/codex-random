const assert=require('node:assert/strict');
const m=require('../model.js');
const keys=m.faces.flat().map(e=>e.side+e.leaf);
assert.equal(new Set(keys).size,18);
assert.deepEqual(['F','R'].flatMap(s=>m.raw.map((_,i)=>s+(i+1))).filter(e=>!keys.includes(e)),['R1','R10']);
for(const face of m.faces) {
  assert.equal(face.length,6);
  for(let i=1;i<6;i++) assert.ok(Math.abs(face[i].angle-face[i-1].angle-60)<1e-6);
  for(const e of face) {
    const [p,q,r]=e.vertices.map(i=>m.raw[e.leaf-1][i]);
    const area=(q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0]);
    assert.equal(area>0,e.side==='F');
  }
}
for(const hinges of [[3,6,9],[1,4,7]]) {
  const {leaves}=m.fold(hinges);
  assert.ok(leaves[0].every(a=>leaves[9].some(b=>Math.hypot(a[0]-b[0],a[1]-b[1])<1e-7)));
}
console.log(JSON.stringify(m.faces.map(face=>face.map(e=>e.side+e.leaf+'@'+e.vertices.join('')))));
for(const a of [0,1,2]) for(const b of [0,1,2].filter(i=>i!==a)){
  const visible=m.exposed(a,b);
  assert.equal(new Set(visible.map(e=>e.slot)).size,6);
  assert.ok(visible.every(e=>e.face===a&&new Set(e.order).size===3));
}
for(const a of [0,1,2])for(const b of [0,1,2].filter(i=>i!==a)){
  const corners=m.exposed(a,b).map(e=>e.pinch);
  assert.equal(corners.filter(Boolean).length,3);
  assert.ok(corners.every((pinch,i)=>pinch!==corners[(i+1)%6]));
}
