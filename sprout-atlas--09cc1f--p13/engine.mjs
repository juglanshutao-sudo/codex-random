// Geometry uses mathematical orientation in the board's local (x,y) coordinates.
// The SVG y axis points down. Positive cycles therefore look clockwise on screen.
const EPS = 1e-7
export const distance = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1])
const same = (a, b) => distance(a, b) <= EPS
const cross = (a,b,c) => (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])
const on = (a,b,p) => Math.abs(cross(a,b,p))<=EPS && p[0]>=Math.min(a[0],b[0])-EPS && p[0]<=Math.max(a[0],b[0])+EPS && p[1]>=Math.min(a[1],b[1])-EPS && p[1]<=Math.max(a[1],b[1])+EPS
function meets(a,b,c,d){
  if (Math.max(a[0],b[0])+EPS<Math.min(c[0],d[0]) || Math.max(c[0],d[0])+EPS<Math.min(a[0],b[0]) || Math.max(a[1],b[1])+EPS<Math.min(c[1],d[1]) || Math.max(c[1],d[1])+EPS<Math.min(a[1],b[1])) return false
  return on(a,b,c)||on(a,b,d)||on(c,d,a)||on(c,d,b)||
    (Math.sign(cross(a,b,c))!==Math.sign(cross(a,b,d)) && Math.sign(cross(c,d,a))!==Math.sign(cross(c,d,b)))
}
// A permitted shared endpoint cannot also hide overlap past that point.
function endpointOnly(a,b,c,d,q){
  if (!(same(a,q)||same(b,q)) || !(same(c,q)||same(d,q))) return false
  const x=same(a,q)?b:a, y=same(c,q)?d:c
  return !on(q,x,y) && !on(q,y,x)
}
export function nearest(path,p){
  let travel=0,best=Infinity,along=0
  for(let i=1;i<path.length;i++){
    const a=path[i-1],b=path[i],len=distance(a,b)
    if(!len)continue
    const t=Math.min(1,Math.max(0,((p[0]-a[0])*(b[0]-a[0])+(p[1]-a[1])*(b[1]-a[1]))/(len*len)))
    const d=distance([a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])],p)
    if(d<best){best=d;along=travel+t*len}
    travel+=len
  }
  return {distance:best,fraction:travel?along/travel:0}
}
export function split(path,fraction){
  let total=0,offset=0
  for(let i=1;i<path.length;i++)total+=distance(path[i-1],path[i])
  const wanted=fraction*total
  for(let i=1;i<path.length;i++){
    const a=path[i-1],b=path[i],len=distance(a,b)
    if(offset+len>=wanted-EPS){
      const t=Math.min(1,Math.max(0,(wanted-offset)/len)), q=[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t]
      const left=path.slice(0,i),right=path.slice(i)
      if(!same(left.at(-1),q))left.push(q)
      if(!same(right[0],q))right.unshift(q)
      return [left,right,q]
    }
    offset+=len
  }
  throw Error('选种位置超出线段')
}
export function initial(seeds){return {nodes:seeds.map(p=>({p:[...p],degree:0})),edges:[],moves:[]}}
const pairs = path => path.slice(1).map((p,i)=>[path[i],p])
// Locate the first contact in the direction of the new stroke. For overlap,
// use the nearer end of the common interval (which may be the stroke start).
function contact(a,b,c,d){
  for(const q of [a,c,d,b].filter(q=>on(a,b,q)&&on(c,d,q)).sort((p,q)=>distance(a,p)-distance(a,q)))return q
  const dx=b[0]-a[0],dy=b[1]-a[1],ex=d[0]-c[0],ey=d[1]-c[1]
  const t=((c[0]-a[0])*ey-(c[1]-a[1])*ex)/(dx*ey-dy*ex)
  return [a[0]+t*dx,a[1]+t*dy]
}
export function prepare(state,from,to,raw){
  const s=state.nodes[from],t=state.nodes[to]
  if(!s||!t)throw Error('请从一个种点画到另一个种点，或回到起点。')
  if(!Array.isArray(raw)||raw.length<2||raw.length>3500||!raw.every(p=>Array.isArray(p)&&p.length===2&&p.every(Number.isFinite)))throw Error('笔画数据无效。')
  if(s.degree+(from===to?2:1)>3 || t.degree>=3)throw Error('这个种点的余枝不足。自连需要两枝。')
  const path=[s.p,...raw.slice(1,-1),t.p].filter((p,i,arr)=>!i||!same(p,arr[i-1]))
  if(path.length<2 || (from===to && path.length<4))throw Error('自连请画出一个有面积的环。')
  const segments=pairs(path)
  for(let i=0;i<segments.length;i++){
    const [a,b]=segments[i]
    let first=null
    const mark=(message,point)=>{
      const at=distance(a,point)
      if(!first||at<first.at)first={message,point,at,segment:i}
    }
    for(const n of state.nodes){
      if(n!==s&&n!==t&&on(a,b,n.p))mark('笔画经过了第三个种点。',n.p)
    }
    for(let j=0;j<i;j++){
      const [c,d]=segments[j]
      if(!meets(a,b,c,d))continue
      if(j===i-1 && endpointOnly(a,b,c,d,a))continue
      if(from===to && j===0 && i===segments.length-1 && endpointOnly(a,b,c,d,s.p))continue
      mark('笔画碰到了自身。',contact(a,b,c,d))
    }
    for(const e of state.edges){
      for(let j=1;j<e.path.length;j++){
        const c=e.path[j-1],d=e.path[j]
        if(!meets(a,b,c,d))continue
        const ends=(v)=>(j===1&&e.from===v)||(j===e.path.length-1&&e.to===v)
        if(i===0 && ends(from) && endpointOnly(a,b,c,d,s.p))continue
        if(i===segments.length-1 && ends(to) && endpointOnly(a,b,c,d,t.p))continue
        mark('笔画碰到了旧线。',contact(a,b,c,d))
      }
    }
    if(first)throw Object.assign(Error(first.message),{collision:first,path})
  }
  return path
}
export function play(state,move){
  const {from,to,fraction}=move
  if(!Number.isFinite(fraction)||fraction<=0||fraction>=1)throw Error('请在线的内部种下新点。')
  const path=prepare(state,from,to,move.path)
  const [left,right,q]=split(path,fraction)
  if(left.length<2||right.length<2)throw Error('种点过于接近端点。')
  const nodes=state.nodes.map(n=>({...n})),next=nodes.length
  nodes[from].degree++; nodes[to].degree++;nodes.push({p:q,degree:2})
  return {nodes,edges:[...state.edges,{from,to:next,path:left},{from:next,to,path:right}],moves:[...state.moves,{from,to,path,fraction}]}
}
function inside(poly,p){
  let yes=false
  for(let i=1;i<poly.length;i++){
    const a=poly[i-1],b=poly[i]
    if((a[1]>p[1])!==(b[1]>p[1]) && p[0]<(b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0])yes=!yes
  }
  return yes
}
export function topology(state){
  const rotations=state.nodes.map(()=>[]), darts=[]
  for(const e of state.edges){
    for(const [from,to,path] of [[e.from,e.to,e.path],[e.to,e.from,[...e.path].reverse()]]){
      const [a,b]=path
      rotations[from].push(darts.length)
      darts.push({from,to,path,angle:Math.atan2(b[1]-a[1],b[0]-a[0]),ring:-1})
    }
  }
  rotations.forEach(r=>r.sort((i,j)=>darts[i].angle-darts[j].angle))
  const rings=[]
  for(let i=0;i<darts.length;i++){
    if(darts[i].ring!==-1)continue
    let h=i; const poly=[],members=[]
    do{
      const d=darts[h];d.ring=rings.length;members.push(d.from);poly.push(...d.path.slice(0,-1))
      const list=rotations[d.to],reverse=list.indexOf(h^1)
      h=list[(reverse+list.length-1)%list.length]
    }while(h!==i)
    poly.push(poly[0])
    const area=poly.slice(1).reduce((sum,b,j)=>sum+poly[j][0]*b[1]-b[0]*poly[j][1],0)/2
    rings.push({poly,members,area})
  }
  const positive=rings.filter(r=>r.area>EPS).sort((a,b)=>a.area-b.area)
  const faces=[{rings:[],nodes:new Set()},...positive.map(()=>({rings:[],nodes:new Set()}))]
  const locate=p=>positive.findIndex(r=>inside(r.poly,p))+1
  for(const ring of rings){
    // Nest disconnected boundaries using a midpoint on the boundary itself.
    // Its own positive reverse is excluded by testing a point on the left.
    let face=positive.indexOf(ring)+1
    if(!face){
      const [a,b]=ring.poly,dx=b[0]-a[0],dy=b[1]-a[1],len=distance(a,b)
      const mid=[(a[0]+b[0])/2,(a[1]+b[1])/2]
      let clearance=len/4
      for(const e of state.edges) for(const [c,d] of pairs(e.path)){
        if(on(c,d,mid))continue
        clearance=Math.min(clearance,nearest([c,d],mid).distance/2)
      }
      face=locate([mid[0]-dy*clearance/len,mid[1]+dx*clearance/len])
    }
    faces[face].rings.push(ring)
    ring.members.forEach(id=>faces[face].nodes.add(id))
  }
  state.nodes.forEach((n,id)=>{if(!n.degree)faces[locate(n.p)].nodes.add(id)})
  const lives=state.nodes.reduce((n,s)=>n+3-s.degree,0)
  const canMove=faces.some(f=>[...f.nodes].reduce((n,id)=>n+3-state.nodes[id].degree,0)>=2)
  return {rotations,darts,rings,faces,lives,canMove}
}
