'use strict';
const assert=require('node:assert/strict');
const {glint,arcPath}=require('../optics.js');
const p=[500,295];
const angles=[-38,-32,0,32,38];
// Independently reconstruct the short arc from the SVG endpoints and radius.
// The SVG sweep flag selects the centre below the midpoint in canvas coordinates.
function search(d,phase) {
  const [x1,y1,r,ry,rotation,large,sweep,endX,endY]=d.match(/-?\d+(?:\.\d+)?/g).map(Number);
  assert.equal(r,ry);assert.equal(rotation,0);assert.equal(large,0);assert.equal(sweep,1);
  const cx=(x1+endX)/2, cy=(y1+endY)/2+Math.sqrt(r*r-((endX-x1)/2)**2);
  const a1=Math.atan2(y1-cy,x1-cx), a2=Math.atan2(endY-cy,endX-cx);
  let best, bestScore=-Infinity;
  const dir=[Math.cos(phase*Math.PI/180),Math.sin(phase*Math.PI/180)];
  for(let k=0;k<=2000;k++){
    const a=a1+(a2-a1)*k/2000;
    const score=-Math.sin(a)*dir[0]+Math.cos(a)*dir[1];
    if(score>bestScore){bestScore=score;best=[cx+r*Math.cos(a),cy+r*Math.sin(a)];}
  }
  return best;
}
function measure(r) {
  const rows=angles.map(angle=>{
    const active=glint(p,r,angle), inferred=search(arcPath(p,r),angle);
    const error=Math.hypot(active[0]-inferred[0],active[1]-inferred[1]);
    assert(error<0.15);
    return {angle,active,inferred,error};
  });
  return {radius:r,rows,span:rows[3].inferred[0]-rows[1].inferred[0]};
}
const layers=[36,82,132].map(measure),baseline=[82,82,82].map(measure);
assert(layers[0].span<layers[1].span&&layers[1].span<layers[2].span);
assert.equal(new Set(baseline.map(x=>x.span)).size,1);
console.log(JSON.stringify({phases:angles,layers,baselineSpans:baseline.map(x=>x.span)},null,2));
