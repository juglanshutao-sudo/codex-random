// Closed polygonal curves. Projected x/y and camera z share the same scale.
(function (root) {
  "use strict";
  const TAU = 2 * Math.PI;
  const specs = [
    {id:"trefoil", name:"Trefoil", mark:"3₁", family:"Torus knot", p:2, q:3, roll:90},
    {id:"eight", name:"Figure eight", mark:"4₁", family:"Figure-eight knot", roll:0},
    {id:"cinquefoil", name:"Cinquefoil", mark:"5₁", family:"Torus knot", p:2, q:5, roll:90},
    {id:"carrick", name:"Eight-nineteen", mark:"8₁₉", family:"Torus knot", p:3, q:4, roll:45}
  ];
  function project(spec, azimuth=0, tilt=0, mirror=false, n=480) {
    const rad = Math.PI / 180;
    const ca = Math.cos(azimuth*rad), sa = Math.sin(azimuth*rad);
    const cb = Math.cos(tilt*rad), sb = Math.sin(tilt*rad);
    const cr = Math.cos(spec.roll*rad), sr = Math.sin(spec.roll*rad);
    return Array.from({length:n}, (_,i) => {
      const t = TAU * (i+0.2718)/n;
      // The phase makes canonical crossing points interior to sample segments.
      const r = spec.p ? 1.85 + 1.05*Math.cos(spec.q*t) : 2+Math.cos(2*t);
      const a = (spec.p || 3)*t;
      const x = r*Math.cos(a), y = r*Math.sin(a);
      const z = spec.p ? 1.10*Math.sin(spec.q*t) : Math.sin(4*t);
      const u = ca*x - sa*y, v = sa*x + ca*y;
      const w = cb*v - sb*z;
      return {x:(mirror ? -1:1)*(cr*u - sr*w), y:-(sr*u+cr*w), z:sb*v+cb*z};
    });
  }
  function pathMetric(points) {
    let total = 0;
    const segments = points.map((a,i)=>{
      const b=points[(i+1)%points.length];
      const dx=b.x-a.x, dy=b.y-a.y, length=Math.hypot(dx,dy);
      const s={a,b,dx,dy,length,start:total, end:total+length};
      total+=length;
      return s;
    });
    return {segments,total};
  }
  const cross = (ax,ay,bx,by)=>ax*by-ay*bx;
  function analyze(points) {
    const {segments,total} = pathMetric(points), hits=[], issues=new Set();
    const tolerance = total*1e-8;
    for (let i=0;i<segments.length;i++) {
      const a=segments[i];
      if(a.length<tolerance) issues.add("collapsed segment");
      for(let j=i+2;j<segments.length;j++) {
        if(i===0 && j===segments.length-1) continue;
        const b=segments[j];
        if(Math.max(a.a.x,a.b.x)+tolerance<Math.min(b.a.x,b.b.x) ||
           Math.max(b.a.x,b.b.x)+tolerance<Math.min(a.a.x,a.b.x) ||
           Math.max(a.a.y,a.b.y)+tolerance<Math.min(b.a.y,b.b.y) ||
           Math.max(b.a.y,b.b.y)+tolerance<Math.min(a.a.y,a.b.y)) continue;
        const vx=b.a.x-a.a.x, vy=b.a.y-a.a.y;
        const det=cross(a.dx,a.dy,b.dx,b.dy), size=a.length*b.length;
        if(Math.abs(det)<1e-10*size || size===0) {
          if(a.length>tolerance && Math.abs(cross(vx,vy,a.dx,a.dy))<tolerance*a.length) {
            const u = (vx*a.dx+vy*a.dy)/(a.length*a.length);
            const v = u+(b.dx*a.dx+b.dy*a.dy)/(a.length*a.length);
            if(Math.min(1,Math.max(u,v))-Math.max(0,Math.min(u,v))>1e-6) issues.add("overlapping strands");
          }
          continue;
        }
        const u=cross(vx,vy,b.dx,b.dy)/det, v=cross(vx,vy,a.dx,a.dy)/det;
        // Half-open ownership keeps a shared vertex from being counted twice.
        if(u < -1e-9 || u>=1-1e-9 || v < -1e-9 || v>=1-1e-9) continue;
        const za=a.a.z+u*(a.b.z-a.a.z), zb=b.a.z+v*(b.b.z-b.a.z);
        const sin=Math.abs(det)/size;
        if(Math.abs(za-zb)<tolerance*4) { issues.add("unresolved depth"); continue; }
        if(sin<0.13) issues.add("near-tangent crossing");
        const sa=a.start+u*a.length, sb=b.start+v*b.length;
        hits.push({x:a.a.x+u*a.dx, y:a.a.y+u*a.dy, over:za>zb?sa:sb,
          under:za>zb?sb:sa, depth:Math.abs(za-zb), sin, sign:Math.sign(det)*(za>zb?1:-1)});
      }
    }
    for(let i=0;i<hits.length;i++) for(let j=i+1;j<hits.length;j++) {
      if(Math.hypot(hits[i].x-hits[j].x,hits[i].y-hits[j].y)<total*0.0008) issues.add("crowded crossing");
    }
    return {segments,total,hits,issues:[...issues]};
  }
  // Complement of cyclic cut intervals, represented as ordinary pieces of the arc.
  function visibleIntervals(total, gaps) {
    const intervals=[];
    for(const [s,h] of gaps) {
      if(2*h>=total) return [];
      const lo=(s-h+total)%total, hi=(s+h)%total;
      if(lo<hi) intervals.push([lo,hi]);
      else intervals.push([0,hi],[lo,total]);
    }
    intervals.sort((a,b)=>a[0]-b[0]);
    let start=0;
    const runs=[];
    for(const [lo,hi] of intervals) {
      if(lo>start) runs.push([start,lo]);
      start=Math.max(start,hi);
    }
    if(start<total) runs.push([start,total]);
    return runs;
  }
  function cutRadius(hit,gap,width) {
    const cos=Math.sqrt(Math.max(0,1-hit.sin**2));
    return (gap+width*(1+cos)/2)/hit.sin;
  }
  // Reserve an interval on both visits to each crossing. A single scale for
  // the whole engraving preserves its pen proportions and leaves the upper
  // interval intact even when two crossings nearly coincide at the curve seam.
  function fitEngraving(analysis,requestedGap,requestedWidth) {
    const {total,hits}=analysis;
    const visits=hits.flatMap(hit=>{
      const radius=cutRadius(hit,requestedGap,requestedWidth);
      return [{s:hit.under,radius},{s:hit.over,radius}];
    }).sort((a,b)=>a.s-b.s);
    let scale=1;
    for(let i=0;i<visits.length;i++) {
      const left=visits[i], right=visits[(i+1)%visits.length];
      const distance=right.s-left.s+(i===visits.length-1?total:0);
      scale=Math.min(scale,0.90*distance/(left.radius+right.radius));
    }
    return {scale,width:requestedWidth*scale,gap:requestedGap*scale};
  }
  function visibleRuns(analysis,gap,width) {
    const {segments,total,hits}=analysis;
    const ranges = visibleIntervals(total,hits.map(hit=>[hit.under,
      cutRadius(hit,gap,width)]));
    const runs=ranges.map(([lo,hi])=>{
      const points=[];
      for(const s of segments) {
        if(s.end<=lo || s.start>=hi || s.length===0) continue;
        const lerp=t=>({x:s.a.x+s.dx*t,y:s.a.y+s.dy*t});
        if(!points.length) points.push(lerp(Math.max(0,(lo-s.start)/s.length)));
        points.push(lerp(Math.min(1,(hi-s.start)/s.length)));
      }
      return points;
    }).filter(r=>r.length>1);
    // Join at the parameter seam so roundoff never leaves a radial cut or cap.
    if(ranges.length>1 && ranges[0][0]===0 && ranges.at(-1)[1]===total) {
      runs[0]=runs.pop().slice(0,-1).concat(runs[0]);
    }
    return runs;
  }
  const api={specs,project,pathMetric,analyze,visibleIntervals,visibleRuns,fitEngraving};
  if(typeof module!=="undefined" && module.exports) module.exports=api;
  root.KnotGeometry=api;
})(globalThis);
