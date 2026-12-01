/* Filled and lined isolines. Cell centres always match the discrete height model. */
function drawCoast(chart,tide) {
  const heights=chart.heights;
  const value=(x,y)=>heights[Math.max(0,Math.min(5,y))*6+Math.max(0,Math.min(5,x))];
  const path=(polys)=>polys.map(poly=>"M"+poly.map(p=>p.slice(0,2).map(n=>n.toFixed(1)).join(",")).join("L")+"Z").join("");
  const regions=[], lines=[];
  function cut(triangle,h) {
    const poly=[], crossings=[];
    for (let j=0;j<3;j++) {
      const a=triangle[j], b=triangle[(j+1)%3];
      if (a[2]>=h) poly.push(a);
      if ((a[2]>=h)!==(b[2]>=h)) {
        const f=(h-a[2])/(b[2]-a[2]);
        const point=[a[0]+f*(b[0]-a[0]),a[1]+f*(b[1]-a[1])];
        poly.push(point);crossings.push(point);
      }
    }
    return [poly,crossings];
  }
  const layers=[[-.68,"#94c0bd"],[-.34,"#bad1c1"],[.38,"#cdd5ae"],[.72,"#daddb8"],[1.35,"#e7ddb5"],[1.7,"#efe4be"]];
  for (const [at,defaultFill] of layers) {
    const polys=[], strokes=[];
    for (let y=-1;y<6;y++) for(let x=-1;x<6;x++) {
      const corners=[[x,y],[x+1,y],[x+1,y+1],[x,y+1]].map(([cx,cy])=>[cx*100+50,cy*100+50,value(cx,cy)]);
      const middle=[(x+1)*100,(y+1)*100,corners.reduce((s,p)=>s+p[2],0)/4];
      for(let j=0;j<4;j++) {
        const [p,c]=cut([corners[j],corners[(j+1)%4],middle],at);
        if (p.length>=3) polys.push(p);
        if (c.length===2) strokes.push("M"+c[0].join(",")+"L"+c[1].join(","));
      }
    }
    const fill=at<tide-.5?(at<tide-1?"#85b4b5":"#9cc5c4"):defaultFill;
    regions.push('<path fill="'+fill+'" d="'+path(polys)+'"/>');
    lines.push('<path fill="none" stroke="#476f67" stroke-width="1" opacity=".42" d="'+strokes.join("")+'"/>');
  }
  return '<svg viewBox="0 0 600 600" preserveAspectRatio="none" aria-hidden="true"><defs><pattern id="water" width="32" height="36" patternUnits="userSpaceOnUse"><path d="M2 19q4 3 8 0t8 0" stroke="#568b8c" fill="none" opacity=".42"/></pattern><pattern id="grid" width="100" height="100" patternUnits="userSpaceOnUse"><path d="M0 100V0h100" stroke="#34615c" stroke-width="2" opacity=".48" fill="none" stroke-dasharray="4 5"/></pattern></defs><path fill="#73a5a9" d="M0 0h600v600H0z"/>'+regions.join("")+lines.join("")+'<path fill="url(#water)" d="'+chart.heights.map((h,i)=>h<tide?'M'+(i%6*100)+' '+(Math.floor(i/6)*100)+'h100v100h-100z':'').join("")+'"/><path fill="url(#grid)" d="M0 0h600v600H0z"/></svg>';
}
