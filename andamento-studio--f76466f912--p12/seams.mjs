// Exact segment-to-segment distances on the emitted polygon coordinates.
function boxGap(a,b){
  const dx=Math.max(0,a[0]-b[2],b[0]-a[2]),dy=Math.max(0,a[1]-b[3],b[1]-a[3]);
  return dx*dx+dy*dy;
}
export function closest(a,b){
  let squared=Infinity,first=null,second=null;
  function project(p,ring,reverse){
    for(let i=0;i<ring.length;i++){
      const q=ring[i],r=ring[(i+1)%ring.length],dx=r[0]-q[0],dy=r[1]-q[1];
      const t=Math.max(0,Math.min(1,((p[0]-q[0])*dx+(p[1]-q[1])*dy)/(dx*dx+dy*dy||1)));
      const x=q[0]+dx*t,y=q[1]+dy*t,d=(x-p[0])**2+(y-p[1])**2;
      if(d<squared){squared=d;const foot=[x,y];first=reverse?foot:p;second=reverse?p:foot;}
    }
  }
  // Layout has already removed intersecting/contained stones.
  for(const p of a.poly)project(p,b.poly,false);
  for(const p of b.poly)project(p,a.poly,true);
  return {distance:Math.sqrt(squared),first,second,a:a.id,b:b.id};
}
export function measure(stones,target){
  let min=null;
  const narrow=[];
  for(let i=1;i<stones.length;i++){
    const a=stones[i];
    for(let j=0;j<i;j++){
      const b=stones[j];
      if(boxGap(a.box,b.box)>Math.max(min?.distance??Infinity,target)**2)continue;
      const pair=closest(a,b);
      if(!min||pair.distance<min.distance)min=pair;
      if(pair.distance+1e-8<target)narrow.push(pair);
    }
  }
  return {min,narrow};
}

// Intersect a tessera with a half-plane. Six decimal output limits rounding
// drift while keeping the stroke-free export and on-screen geometry identical.
function clip(poly,nx,ny,limit,side){
  const out=[];
  const put=p=>{
    const q=p.map(v=>Math.round(v*1e6)/1e6),last=out.at(-1);
    if(!last||q[0]!==last[0]||q[1]!==last[1])out.push(q);
  };
  for(let i=0;i<poly.length;i++){
    const a=poly[i],b=poly[(i+1)%poly.length];
    const start=side*(a[0]*nx+a[1]*ny-limit),end=side*(b[0]*nx+b[1]*ny-limit);
    if(start>=0)put(a);
    if((start>=0)!==(end>=0)){
      const t=start/(start-end);
      put([a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t]);
    }
  }
  if(out.length>1&&out[0][0]===out.at(-1)[0]&&out[0][1]===out.at(-1)[1])out.pop();
  return out;
}
export function fitClearances(stones,target,pairs){
  const byId=new Map(stones.map(st=>[st.id,st])), changed=new Set(), lost=new Set();
  function update(st,poly){
    changed.add(st.id);
    let twice=0;
    for(let i=0;i<poly.length;i++){const a=poly[i],b=poly[(i+1)%poly.length];twice+=a[0]*b[1]-a[1]*b[0];}
    if(poly.length<3||twice<1){lost.add(st.id);return;}
    st.poly=poly;
    st.box=[Math.min(...poly.map(p=>p[0])),Math.min(...poly.map(p=>p[1])),Math.max(...poly.map(p=>p[0])),Math.max(...poly.map(p=>p[1]))];
  }
  for(const pair of [...pairs].sort((a,b)=>a.distance-b.distance)){
    const a=byId.get(pair.a),b=byId.get(pair.b);
    if(lost.has(a.id)||lost.has(b.id)||boxGap(a.box,b.box)>=target*target)continue;
    const {distance,first,second}=closest(a,b);
    if(distance>=target)continue;
    if(distance<1e-8){lost.add(a.id);continue;}
    const nx=(second[0]-first[0])/distance,ny=(second[1]-first[1])/distance;
    const mid=(first[0]*nx+first[1]*ny+second[0]*nx+second[1]*ny)/2;
    // Separation of half-planes includes a small allowance for serialization.
    const half=(target+0.00002)/2;
    update(a,clip(a.poly,nx,ny,mid-half,-1));
    update(b,clip(b.poly,nx,ny,mid+half,1));
  }
  return {changed,lost};
}
