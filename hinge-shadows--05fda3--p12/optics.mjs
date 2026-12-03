// Virtual wall vertical coordinate is measured from the plane of the paper
// hem. Project a ray from (u=0, depth=−D, z=h) to the wall at depth=S.
const tolerance=5;
export const lampHeight=30;
export function nearLamp(frames,axis,D,S){
  if(![0,1].includes(axis)||![D,S].every(Number.isFinite)||D<=tolerance||S<=tolerance)throw RangeError('灯距或幕距无效');
  const polys=[];
  let maximum=0,uncertainty=0;
  for(const f of frames){
    const rings=f.rings.map(r=>r.map(p=>{
      const u=p[axis],q=p[1-axis],z=p[2];
      if(q<=-D+tolerance||q>=S-tolerance)throw RangeError('纸景必须位于灯与幕之间，并留出摆位余量');
      const mag=(D+S)/(D+q),rad=Math.hypot(u,z-lampHeight);
      maximum=Math.max(maximum,(mag-1)*rad);
      // The scale increases with S and decreases with D. Both endpoints
      // include independent +/−5 mm uncertainties at lamp and screen.
      const lo=(D+S)/(D+tolerance+q),hi=(D+S)/(D-tolerance+q);
      uncertainty=Math.max(uncertainty,rad*Math.max(hi-mag,mag-lo));
      return [mag*u,lampHeight+mag*(z-lampHeight)];
    }));
    const r=rings[0];
    const area=r.reduce((a,p,i)=>a+p[0]*r[(i+1)%r.length][1]-p[1]*r[(i+1)%r.length][0],0);
    if(Math.abs(area)>1e-7)polys.push(rings);
  }
  return {polygons:polys,maximum,uncertainty};
}
