function paddedDistance(a,b){
  const dx=b[0]-a[0], dy=b[1]-a[1];
  return (x,y)=>{const t=Math.max(0,Math.min(1,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy||1)));
    return Math.hypot(x-a[0]-t*dx,y-a[1]-t*dy);};
}
function silhouette(shapes){
  // Sample the actual polygon and stroke coverage, ignoring source IDs and roles.
  // An eight-connected foreground island represents one continuous ink figure.
  const scale=3,w=64*scale,h=188*scale,img=new Uint8Array(w*h);
  let xOrigin=Math.floor(Math.min(...shapes.flatMap(s=>s.coords.map(t=>t[0])))/64)*64;
  if(!shapes.length)return [];
  for(const s of shapes){
    const pts=s.coords.map(([x,y])=>[x-xOrigin,y+94]),edges=pts.slice(1).map((b,i)=>paddedDistance(pts[i],b));
    const half=s.width/2;
    const xmin=Math.max(0,Math.floor((Math.min(...pts.map(p=>p[0]))-half)*scale));
    const xmax=Math.min(w,Math.ceil((Math.max(...pts.map(p=>p[0]))+half)*scale));
    const ymin=Math.max(0,Math.floor((Math.min(...pts.map(p=>p[1]))-half)*scale));
    const ymax=Math.min(h,Math.ceil((Math.max(...pts.map(p=>p[1]))+half)*scale));
    for(let j=ymin;j<ymax;j++)for(let i=xmin;i<xmax;i++){
      const x=(i+.5)/scale,y=(j+.5)/scale;
      let hit=false;
      if(s.tag==="polygon"){
        for(let a=0,b=pts.length-1;a<pts.length;b=a++){
          const [x1,y1]=pts[a],[x2,y2]=pts[b];
          if((y1>y)!==(y2>y)&&x<(x2-x1)*(y-y1)/(y2-y1)+x1)hit=!hit;
        }
      }else hit=edges.some(d=>d(x,y)<=half);
      if(hit)img[j*w+i]=1;
    }
  }
  let components=[];
  for(let i=0;i<img.length;i++){
    if(img[i]!==1)continue;
    const q=[i];img[i]=2;
    for(let j=0;j<q.length;j++)for(const delta of [-w-1,-w,-w+1,-1,1,w-1,w,w+1]){
      const z=q[j]+delta;
      if(img[z]===1){img[z]=2;q.push(z);}
    }
    components.push(q.length);
  }
  return components.sort((a,b)=>b-a);
}
function audit(P) {
  const result={};
  const assert=(ok,msg)=>{if(!ok)throw Error(msg);};
  for(const [key,E] of Object.entries(P.editions)){
    const n=E.modules.length+1,total=n*P.pitch,states=[], signatures=[];
    for(const phase of [0,1]){
      const parts=P.assemble(key,phase),marksByCell=Array.from({length:n},()=>[]);
      const byID=new Map();
      for(const s of parts){
        assert(!byID.has(s.id),"duplicate "+s.id);
        assert(s.coords.every(([x,y])=>x>=0&&x<=total&&(s.side==="U"?y<=0:y>=0)),"out of band "+s.id);
        const dest=Math.floor(s.coords[0][0]/64);marksByCell[dest].push(s);
        const local=s.coords.map(([x,y])=>[Math.round((x-dest*64)*100)/100,y]);
        byID.set(s.id,JSON.stringify([s.tag,s.color,s.width,local]));
      }
      const cells=marksByCell.map((cell,j)=>{
        const islands=silhouette(cell);
        assert(islands.length<=1 && (!islands.length || islands[0]>=100),"stray ink island "+key+phase+":"+j);
        return {slot:P.labels[j],islands,occupied:islands.some(pixels=>pixels>=100)};
      });
      const count=cells.filter(c=>c.occupied).length;
      assert(count===n-phase,"raster count");
      signatures.push([...byID.entries()].sort().map(JSON.stringify).join("\n"));
      const sums={};
      for(const tag of ["polygon","polyline"])sums[tag]=+parts.filter(s=>s.tag===tag).reduce((a,s)=>a+P.length(s),0).toFixed(6);
      states.push({phase,count,marks:parts.length,contour:sums.polygon,stroke:sums.polyline,cells});
    }
    assert(signatures[0]===signatures[1],"a printed mark changed");
    assert(states[0].stroke===states[1].stroke && states[0].contour===states[1].contour,"length conservation");
    // Read the two upper witness endpoints from the artwork at lower B.
    const tips=[0,1].map(phase=>{
      const s=P.assemble(key,phase).find(s=>s.side==="U" && s.dest===1 && s.tag==="polyline" && s.color==="#edb561" && s.coords.at(-1)[1]===0);
      return s.coords.at(-1)[0]-1.5*P.pitch;
    });
    const trials=[];
    for(const left of [-8,-4])for(const right of [4,8]){
      const hits=tips.map((t,i)=>t===[left,right][i]);
      assert(String(hits)===String(P.joints(key,left,right)),"puzzle disagrees with printed tips");
      const patch=P.assemble(key,0,[left,right]).find(s=>s.name==="补骨");
      assert(patch.coords[0][0]===96+left&&patch.coords[2][0]===96+right,"insert geometry");
      trials.push({left,right,hits});
    }
    assert(trials.filter(t=>t.hits.every(Boolean)).length===1,"inverse uniqueness");
    result[key]={pitch_mm:32,circumference_mm:total*.5,scale_px_per_unit:3,states,tips,trials};
  }
  return result;
}
if(typeof module==="object"){
  module.exports={audit};
  if(require.main===module){
    const P=require("../geometry.js").Parade;
    const actual=audit(P),saved=require("../evidence/geometry.json");
    require("node:assert/strict").deepEqual(actual,saved);
    console.log(JSON.stringify(actual,null,2));
  }
}
