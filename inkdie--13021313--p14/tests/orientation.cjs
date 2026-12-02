const assert=require('node:assert/strict'),G=require('../engine.js');
// Independent geometry: rotate each face normal about the X or Y axis.
const normals=[[0,0,1],[0,-1,0],[1,0,0],[-1,0,0],[0,1,0],[0,0,-1]];
const slots=[0,5,1,4,2,3].map(i=>normals[i].join());
const q=[{normal:normals,pose:G.initialPose}],seen=new Set();
for(let i=0;i<q.length;i++){
  const {normal,pose}=q[i];if(seen.has(pose.join()))continue;seen.add(pose.join());
  for(const d of 'NESW'){
    const rotated=normal.map(([x,y,z])=>({N:[x,-z,y],E:[z,y,-x],S:[x,z,-y],W:[-z,y,x]})[d]);
    const expected=slots.map(slot=>1+rotated.findIndex(v=>v.join()===slot)),actual=G.rotate(pose,d);
    assert.deepEqual(actual,expected);q.push({normal:rotated,pose:actual});
  }
}
assert.equal(seen.size,24);
const l={map:['.r..b.'],start:[0,0],goals:[],limit:8};
let s=G.initial(l);
for(const d of 'EEEE')s=G.step(l,s,d);
assert.equal(s.ink[2],'r'); assert.equal(s.ink[s.pose[1]-1],'b');
console.log('24 spatial orientations and 96 directed rotations match an independent normal-vector model.');
