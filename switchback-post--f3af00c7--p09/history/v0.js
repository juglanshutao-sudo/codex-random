// Feasibility spike. A segment stays on the road iff clipped closed intervals
// of all road rectangles cover [0,1]. Fractions have positive denominators.
const cmp = (a,b) => a[0]*b[1]-b[0]*a[1];
function clip(p,q,rect) {
  let low=[0,1], high=[1,1];
  for(let k=0;k<2;k++){
    const d=q[k]-p[k];
    if(!d){if(p[k]<rect[k]||p[k]>rect[k+2])return null;continue;}
    const ts=[rect[k],rect[k+2]].map(v=>[(v-p[k])*Math.sign(d),Math.abs(d)]).sort(cmp);
    if(cmp(ts[0],low)>0)low=ts[0];
    if(cmp(ts[1],high)<0)high=ts[1];
  }
  return cmp(low,high)<=0?[low,high]:null;
}
function inside(p,q,rects) {
  const intervals=rects.map(r=>clip(p,q,r)).filter(Boolean).sort((a,b)=>cmp(a[0],b[0]));
  let end=[0,1];
  for(const [l,h] of intervals){if(cmp(l,end)>0)return false;if(cmp(h,end)>0)end=h;}
  return cmp(end,[1,1])===0;
}
const assert=require('node:assert/strict');
const elbow=[[0,0,3,1],[2,0,3,4]];
assert.equal(inside([0,1],[3,4],elbow),false); // legal endpoints, illegal middle
assert.equal(inside([1,0],[3,2],elbow),true); // exactly skims inside corner
assert.equal(inside([0,0],[3,0],elbow),true); // boundary travel
assert.equal(inside([2,2],[2,2],elbow),true);
assert.deepEqual([[7,10],[1,10],[3,10]].sort(cmp),[[1,10],[3,10],[7,10]]);
console.log('V0 PASS: cuts, tangency, wall following, rest, exact event ordering');
