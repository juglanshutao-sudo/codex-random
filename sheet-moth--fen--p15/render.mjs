import {BOUND,EXCLUSION,TAU} from './root.mjs';
function frame(el) {
  const box=el.getBoundingClientRect(), dpr=Math.min(2,window.devicePixelRatio||1);
  const w=Math.max(1,box.width),h=Math.max(1,box.height),ctx=el.getContext('2d');
  if(el.width!==Math.round(w*dpr)||el.height!==Math.round(h*dpr)) {el.width=Math.round(w*dpr);el.height=Math.round(h*dpr);}
  ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,w,h);
  return {ctx,w,h};
}
function line(c,points,color,width=1,dash=[]) {
  if(points.length<2)return;
  c.beginPath();points.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y));c.strokeStyle=color;c.lineWidth=width;c.setLineDash(dash);c.stroke();c.setLineDash([]);
}
function dot(c,x,y,r,fill,stroke=null,thickness=1.5) {
  c.beginPath();c.arc(x,y,r,0,TAU);c.fillStyle=fill;c.fill();if(stroke){c.strokeStyle=stroke;c.lineWidth=thickness;c.stroke();}
}
function padScales(w,h,view) {
  const scale=Math.min(w,h)/(2*view);
  return [Math.max(scale,w/(2*BOUND)),Math.max(scale,h/(2*BOUND))];
}
export function toPlane(el,e,view) {
  const b=el.getBoundingClientRect(), [sx,sy]=padScales(b.width,b.height,view);
  return [(Math.max(0,Math.min(b.width,e.clientX-b.left))-b.width/2)/sx,(b.height/2-Math.max(0,Math.min(b.height,e.clientY-b.top)))/sy].map(v=>Math.max(-BOUND,Math.min(BOUND,v)));
}
export function paintPad(el,points,result,progress,view) {
  const {ctx:c,w,h}=frame(el), [sx,sy]=padScales(w,h,view), pos=([x,y])=>[w/2+sx*x,h/2-sy*y];
  for(let i=-Math.ceil(w/(2*sx)*4);i<=Math.ceil(w/(2*sx)*4);i++) {
    const x=w/2+i*sx/4;line(c,[[x,0],[x,h]],i===0?'#9ba99a':'#dce1d1',i===0?1:0.7);
  }
  for(let i=-Math.ceil(h/(2*sy)*4);i<=Math.ceil(h/(2*sy)*4);i++) {
    const y=h/2+i*sy/4;line(c,[[0,y],[w,y]],i===0?'#9ba99a':'#dce1d1',i===0?1:0.7);
  }
  line(c,[[0,h/2],[w/2,h/2]],'#8c7964',1.4,[4,4]);
  const mapped=points.map(pos);line(c,mapped,'#b1b8a4',1.1,[3,3]);
  const idx=Math.min(points.length-1,progress);
  line(c,mapped.slice(0,Math.min(idx+1,result.nodes.length)),'#bb613d',2.8);
  if(result.invalidAt!==null) line(c,mapped.slice(Math.max(0,result.invalidAt-1),idx+1),'#a22e30',2,[4,3]);
  dot(c,w/2,h/2,Math.max(3,Math.min(sx,sy)*EXCLUSION),'#284538','#e4e8d8');
  if(mapped.length) {
    dot(c,...mapped[0],4.5,'#f8f5e7','#4c6255');
    if(idx>=0)dot(c,...mapped[idx],3.1,'#c45d35','#fff7e9',1);
  }
  c.font='italic 11px Georgia';c.fillStyle='#526356';c.fillStyle='#375147';c.fillText('0',w/2+5,h/2+12);c.fillText('Re',w-19,h/2-5);c.fillText('Im',w/2+4,12);
}
let lastKey,backing,projectCached;
function meshBackground(w,h,dpr,extent,bearing,component) {
  const el=document.createElement('canvas');el.width=Math.round(w*dpr);el.height=Math.round(h*dpr);const c=el.getContext('2d');c.scale(dpr,dpr);
  c.fillStyle='#123145';c.fillRect(0,0,w,h);
  const small=w<450, cx=w*.5, cy=h*.525, elevation=.35, ct=Math.cos(bearing),st=Math.sin(bearing);
  const scal=Math.min(w/(2.75*extent),h/(2.28*Math.sqrt(extent)+.49*extent));
  const height=1.08, se=Math.sin(elevation),ce=Math.cos(elevation);
  function project([x,y],rw) {const u=x*ct-y*st,v=x*st+y*ct;return [cx+u*scal,cy-(v*se+rw*height*ce)*scal,-v*ce+rw*height*se];}
  for(let x=12;x<w;x+=16) for(let y=13;y<h;y+=16) {c.fillStyle='#7893a129';c.fillRect(x,y,1,1);}
  for(let j=-4;j<=4;j++) {
    const x=extent*j/4;line(c,[project([x,-extent],0),project([x,extent],0)],'#88a4b21e',.7);
    line(c,[project([-extent,x],0),project([extent,x],0)],'#88a4b21e',.7);
  }
  const n=72, rings=15, facets=[];
  function pt(rad,phi) {return project([rad*Math.cos(2*phi),rad*Math.sin(2*phi)],Math.sqrt(rad)*(component===0?Math.cos(phi):Math.sin(phi)));}
  for(let i=0;i<rings;i++) for(let k=0;k<n;k++) {
    const a=k*TAU/n,b=(k+1)*TAU/n,r=extent*i/rings,s=extent*(i+1)/rings;
    const verts=[pt(r,a),pt(s,a),pt(s,b),pt(r,b)];
    const upper=Math.cos((a+b)/2)>=0;
    facets.push({verts,upper,k,i,depth:verts.reduce((q,v)=>q+v[2],0)/4});
  }
  facets.sort((a,b)=>a.depth-b.depth);
  for(const f of facets) {
    const v=f.verts,t=f.i/rings;
    const shade=(Math.cos((f.k+.5)*TAU/n-.8)+1)/2;
    const rgb=f.upper?[37+33*shade+20*t,81+40*shade+19*t,88+26*shade+16*t]:[31+10*shade+8*t,66+22*shade+14*t,95+29*shade+12*t];
    const color='rgb('+rgb.map(Math.round).join(',')+')';
    c.beginPath();v.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y));c.closePath();c.fillStyle=color;c.fill();c.strokeStyle=color;c.lineWidth=.9;c.stroke();
    line(c,[v[1],v[2]],f.upper?'#c6e5cf98':'#93bcdf91',f.i===rings-1?1.25:.6);
    if(f.k%2===0)line(c,[v[0],v[1]],f.upper?'#c9ebd4a6':'#9acbf0a1',.65);
  }
  const origin=project([0,0],0);dot(c,origin[0],origin[1],2.2,'#f0f1d9');
  for(const [tx,ty,label] of (component===0?[[.08,.22,'I'],[.90,.78,'II']]:[])) {
    const x=w*tx,y=h*ty, left=tx<.5;
    c.font='italic '+(small?15:19)+'px Georgia';c.fillStyle='#c9ddd6';c.fillText(label,x,y);
    line(c,[[x+(left?10:-5),y-4],[x+(left?21:-16),y-4],[x+(left?38:-32),y+(left?6:-12)]],'#7999a0',.8);
  }
  return {el,project};
}
export function paintSurface(el,result,idx,extent,bearing,component) {
  const {ctx:c,w,h}=frame(el),dpr=Math.min(window.devicePixelRatio||1,2);
  const key=[w,h,dpr,extent,bearing,component].join('/');
  if(key!==lastKey){const bg=meshBackground(w,h,dpr,extent,bearing,component);backing=bg.el;projectCached=bg.project;lastKey=key;}
  c.drawImage(backing,0,0,w,h);
  if(!result.nodes.length)return;
  const pts=result.nodes.map(n=>projectCached(n.z,n.w[component]));
  const traced=pts.slice(0,idx+1);
  line(c,pts,'#f9e7c477',1.15,[3,5]);line(c,traced,'#493e34',4.9);line(c,traced,'#ffb67e',2.8);
  const start=pts[0];dot(c,start[0],start[1],4,'#193a46','#fff0d6',1.4);
  const end=traced.at(-1);
  if(end) {dot(c,end[0],end[1],5,'#ffbc8c','#102e41',1.8);dot(c,end[0],end[1],1.6,'#ffeed6');}
}
