import {stops} from './playbill.mjs';
const near = 1e-8;
export function pose(panels, angles) {
  if (angles.length !== panels.length-1 || angles.some(d=>!stops.includes(d))) throw Error("折角超出纸样范围");
  let x=0, y=0, heading=0;
  return panels.map((panel,i)=>{
    heading += (angles[i-1] || 0)*Math.PI/180;
    const start=[x,y], dx=Math.cos(heading), dy=Math.sin(heading);
    x+=panel.width*dx; y+=panel.width*dy;
    return {start,end:[x,y],rings:panel.rings.map(r=>r.map(([u,z])=>[start[0]+dx*u,start[1]+dy*u,z]))};
  });
}
const cross=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
function intersects(a,b,c,d){
  const on=(p,q,r)=>Math.abs(cross(p,q,r))<near && r.every((v,i)=>v>=Math.min(p[i],q[i])-near && v<=Math.max(p[i],q[i])+near);
  return on(a,b,c)||on(a,b,d)||on(c,d,a)||on(c,d,b)||
    (cross(a,b,c)*cross(a,b,d)<0 && cross(c,d,a)*cross(c,d,b)<0);
}
export function collision(frames){
  for(let i=0;i<frames.length;i++) for(let j=i+2;j<frames.length;j++)
    if(intersects(frames[i].start,frames[i].end,frames[j].start,frames[j].end)) return [i,j];
  return null;
}
export function projection(frames, axis) {
  return frames.filter(f=>Math.abs(f.end[axis]-f.start[axis])>near)
    .map(f=>f.rings.map(r=>r.map(p=>[p[axis],p[2]])));
}
// One millimetre sample grid on the registered screen. Fill even/odd holes
// within each sheet, then union sheets by merging intervals at each height.
export function ink(polygons) {
  const rows=[];
  const maxH=Math.max(0,...polygons.flat(2).map(p=>p[1]));
  for(let h=0;h<maxH;h++){
    const y=h+.5, spans=[];
    for(const rings of polygons){
      const xs=[];
      for(const ring of rings) for(let i=0;i<ring.length;i++){
        const a=ring[i], b=ring[(i+1)%ring.length];
        if((a[1]>y)!=(b[1]>y)) xs.push(a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1]));
      }
      xs.sort((a,b)=>a-b);
      for(let i=0;i+1<xs.length;i+=2){
        const left=Math.ceil(xs[i]-.5-near),right=Math.ceil(xs[i+1]-.5-near);
        if(left<right) spans.push([left,right]);
      }
    }
    spans.sort((a,b)=>a[0]-b[0]);
    const merged=[];
    for(const span of spans){
      const last=merged.at(-1);
      if(last && span[0]<=last[1])last[1]=Math.max(last[1],span[1]);
      else merged.push(span);
    }
    rows.push(merged);
  }
  while(rows.length && !rows.at(-1).length)rows.pop();
  return rows;
}
export function compare(a,b) {
  let intersection=0, total=0;
  for(let y=0;y<Math.max(a.length,b.length);y++){
    const aa=a[y]||[],bb=b[y]||[];
    for(const [l,r] of aa)total+=r-l;
    for(const [l,r] of bb)total+=r-l;
    for(const [l,r] of aa)for(const [s,t] of bb) intersection+=Math.max(0,Math.min(r,t)-Math.max(l,s));
  }
  const union=total-intersection;
  return {equal:intersection===union,iou:union?intersection/union:1,intersection,union};
}
export function shadows(panels,angles) {
  const frames=pose(panels,angles);
  return [0,1].map(axis=>{const polygons=projection(frames,axis);return {polygons,ink:ink(polygons)};});
}
// During a single crease turn the suffix is a rigid rotating body. Initial
// contact between two straight segments must involve an endpoint of one.
function arcReachesSegment(o,p,a,b,delta) {
  const px=p[0]-o[0],py=p[1]-o[1],ax=a[0]-o[0],ay=a[1]-o[1];
  const dx=b[0]-a[0],dy=b[1]-a[1],len=dx*dx+dy*dy;
  const dot=ax*dx+ay*dy, disc=dot*dot-len*(ax*ax+ay*ay-px*px-py*py);
  if(disc < -near)return false;
  if(px*px+py*py<near)return false;
  for(const t of [(-dot-Math.sqrt(Math.max(0,disc)))/len,(-dot+Math.sqrt(Math.max(0,disc)))/len]){
    if(t < -near || t > 1+near)continue;
    const ex=ax+t*dx,ey=ay+t*dy;
    let phi=Math.atan2(px*ey-py*ex,px*ex+py*ey)*Math.sign(delta);
    if(phi < -near)phi+=2*Math.PI;
    if(phi<=Math.abs(delta)+near)return true;
  }
  return false;
}
export function turn(panels,angles,joint,value){
  const frames=pose(panels,angles);
  if(!Number.isInteger(joint)||joint<0||joint>=angles.length||!stops.includes(value))throw Error("无效折线或角度");
  const next=angles.slice();next[joint]=value;
  const hit=collision(pose(panels,next));
  if(hit)return {hit};
  const delta=(value-angles[joint])*Math.PI/180;
  if(delta){
    const origin=frames[joint+1].start;
    for(let i=0;i<=joint;i++)for(let j=Math.max(i+2,joint+1);j<frames.length;j++){
      const a=frames[i],b=frames[j];
      if([b.start,b.end].some(p=>arcReachesSegment(origin,p,a.start,a.end,delta)) ||
         [a.start,a.end].some(p=>arcReachesSegment(origin,p,b.start,b.end,-delta)))return {hit:[i,j]};
    }
  }
  return {next};
}
