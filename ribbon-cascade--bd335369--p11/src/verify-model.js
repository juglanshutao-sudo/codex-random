const a = require('node:assert/strict'), M=require('./model.js');
let samples=0,maxError=0,maxBad=0, minOcclusionGap=Infinity;
const dist=(p,q)=>Math.hypot(p[0]-q[0],p[1]-q[1]);
const prints={};
for(const mode of ['glove','hands']){
  prints[mode]=[];
  for(let k=0;k<=600;k++){
    const t=k/100;
    const panels=Array.from({length:6},(_,i)=>M.pose(mode,t,i));
    for(let i=0;i<5;i++){
      const u=panels[i],v=panels[i+1];
      a.ok(Math.min(dist(u.n,v.n),dist(u.s,v.s))<1e-8);
      for(const lane of M.lanes){
        const run=dist(u[lane.exit.toLowerCase()],v[lane.enter.toLowerCase()]);
        maxError=Math.max(maxError,Math.abs(run-M.length));samples++;
      }
      maxBad=Math.max(maxBad,Math.abs(dist(u.n,v.n)-M.length));
    }
  }
  for(let i=0;i<6;i++){
    const t=M.stop(i), p=M.pose(mode,t,i);
    a.equal(p.top,p.face==='A'?'N':'S');
    // All other panels' projected interiors must clear the selected panel.
    const lo=Math.min(p.n[0],p.s[0]),hi=Math.max(p.n[0],p.s[0]);
    for(let j=0;j<6;j++){if(i===j)continue;
      const q=M.pose(mode,t,j),gap=Math.max(lo,Math.min(...[q.n[0],q.s[0]]))-Math.min(hi,Math.max(q.n[0],q.s[0]));
      a.ok(gap>=-1e-8); minOcclusionGap=Math.min(minOcclusionGap,gap);
    }
    prints[mode].push([i+1,p.face,p.top,M.faceLanes(mode,t,i).map(l=>l.name).join('')||'—',t]);
  }
}
a.ok(maxError<1e-8);a.equal(maxBad,78);a.equal(new Set(Object.values(prints).flat().map(([i,f])=>i+f)).size,12);
console.log(JSON.stringify({samples,maxSpanError_mm:maxError,wrongSameEndMaxError_mm:maxBad,minProjectedGapAtStops_mm:minOcclusionGap,frames:prints},null,2));
