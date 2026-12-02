// Original convex panel meshes. Face zero is the fixed, outward-facing top.
export const solids = {
  cube: prism([[-1,-1],[1,-1],[1,1],[-1,1]], [[-1,-1],[1,-1],[1,1],[-1,1]], -2),
  oblique: prism([[-1.5,-.5],[.4,-.5],[1.5,.5],[1.35,.5]], [[-2.45,-1.15],[-1.88,-1.15],[-1.55,-.85],[-1.595,-.85]], -1.3)
};
function prism(top, bottom, z) {
  const vertices = [...top.map(p=>[...p,0]),...bottom.map(p=>[...p,z])];
  const faces = [[0,1,2,3],[7,6,5,4],[1,0,4,5],[2,1,5,6],[3,2,6,7],[0,3,7,4]];
  const edges=[];
  for(let a=0;a<faces.length;a++) for(let b=a+1;b<faces.length;b++) {
    const ends=faces[a].filter(v=>faces[b].includes(v));
    if(ends.length===2) edges.push({id:a+'-'+b,a,b,ends});
  }
  return {vertices,faces,edges};
}
export const defaultTree=['0-2','0-3','0-4','0-5','1-4'];
export const add=(a,b)=>a.map((x,i)=>x+b[i]);
export const sub=(a,b)=>a.map((x,i)=>x-b[i]);
export const mul=(a,k)=>a.map(x=>x*k);
export const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
export const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const unit=a=>mul(a,1/Math.hypot(...a));
const normal=p=>unit(cross(sub(p[1],p[0]),sub(p[2],p[0])));
function rotate(p,pivot,axis,angle) {
  const d=sub(p,pivot),c=Math.cos(angle),s=Math.sin(angle);
  return add(pivot,add(add(mul(d,c),mul(cross(axis,d),s)),mul(axis,dot(axis,d)*(1-c))));
}
export function path(mesh,tree,start,goal) {
  const queue=[[start,[]]],seen=new Set([start]);
  for(const [face,trail] of queue){
    if(face===goal)return trail;
    for(const e of mesh.edges.filter(e=>tree.includes(e.id)&&(e.a===face||e.b===face))){
      const next=e.a===face?e.b:e.a;
      if(!seen.has(next)){seen.add(next);queue.push([next,[...trail,e.id]]);}
    }
  }
  return null;
}
export function validTree(mesh,tree){
  return Array.isArray(tree)&&tree.length===mesh.faces.length-1&&new Set(tree).size===tree.length&&
    mesh.faces.every((_,i)=>path(mesh,tree,0,i)!==null);
}
export function pose(mesh,tree,t){
  if(!validTree(mesh,tree)||!Number.isFinite(t)||t<0||t>1)throw Error('Invalid hinge tree or opening.');
  const panels=mesh.faces.map(face=>face.map(v=>mesh.vertices[v]));
  const normals=panels.map(normal), transforms=[p=>p],queue=[0];
  for(const parent of queue){
    for(const e of mesh.edges.filter(e=>tree.includes(e.id)&&(e.a===parent||e.b===parent))){
      const child=e.a===parent?e.b:e.a;
      if(transforms[child])continue;
      const [p,q]=e.ends.map(v=>mesh.vertices[v]), axis=unit(sub(q,p));
      const angle=Math.atan2(dot(axis,cross(normals[child],normals[parent])),dot(normals[child],normals[parent]));
      transforms[child]=v=>transforms[parent](rotate(v,p,axis,t*angle));
      queue.push(child);
    }
  }
  return panels.map((panel,i)=>panel.map(transforms[i]));
}
const area=p=>p.reduce((s,v,i)=>{const w=p[(i+1)%p.length];return s+v[0]*w[1]-v[1]*w[0];},0)/2;
const side=(a,b,p)=>(b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]);
export function intersectionArea(subject,clip){
  let points=subject.slice();
  const sign=Math.sign(area(clip));
  for(let i=0;i<clip.length&&points.length;i++){
    const a=clip[i],b=clip[(i+1)%clip.length],next=[];
    let prev=points.at(-1),d=sign*side(a,b,prev);
    for(const p of points){
      const h=sign*side(a,b,p);
      if((d>=0)!==(h>=0))next.push(prev.map((x,j)=>x+(p[j]-x)*d/(d-h)));
      if(h>=0)next.push(p);
      prev=p;d=h;
    }
    points=next;
  }
  return Math.abs(area(points));
}
export function overlaps(mesh,tree){
  const p=pose(mesh,tree,1), pairs=[];
  for(let a=0;a<p.length;a++)for(let b=a+1;b<p.length;b++){
    const area=intersectionArea(p[a],p[b]);
    if(area>1e-8)pairs.push({a,b,area});
  }
  return pairs;
}

// Enumerate every neighbor that removes endpoint overlap in one legal exchange.
// Stable edge order breaks ties between sheets of equal root-aligned bounding area.
export function clearExchanges(mesh,tree){
  const solutions=[];
  for(const edge of mesh.edges){
    if(tree.includes(edge.id))continue;
    for(const release of path(mesh,tree,edge.a,edge.b)){
      const candidate=[...tree.filter(id=>id!==release),edge.id];
      if(overlaps(mesh,candidate).length)continue;
      const panels=pose(mesh,candidate,1),points=panels.flat();
      const span=k=>Math.max(...points.map(p=>p[k]))-Math.min(...points.map(p=>p[k]));
      solutions.push({join:edge.id,release,tree:candidate,panels,boxArea:span(0)*span(1)});
    }
  }
  return solutions.sort((a,b)=>a.boxArea-b.boxArea);
}
