// At radius R an arc offset toward the center advances by (R-d) dt.
function ring(radius, innerOffset, outerOffset, t) {
  const point = (d,a) => [(radius-d)*Math.cos(a), (radius-d)*Math.sin(a)];
  const pts = [point(outerOffset,0),point(outerOffset,t),point(innerOffset,t),point(innerOffset,0)];
  const area = pts.reduce((s,p,i) => { const q=pts[(i+1)%4];return s+p[0]*q[1]-p[1]*q[0];},0)/2;
  return { radius, innerOffset, outerOffset, polygonArea: +area.toFixed(3), minOffsetSpeed: radius-innerOffset, keep:radius-innerOffset>0 };
}
for (const radius of [80,27,25,20,10]) console.log(JSON.stringify(ring(radius,25,11,0.2)));
