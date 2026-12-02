// Estimate the minimum local pitch projected normal to a stroked contour.
// Also measure the alias on a one-dimensional, analytically sampled grating.
const assert = require('node:assert/strict');
const m = require('../study.js');
const rows = [];
for (const study of m.studies) {
  for (const density of new Set([15,study.settings.density,23,28,56])) {
    let min=Infinity;
    for (const [, ,a,b] of study.plates) {
      for(let k=1;k<density;k++) for(let j=0;j<360;j++){
        const r=(k-0.15)/density, t=j*Math.PI/180;
        const p=m.point(study.id,r,t,a,b), next=m.point(study.id,r+1/density,t,a,b);
        const tangent=m.point(study.id,r,t+0.001,a,b);
        const dx=tangent[0]-p[0], dy=tangent[1]-p[1];
        min=Math.min(min,Math.abs((next[0]-p[0])*dy-(next[1]-p[1])*dx)/Math.hypot(dx,dy));
      }
    }
    rows.push({study:study.id,density,minimum_pitch_at_360px:+(min*360/900).toFixed(2),default:study.settings.density===density});
  }
}
const cases=[2.8,2.0,1.5].map(p=>{
  const signal=Array.from({length:1200},(_,x)=>Math.sin(2*Math.PI*(x+0.19)/p)>0);
  const cycles=signal.slice(1).filter((v,i)=>v&&!signal[i]).length/1200;
  return {pitch_px:p,source_cycles_per_pixel:+(1/p).toFixed(3),sampled_cycles_per_pixel:+cycles.toFixed(3)};
});
assert(cases[2].sampled_cycles_per_pixel < cases[2].source_cycles_per_pixel/1.5);
assert(rows.filter(r=>r.density===56).every(r=>r.minimum_pitch_at_360px<2));
console.log(JSON.stringify({method:"normal separation over each pair of adjacent contours at one-degree steps; 360 px wide, DPR 1",rows,sampled_grating:cases},null,2));
