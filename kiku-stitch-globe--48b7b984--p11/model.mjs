const PI = Math.PI;
export const TAU = 2 * PI;
export const clamp = (n, lo, hi) => Math.min(hi, Math.max(lo, n));
export const mm = (n) => Number(n.toFixed(2));
export const colors = ['#f7d897','#efaa5f','#cf653e','#902f35','#f6e7b8','#dc8d63','#cfad68','#ead4aa'];

export function example() {
  const warm = ['#f8dfab','#f1c17a','#ec9c58','#d87944','#c1513c','#a13d39','#e28a52','#fcdb90'];
  const pale = ['#f3ddb5','#d3b67e','#a9b39a','#7d9e91','#b1b6a1','#d9c6a4','#e9c499','#f4dec1'];
  return {format:'kiku-studio',version:1,name:'朱砂八瓣',circumference:240,thread:0.85,start:1,
    anchors:{A:{near:0.072,far:0.64},B:{near:0.08,far:0.62}},
    rows:warm.flatMap((color,i)=>[{group:'A',color,gap:0.038},{group:'B',color:pale[i],gap:0.038}])};
}
const bounded=(n,a,b)=>Number.isFinite(n)&&n>=a&&n<=b;
export function validate(d) {
  if (!d || d.format!=='kiku-studio' || d.version!==1) throw Error('文件格式或版本不受支持');
  if (typeof d.name!=='string'||!d.name.trim()||d.name.length>50) throw Error('图样名须为 1–50 字');
  if (!bounded(d.circumference,120,480)||!bounded(d.thread,0.25,2)||!Number.isInteger(d.start)||!bounded(d.start,1,8)) throw Error('请核对球周、线径和起针经线');
  if (!Array.isArray(d.rows)||!d.rows.length||d.rows.length>32) throw Error('图样须有 1–32 圈');
  const offset={A:0,B:0}, seen={A:false,B:false};
  for (const g of ['A','B']) {
    let a=d.anchors?.[g];
    if (!a||!bounded(a.near,0.03,0.35)||!bounded(a.far,0.42,0.90)) throw Error('定位点超出可用区间');
  }
  for (const row of d.rows) {
    if (!row||!['A','B'].includes(row.group)||typeof row.color!=='string'||!/^#[0-9a-f]{6}$/i.test(row.color)||!bounded(row.gap,0.004,0.10)) throw Error('圈序、线距或颜色无效');
    const g=row.group;
    if (seen[g]) offset[g]+=row.gap;
    seen[g]=true;
    if (d.anchors[g].far+offset[g]>0.995) throw Error(g+' 组外尖越过赤道，请缩小圈距或向极点移动外尖');
  }
  return d;
}
export function point(line, fraction) {
  const lon=line*TAU/8, t=fraction*PI/2;
  return [Math.sin(t)*Math.cos(lon),-Math.sin(t)*Math.sin(lon),Math.cos(t)];
}
export const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
export function arc(a,b,n=24) {
  const ang=Math.acos(clamp(dot(a,b),-1,1)), den=Math.sin(ang);
  if (ang<1e-10) return [a,b];
  if (Math.abs(den)<1e-10) throw Error('对跖点没有唯一短弧');
  return Array.from({length:n+1},(_,i)=>{
    const u=Math.sin(ang*(1-i/n))/den, v=Math.sin(ang*i/n)/den;
    return a.map((x,k)=>u*x+v*b[k]);
  });
}
export function compile(d) {
  validate(d);
  const levels={A:0,B:0}, offsets={A:0,B:0};
  return d.rows.flatMap((row,ri)=>{
    const g=row.group, level=levels[g]++;
    if(level) offsets[g]+=row.gap;
    const pin=(j)=>{
      const line=(d.start-1+(g==='B'?1:0)+j)%8;
      const fraction=d.anchors[g][j%2?'far':'near']+offsets[g];
      return {line:line+1,fraction,p:point(line,fraction)};
    };
    return Array.from({length:8},(_,j)=>{
      const a=pin(j),b=pin(j+1);
      return {row:ri,level,group:g,color:row.color,j,a,b,points:arc(a.p,b.p)};
    });
  });
}
// Total length of the laid great-circle arcs, excluding buried yarn and finishing tails.
export function surfaceLength(segments, circumference) {
  const radius = circumference / TAU;
  return radius * segments.reduce((sum, segment) => {
    const angle = Math.acos(clamp(dot(segment.a.p, segment.b.p), -1, 1));
    return sum + angle;
  }, 0);
}
export function camera(yaw,tilt) {
  const c=Math.cos(yaw),s=Math.sin(yaw),ct=Math.cos(tilt),st=Math.sin(tilt);
  return p=>[-s*p[0]+c*p[1],ct*c*p[0]+ct*s*p[1]-st*p[2],st*c*p[0]+st*s*p[1]+ct*p[2]];
}
export function visible(points,project) {
  const runs=[];let prior=null,run=null;
  for(const p of points) {
    const q=project(p);
    if (prior && (prior[2]>=0)!==(q[2]>=0)) {
      const t=prior[2]/(prior[2]-q[2]),h=[prior[0]+t*(q[0]-prior[0]),prior[1]+t*(q[1]-prior[1]),0];
      if(run) {run.push(h);run=null;} else {run=[h];runs.push(run);}
    }
    if(q[2]>=0) {if(!run){run=[];runs.push(run);}run.push(q);}
    prior=q;
  }
  return runs;
}
