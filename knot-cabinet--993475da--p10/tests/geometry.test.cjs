const test=require('node:test'), assert=require('node:assert/strict');
const {specs,project,analyze,visibleIntervals}=require('../geometry.js');
test('axial projection gives the tabulated 3, 4, 5 and 8 crossings at two resolutions',()=>{
  for(const n of [240,960]) specs.forEach((s,i)=>{
    const result=analyze(project(s,0,0,false,n));
    assert.equal(result.hits.length,[3,4,5,8][i]);
    assert.deepEqual(result.issues,[]);
  });
});
test('mirror reverses signs, reversing camera depth swaps each under and over',()=>{
  const pts=project(specs[0]), original=analyze(pts), mirror=analyze(project(specs[0],0,0,true));
  const flipped=analyze(pts.map(p=>({...p,z:-p.z})));
  original.hits.forEach((h,i)=>{
    assert.equal(h.sign,-mirror.hits[i].sign);
    assert.equal(h.under,flipped.hits[i].over);
    assert.equal(h.over,flipped.hits[i].under);
  });
});
test('cyclic, nested, disjoint and complete gaps',()=>{
  assert.deepEqual(visibleIntervals(100,[[2,10],[40,10],[43,3],[50,5]]),[[12,30],[55,92]]);
  assert.deepEqual(visibleIntervals(100,[]),[[0,100]]);
  assert.deepEqual(visibleIntervals(100,[[50,51]]),[]);
});
test('one bow-tie interpolation and unresolved, collinear fixtures',()=>{
  const points=[[-1,-1,-2],[1,1,0],[-1,1,4],[1,-1,2]].map(([x,y,z])=>({x,y,z}));
  const hit=analyze(points).hits[0]; assert.ok(hit); assert.equal(hit.x,0); assert.equal(hit.y,0);
  assert.equal(hit.depth,4); assert.ok(hit.under<hit.over);
  assert.ok(analyze(points.map(p=>({...p,z:0}))).issues.includes('unresolved depth'));
  const overlap=[[0,0],[2,0],[3,1],[3,0],[1,0],[-1,-1]].map(([x,y],i)=>({x,y,z:i}));
  assert.ok(analyze(overlap).issues.includes('overlapping strands'));
});
