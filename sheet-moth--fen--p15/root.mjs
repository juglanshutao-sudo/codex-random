export const TAU = 2 * Math.PI;
export const EXCLUSION = 0.045;
export const LIMIT = 2048;
export const BOUND = 4;
export function distance(a, b) { return Math.hypot(a[0]-b[0], a[1]-b[1]); }
function segmentRadius(a,b) {
  const dx=b[0]-a[0], dy=b[1]-a[1], length=dx*dx+dy*dy;
  const t=length ? Math.max(0,Math.min(1,-(a[0]*dx+a[1]*dy)/length)) : 0;
  return Math.hypot(a[0]+t*dx,a[1]+t*dy);
}
function argument([x,y]) { return y === 0 && x < 0 ? Math.PI : Math.atan2(y,x); }
export function lift(points, startSheet = 1) {
  const nodes=[];
  let angle, firstAngle, last, minRadius=Infinity, invalidAt=null;
  for (let i=0;i<points.length;i++) {
    const p=points[i], radius=Math.hypot(...p);
    minRadius=Math.min(minRadius,last ? segmentRadius(last,p) : radius);
    if (minRadius <= EXCLUSION) { invalidAt=i; break; }
    if (!last) { angle=argument(p)+(startSheet===2 ? TAU : 0); firstAngle=angle; }
    else {
      const cross=last[0]*p[1]-last[1]*p[0];
      const dot=last[0]*p[0]+last[1]*p[1];
      angle+=Math.atan2(cross,dot);
    }
    const sheet=Math.abs(Math.round((angle-argument(p))/TAU))%2+1;
    const scale=Math.sqrt(radius);
    nodes.push({z:p,w:[scale*Math.cos(angle/2),scale*Math.sin(angle/2)],angle,sheet});
    last=p;
  }
  const closed=points.length>=3 && distance(points[0],points.at(-1))<=1e-10;
  const turns=nodes.length ? (angle-firstAngle)/TAU : 0;
  return {nodes,closed,turns,winding:closed && invalidAt===null ? Math.round(turns) || 0 : null,minRadius,invalidAt};
}
export const presets=[
  {id:'rosette', name:'Rosette loop', count:240, point(t) {
    const a=t*TAU, r=0.98+0.24*Math.cos(5*a)+0.07*Math.sin(2*a);
    return [r*Math.cos(a),r*Math.sin(a)];
  }},
  {id:'double', name:'Double orbit', count:360, point(t) {
    const a=t*TAU*2, r=0.94+0.27*Math.cos(a/2);
    return [r*Math.cos(a),r*Math.sin(a)];
  }},
  {id:'island', name:'Offset oval', count:160, point(t) {
    const a=t*TAU; return [0.75+0.50*Math.cos(a),0.64*Math.sin(a)];
  }}
];
export function example(id) {
  const p=presets.find(p=>p.id===id);
  if (!p) throw Error('Unknown path study.');
  const points=Array.from({length:p.count},(_,i)=>p.point(i/p.count));
  return {format:'sheet-moth/1',name:p.name,startSheet:1,points:[...points,points[0].slice()]};
}
export function readTrace(obj) {
  if (!obj || obj.format!=='sheet-moth/1' || ![1,2].includes(obj.startSheet)) throw Error('Expected a sheet-moth/1 trace and starting sheet I or II.');
  if (typeof obj.name!=='string' || !obj.name.trim() || obj.name.length>64) throw Error('Trace name must contain 1–64 characters.');
  if (!Array.isArray(obj.points) || obj.points.length<2 || obj.points.length>LIMIT) throw Error('A trace needs 2–2048 points.');
  for (const p of obj.points) {
    if (!Array.isArray(p) || p.length!==2 || !p.every(v=>Number.isFinite(v) && Math.abs(v)<=BOUND)) throw Error('Coordinates must be finite and within ±4.');
  }
  return {format:obj.format,name:obj.name.trim(),startSheet:obj.startSheet,points:obj.points.map(p=>p.slice())};
}

// Bound rendering work while preserving every user vertex, including sparse file imports.
export function samplePolyline(points) {
  if (!points.length) return [];
  const lengths=points.slice(1).map((p,i)=>distance(points[i],p));
  const step=Math.max(.035,lengths.reduce((a,b)=>a+b,0)/6000);
  const out=[points[0]];
  for(let i=1;i<points.length;i++) {
    const a=points[i-1],b=points[i],count=Math.max(1,Math.ceil(lengths[i-1]/step));
    for(let j=1;j<count;j++) out.push([a[0]+(b[0]-a[0])*j/count,a[1]+(b[1]-a[1])*j/count]);
    out.push(b);
  }
  return out;
}
