// Feasibility spike. Generate translated four-hole bands, then count individual cells.
import assert from 'node:assert/strict';
const studies = [
  {name:'rise-two reflected', steps:[-2,-2,2,2], height:14, width:11},
  {name:'plateau, asymmetric boundary', steps:[0,-2,-1,0,1,2], height:13, width:17}
];
for (const {name,steps,height,width} of studies) {
  let origin=1, count=0, clipped=0, offByOne=0;
  const cells=Array.from({length:width},()=>Array(height).fill(0));
  for (let x=0;x<width;x++) {
    for(let b=-16;b<=16;b++){
      const y=origin+4*b, start=Math.max(0,y), end=Math.min(height,y+4);
      if(end<=start) continue;
      clipped+=Number(end-start<4); count++;
      for(let row=start;row<end;row++) cells[x][row]++;
      if(start===0 && end<4) offByOne++;
    }
    origin+=steps[x%steps.length];
  }
  assert(cells.flat().every(n=>n===1)); assert(clipped>0);
  console.log(JSON.stringify({name,width,height,stitches:count,edge_stitches:clipped,short_at_top:offByOne,covered:cells.flat().length,uncovered:0,overlaps:0}));
}
