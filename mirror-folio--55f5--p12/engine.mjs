export const geometries = {
  hexagon: {label: 'Hexagon', title: 'Vesper fold', vertices: [[-.92,0],[-.45,-.78],[.45,-.78],[.92,0],[.45,.78],[-.45,.78]]},
  triangle: {label: 'Triangle', title: 'Kite signal', vertices: [[-.92,-.66],[.91,-.68],[.16,.89]]},
  bevel: {label: 'Cut square', title: 'Night window', vertices: [[-.84,-.7],[.67,-.7],[.90,-.42],[.78,.72],[-.54,.76],[-.87,.47]]}
};
export const defaults = {geometry:'hexagon', angle:31, seed:2718, depth:24, ink:'ultramarine'};
const EPS = 1e-10;
const cross = (a,b) => a[0]*b[1]-a[1]*b[0];
const dot = (a,b) => a[0]*b[0]+a[1]*b[1];
const sub = (a,b) => [a[0]-b[0], a[1]-b[1]];
const unit = v => v.map(x => x/Math.hypot(...v));

export function nextEvent(poly, point, vector) {
  const d = unit(vector);
  let best = null;
  for (let i=0; i<poly.length; i++) {
    const a = poly[i], edge = sub(poly[(i+1)%poly.length],a), rel = sub(a,point);
    const det = cross(d,edge);
    if (Math.abs(det) < EPS) {
      const offset = dot(sub(point,a),edge)/dot(edge,edge);
      if (Math.abs(cross(rel,d)) < EPS && offset>=-EPS && offset<=1+EPS)
        return {kind:'grazing', point, edge:i};
      continue;
    }
    const t = cross(rel,edge)/det, u = cross(rel,d)/det;
    if (t <= EPS || u < -EPS || u > 1+EPS || (best && t >= best.t)) continue;
    best = {t,u,edge:i, tangent:unit(edge)};
  }
  if (!best) return {kind:'unresolved',point};
  const hit = point.map((x,i) => x+best.t*d[i]);
  if (best.u < EPS || best.u > 1-EPS) return {kind:'vertex',point:hit,edge:best.edge};
  const projection = dot(d,best.tangent);
  return {kind:'reflection', point:hit, edge:best.edge, direction:unit(best.tangent.map((x,i)=>2*projection*x-d[i]))};
}

export function trace(poly, start, direction, depth) {
  let point = start, d = direction;
  const events = [];
  for (let i=0; i<depth; i++) {
    const event = nextEvent(poly,point,d);
    events.push(event);
    if(event.kind !== 'reflection') break;
    point = event.point;
    d = event.direction;
  }
  return {start,events};
}
function random(seed) {
  let state = seed>>>0;
  return () => {
    state = (Math.imul(state,1664525)+1013904223)>>>0;
    return state/4294967296;
  };
}
export function cast(settings) {
  const poly = geometries[settings.geometry].vertices;
  const rng = random(settings.seed);
  const center = [(rng()-.5)*.28,(rng()-.5)*.28];
  const spread = .011+rng()*.015;
  const tilt = (rng()-.5)*.5;
  const theta = settings.angle*Math.PI/180;
  return Array.from({length:9},(_,i)=>{
    const offset = i-4;
    const start = [center[0]-Math.sin(theta)*offset*spread,center[1]+Math.cos(theta)*offset*spread];
    const angle = theta+tilt*offset*.002;
    return trace(poly,start,[Math.cos(angle),Math.sin(angle)],settings.depth);
  });
}

/** Compare the displayed center-ray contact with earlier outgoing states. */
export function inspectContact(ray, steps) {
  const count=Math.min(steps,ray.events.length);
  if(!count) return {kind:'empty'};
  const last=ray.events[count-1];
  const previous=count>1?ray.events[count-2].point:ray.start;
  const result={kind:last.kind,index:count,start:previous,point:last.point,edge:last.edge};
  if(last.kind!=='reflection') return result;
  const tolerance=1e-8;
  for(let i=count-2; i>=0; i--){
    const earlier=ray.events[i];
    if(earlier.edge!==last.edge || earlier.kind!=='reflection') continue;
    const positionError=Math.hypot(...sub(last.point,earlier.point));
    const headingError=Math.hypot(...sub(last.direction,earlier.direction));
    if(positionError<=tolerance && headingError<=tolerance){
      result.returnTo={index:i+1,span:count-i-1,positionError,headingError};
      break;
    }
  }
  return result;
}
