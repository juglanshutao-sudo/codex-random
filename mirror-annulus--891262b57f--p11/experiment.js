'use strict';
const O = require('./optics.js');
const g = {radius:22,height:52,distance:230,eye:170};
const samples=[];
for(const j of [6,20,34]) for(const i of [7,30,53]) {
  const ray=O.trace(...O.plane(i,j,g),g);
  const nominal=O.pixel(...O.forward(ray.p,g),g);
  const displaced=O.pixel(...O.forward(ray.p,g,10),g);
  samples.push({input:[i,j],paperMM:ray.p,nominal,displacedEye10mm:displaced,errorPixels:Math.hypot(nominal[0]-i,nominal[1]-j),shiftPixels:Math.hypot(displaced[0]-i,displaced[1]-j)});
}
console.log(JSON.stringify({setup:g,criterion:'All nine nominal centers under 2 design cells',samples,maxError:Math.max(...samples.map(x=>x.errorPixels)),maxShift:Math.max(...samples.map(x=>x.shiftPixels)),validCells:O.mesh(g).filter(q=>q.status==='ok').length},null,2));
