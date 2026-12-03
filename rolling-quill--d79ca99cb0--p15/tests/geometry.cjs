const assert=require('node:assert/strict');
const Q=require('../core.js');
const cases=[
 [[1,1],[4,5],[0,8],[-3,4]],
 [[0,0],[11,0],[13,5],[8,10],[-2,7]],
 [[-8,5],[0,-9],[10,8]],
 [[-2,-2],[2,-2],[2,2],[-2,2]]
];
let maxGap=0, maxDrift=0, minHeight=0, checks=0;
for(const vertices of cases) {
  const doc={version:1,title:'试卷',vertices,pens:[{at:[-19,13],ink:'#904900'}],cycles:3};
  const m=Q.compile(doc), points=[...vertices,doc.pens[0].at];
  for (const [i,e] of m.events.entries()) {
    for(const t of [0,.01,.25,.56,.89,1]){
      const pivot=Q.transform(e,vertices[e.i],t);
      maxDrift=Math.max(maxDrift,Math.hypot(pivot[0]-e.x,pivot[1]));
      for(const v of vertices) minHeight=Math.min(minHeight,Q.transform(e,v,t)[1]);
      const [a,b]=points.slice(0,2).map(p=>Q.transform(e,p,t));
      maxDrift=Math.max(maxDrift,Math.abs(Math.hypot(a[0]-b[0],a[1]-b[1])-Math.hypot(...vertices[1].map((v,j)=>v-vertices[0][j]))));
      checks++;
    }
    if(i+1<m.events.length) for(const p of points){
      const a=Q.transform(e,p,1), b=Q.transform(m.events[i+1],p,0);
      maxGap=Math.max(maxGap,Math.hypot(a[0]-b[0],a[1]-b[1]));
    }
  }
  for (const p of points){
    const a=Q.transform(m.events[0],p,0), b=Q.transform(m.events.at(-1),p,1);
    assert.ok(Math.hypot(b[0]-a[0]-3*m.perimeter,b[1]-a[1])<1e-8);
  }
  for(const bad of [[[0,0],[3,3],[0,3],[3,0]],[[0,0],[4,0],[1,1],[0,4]],[[0,0],[2,0],[3,0],[1,4]]]) assert.throws(()=>Q.validate({...doc,vertices:bad}));
}
assert.ok(maxGap<1e-8 && maxDrift<1e-8 && minHeight>-1e-8);
console.log(JSON.stringify({shapes:cases.length,poses:checks,maxGapMM:maxGap,maxDriftMM:maxDrift,minVertexHeightMM:minHeight,perimeterTranslation:'passed',badOutlines:'rejected'},null,2));
