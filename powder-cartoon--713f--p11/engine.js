/* Geometry in a 640 × 420 drawing field. Cubic contours are flattened at
   sub-hole tolerances before arc-length resampling. Shared by browser and CLI. */
(function (root) {
  'use strict';
  const dist = (a,b) => Math.hypot(a[0]-b[0], a[1]-b[1]);
  const mix = (a,b,t=.5) => [a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t];
  function flatten(a,b,c,d,out,depth=0) {
    const chord = dist(a,d), hull = dist(a,b)+dist(b,c)+dist(c,d);
    if (depth >= 16 || hull-chord <= .008) { out.push(d); return; }
    const ab=mix(a,b), bc=mix(b,c), cd=mix(c,d);
    const abc=mix(ab,bc), bcd=mix(bc,cd), mid=mix(abc,bcd);
    flatten(a,ab,abc,mid,out,depth+1); flatten(mid,bcd,cd,d,out,depth+1);
  }
  function geometry(line, spacing) {
    if (!(spacing>0 && Number.isFinite(spacing))) throw Error('Invalid spacing');
    const points=[line.start];
    for(const seg of line.segs) {
      const start=points[points.length-1];
      if(seg.length===2) points.push(seg);
      else flatten(start,seg.slice(0,2),seg.slice(2,4),seg.slice(4,6),points);
    }
    if(line.closed && dist(points[0],points.at(-1))>0) points.push(points[0]);
    const sums=[0];
    for(let i=1;i<points.length;i++) sums.push(sums[i-1]+dist(points[i-1],points[i]));
    const length=sums.at(-1);
    if(!length) return {length:0,pitch:0,holes:[]};
    const count=Math.max(line.closed?3:1,Math.round(length/spacing));
    const pitch=length/count, holes=[];
    let j=1;
    for(let k=0;k<(line.closed?count:count+1);k++) {
      const t=k*pitch;
      while(j<points.length-1 && (sums[j]<t || sums[j]===sums[j-1])) j++;
      holes.push(mix(points[j-1],points[j],Math.min(1,(t-sums[j-1])/(sums[j]-sums[j-1]||1))));
    }
    return {length,pitch,holes};
  }
  function random(seed) {
    let n=seed>>>0;
    return ()=>{n=(Math.imul(n,1664525)+1013904223)>>>0;return n/4294967296;};
  }
  const api={geometry,random};
  root.Pounce=api;
  if(typeof module!=='undefined') module.exports=api;
})(globalThis);
