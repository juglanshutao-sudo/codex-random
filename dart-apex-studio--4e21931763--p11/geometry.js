/* Millimetres, y down. The boundary starts on one old dart leg and ends on the other. */
const Dart = (() => {
  const mix = (a,b,t) => a.map((v,i) => v+(b[i]-v)*t);
  const sub = (a,b) => [a[0]-b[0],a[1]-b[1]];
  const cross = (a,b) => a[0]*b[1]-a[1]*b[0];
  const dot = (a,b) => a[0]*b[0]+a[1]*b[1];
  const dist = (a,b) => Math.hypot(...sub(a,b));
  const angle = (u,v) => Math.atan2(cross(u,v),dot(u,v));
  const requireValue = (ok,msg) => { if (!ok) throw Error(msg); };
  function rotate(p,o,a) {
    const [x,y]=sub(p,o), c=Math.cos(a),s=Math.sin(a);
    return [o[0]+c*x-s*y,o[1]+s*x+c*y];
  }
  function split(curve,t) {
    let row=curve, left=[], right=[];
    while (row.length) {
      left.push(row[0]); right.unshift(row.at(-1));
      row=row.slice(1).map((p,i)=>mix(row[i],p,t));
    }
    return [left,right];
  }
  function flatten(c,depth=0) {
    const chord=sub(c.at(-1),c[0]), length=dist(c.at(-1),c[0]);
    const polyLength=c.slice(1).reduce((n,p,i)=>n+dist(p,c[i]),0);
    if (c.length===2 || depth>12 || (polyLength-length<0.04 &&
      c.slice(1,-1).every(p=>Math.abs(cross(sub(p,c[0]),chord))<=0.08*length))) return [c[0],c.at(-1)];
    const [a,b]=split(c,0.5);
    return [...flatten(a,depth+1).slice(0,-1),...flatten(b,depth+1)];
  }
  function points(curves) { return [...curves.flatMap(c=>flatten(c).slice(0,-1)),curves.at(-1).at(-1)]; }
  function on(p,a,b) {
    const d=sub(b,a);
    return Math.abs(cross(sub(p,a),d))<1e-7*Math.max(1,dist(a,b)) && dot(sub(p,a),sub(p,b))<1e-7;
  }
  function hit(a,b,c,d) {
    const u=sub(b,a),v=sub(d,c),u1=cross(u,sub(c,a)),u2=cross(u,sub(d,a));
    return (u1*u2<0 && cross(v,sub(a,c))*cross(v,sub(b,c))<0) || on(a,c,d)||on(b,c,d)||on(c,a,b)||on(d,a,b);
  }
  function simple(p) {
    for(let i=0;i<p.length;i++){
      const k=(i+1)%p.length;
      if(dist(p[i],p[k])<1e-7) return false;
      const prev=p[(i+p.length-1)%p.length];
      if(on(p[k],prev,p[i])||on(prev,p[i],p[k])) return false;
      for(let j=i+1;j<p.length;j++) {
        const l=(j+1)%p.length;
        if(j!==k && i!==l && hit(p[i],p[k],p[j],p[l])) return false;
      }
    }
    return true;
  }
  function inside(p,poly) {
    let odd=false;
    for(let i=0,j=poly.length-1;i<poly.length;j=i++) {
      const a=poly[i],b=poly[j];
      if(on(p,a,b)) return false;
      if((a[1]>p[1])!==(b[1]>p[1]) && p[0]<(b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0]) odd=!odd;
    }
    return odd;
  }
  function validateCut(p,o,outline,label) {
    const ray=sub(p,o), roots=[];
    for(let i=0;i<outline.length;i++) {
      const a=outline[i], b=outline[(i+1)%outline.length], edge=sub(b,a),d=cross(ray,edge);
      if(Math.abs(d)<1e-8) {
        if(Math.abs(cross(sub(a,o),ray))<1e-7 && Math.max(dot(sub(a,o),ray),dot(sub(b,o),ray))>0)
          throw Error(label+'沿边界重合，请换一个位置。');
        continue;
      }
      const t=cross(sub(a,o),edge)/d, u=cross(sub(a,o),ray)/d;
      if(t>1e-8 && u>=-1e-8 && u<=1+1e-8 && roots.every(r=>Math.abs(r-t)>1e-6)) roots.push(t);
    }
    requireValue(roots.length===1 && Math.abs(roots[0]-1)<1e-5,label+'射线与轮廓有多个交点，请换到胸点可见的单一边缘。');
  }
  const validPoint=p=>Array.isArray(p)&&p.length===2&&p.every(v=>Number.isFinite(v)&&Math.abs(v)<=2500);
  function solve(m) {
    requireValue(m?.format==='dart-apex/1' && m.unit==='mm','需要 dart-apex/1 格式，单位为 mm。');
    requireValue(typeof m.name==='string'&&m.name.trim()&&m.name.length<=60,'样片名须为 1–60 字。');
    requireValue(validPoint(m.start)&&validPoint(m.apex)&&Array.isArray(m.seams)&&m.seams.length>=3&&m.seams.length<=36,'检查胸点、起点和边线数量（3–36 段）。');
    let last=m.start;
    const curves=m.seams.map(s=>{
      requireValue(typeof s?.name==='string'&&s.name.trim()&&s.name.length<=30&&Array.isArray(s.points)&&[1,3].includes(s.points.length)&&s.points.every(validPoint),'每段边线须有名称、终点，曲线需有两个控制点；坐标限 ±2500 mm。');
      const c=[last,...s.points]; last=c.at(-1); return c;
    });
    const dest=m.target;
    requireValue(dest && Number.isInteger(dest.edge)&&curves[dest.edge]&&Number.isFinite(dest.t)&&dest.t>0&&dest.t<1,'切口须位于某段边线内部（0 < t < 1）。');
    const [left,right]=split(curves[dest.edge],dest.t);
    const fixed=[...curves.slice(0,dest.edge),left], moving=[right,...curves.slice(dest.edge+1)];
    const o=m.apex, a=last,b=m.start,t=right[0], outer=points([...fixed,...moving]);
    requireValue(simple(outer),'原净样边界自交、重叠或含零长边，请修正边线。');
    requireValue(inside(o,outer),'胸点必须位于原净样内部。');
    requireValue(Math.abs(dist(a,o)-dist(b,o))<0.001,'旧省两腿到胸点的距离须相等（容差 0.001 mm）。');
    const rot=angle(sub(a,o),sub(b,o));
    requireValue(Math.abs(rot)>0.002 && Math.abs(rot)<Math.PI/2,'旧省开角须大于 0.12° 并小于 90°。');
    requireValue(simple([...outer,o]),'旧省腿穿出或重叠原边界。');
    validateCut(t,o,outer,'新切口');
    requireValue(inside(mix(o,t,.5),[...outer,o]),'新切口进入旧省，请移到衣片其余边缘。');
    const moved=moving.map(c=>c.map(p=>rotate(p,o,rot))), t2=moved[0][0];
    const final=[...fixed,[t,t2],...moved], border=points(final).slice(0,-1);
    requireValue(simple(border),'转省后边界自交，请更换新省位置。');
    const mid=mix(t,t2,0.5), depth=dist(mid,o);
    requireValue(Number.isFinite(m.backoff)&&m.backoff>=0&&m.backoff<depth-0.5,'退省尖必须位于胸点和新省口之间，距省口至少 0.5 mm。');
    const tip=mix(o,mid,m.backoff/depth);
    requireValue(simple([...points(fixed),tip,...points(moved).slice(0,-1)]),'新省缝线与边界相交，请更换位置或退量。');
    const r={curves,fixed,moving,moved,final,o,a,b,t,t2,tip,mid,depth,rot,width:dist(t,t2),border};
    if(m.fold!==undefined && m.fold!=='straight'){
      const truing=typeof DartTruing==='undefined'?require('./truing.js'):DartTruing;
      r.fold=truing.trueDart({angle,rotate,flatten,split,points,simple},r,m.fold);
      r.final=r.fold.final;r.border=r.fold.border;
    }
    return r;
  }
  const sample = {format:'dart-apex/1',unit:'mm',name:'基础前身 · 单腰省',apex:[105,204],start:[77,405],
    seams:[{name:'前腰线',points:[[0,401]]},{name:'前中线',points:[[0,80]]},
    {name:'前领圈',points:[[43,77],[71,54],[73,0]]},{name:'肩线',points:[[162,29]]},
    {name:'袖窿',points:[[151,94],[165,154],[229,173]]},{name:'侧缝',points:[[215,257],[198,348],[202,405]]},
    {name:'后侧腰线',points:[[133,405]]}],target:{edge:5,t:0.42},backoff:25};
  function path(curves) {return 'M '+curves[0][0].join(' ')+' '+curves.map(c=>(c.length===4?'C ':'L ')+c.slice(1).map(p=>p.join(' ')).join(' ')).join(' ');}
  return {solve,rotate,split,dist,angle,flatten,points,on,inside,simple,path,mix,sample};
})();
if(typeof module!=='undefined') module.exports=Dart;
