'use strict';
const verify=function verify(Rim,Art,Paper,files){
 const result=[];const assert=(t,m)=>{if(!t)throw new Error(m);};
 const vector=(a,b)=>a.map((v,i)=>v-b[i]);
 const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
 const normalize=a=>a.map(v=>v/Math.hypot(...a));
 const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
 const deg=Math.PI/180,tilt=32*deg,Z=23,dist=650,aim=[0,0,Z];
 function external(p,az,el,perspective){
 const e=el*deg,a=az*deg;
 const eye=[dist*Math.sin(a)*Math.cos(e),-dist*Math.cos(a)*Math.cos(e),Z+dist*Math.sin(e)];
 const fwd=normalize(vector(aim,eye)),right=normalize(cross(fwd,[0,0,1])),up=cross(right,fwd);
 const rel=vector([p.x,p.y,p.z],aim),camera=vector([p.x,p.y,p.z],eye);
 const k=perspective?dist/dot(camera,fwd):1;
 return [dot(rel,right)*k,dot(rel,up)*k];
 }
 for(const s of Rim.scenes){
 const g=Rim.mesh(s),n=g.ring.length,errors=[],cameraDiff=[],scanDiff=[];
 for(const p of g.ring)for(const side of ['A','B']){
 const front=side==='A',x=front?p.x:-p.x,u=x/s.width+.5;
 const b=Rim.target(s,u,side),target=[x,(front?p.far:!p.far)?b.upper:b.lower];
 const az=front?0:180,actual=external(p,az,32,false);
 errors.push(Math.hypot(...vector(target,actual)));
 const tested=Rim.project(p,az+7,28,dist),cmp=external(p,az+7,28,true);
 cameraDiff.push(Math.hypot(tested.x-cmp[0],tested.y-cmp[1]));
 }
 for(const side of ['A','B'])for(const axis of ['azimuth','elevation']){
 const scan=Rim.scan(s,side,axis);
 assert(scan.length===25,'incomplete scan');
 for(const entry of scan){
 const a=side==='A'?0:180;
 const e=Math.max(...g.ring.map(p=>{
 const q=external(p,a+(axis==='azimuth'?entry.angle:0),32+(axis==='elevation'?entry.angle:0),true);
 return Math.hypot(...vector(q,[side==='A'?p.x:-p.x,side==='A'?p.a:p.b]));
 }));
 scanDiff.push(Math.abs(e-entry.error));
 }}
 const length=g.edges.reduce((l,e)=>l+e.length,0);
 const unrolled=Art.flat(g,0),formed=Art.flat(g,1);
 const align={x:g.ring[0].x-formed[0].x,y:g.ring[0].y-formed[0].y};
 const errorRoll=Math.max(...formed.map((v,i)=>{const p=g.ring[i%n];return Math.hypot(v.x+align.x-p.x,v.y+align.y-p.y,v.z-p.z);}));
 const edgeDrift=[];
 for(let k=0;k<=10;k++) {
 const v=Art.flat(g,k/10);
 for(let i=0;i<n;i++)edgeDrift.push(Math.abs(g.edges[i].length-Math.hypot(v[i+1].x-v[i].x,v[i+1].y-v[i].y)));
 }
 assert(Math.abs(unrolled[0].x-unrolled.at(-1).x-length)<1e-9&&unrolled.every(p=>Math.abs(p.y)<1e-10),'flat strip');
 assert(Math.max(...edgeDrift)<1e-9&&errorRoll<1e-9,'reforming mismatch');
 const sign=(p,q,r)=>(q.x-p.x)*(r.y-p.y)-(q.y-p.y)*(r.x-p.x);
 function hit(p,q,r,t){
 const on=(p,q,r)=>Math.abs(sign(p,q,r))<1e-9&&Math.min(p.x,q.x)-1e-9<=r.x&&r.x<=Math.max(p.x,q.x)+1e-9&&Math.min(p.y,q.y)-1e-9<=r.y&&r.y<=Math.max(p.y,q.y)+1e-9;
 return (sign(p,q,r)*sign(p,q,t)<0&&sign(r,t,p)*sign(r,t,q)<0)||on(p,q,r)||on(p,q,t)||on(r,t,p)||on(r,t,q);
 }
 for(let i=0;i<n;i++)for(let j=i+2;j<n;j++)if(!(i===0&&j===n-1))assert(!hit(g.ring[i],g.ring[(i+1)%n],g.ring[j],g.ring[(j+1)%n]),s.id+' footprint crosses');
 assert(Math.min(...g.ring.map(p=>p.z))>4,'insufficient wall');
 assert(Math.max(...errors,...cameraDiff,...scanDiff)<1e-9,'camera');
 const ops=Paper.sheet(s),svg=files['patterns/'+s.id+'.svg'],pdf=files['patterns/'+s.id+'.pdf'];
 assert(svg===Paper.svg(ops)&&pdf===Paper.pdf(ops),'generated paper drift');
 const inPage=([x,y])=>x>=8&&x<=289&&y>=8&&y<=202;
 assert(ops.filter(o=>o.type==='path').every(o=>o.pts.every(inPage)),'path overflow');
 assert(ops.filter(o=>o.type==='text').every(o=>o.x>=8&&o.y-o.sz>=8&&o.y<=202&&o.x+o.s.length*o.sz*.63<289),'text estimate overflows');
 const labels=ops.filter(o=>o.type==='text');
 for(let i=0;i<labels.length;i++)for(let j=i+1;j<labels.length;j++){
 const a=labels[i],b=labels[j],intersects=a.x<b.x+b.s.length*b.sz*.55&&b.x<a.x+a.s.length*a.sz*.55&&a.y>b.y-b.sz&&b.y>a.y-a.sz;
 assert(!intersects,'label overlap: '+a.s+' / '+b.s);
 }
 assert(ops.some(o=>o.type==='path'&&o.pts.length===2&&o.pts[0][1]===185&&o.pts[1][0]-o.pts[0][0]===50),'calibration bar');
 assert(svg.includes('width="297mm" height="210mm"')&&pdf.includes('/MediaBox [0 0 841.89 595.276]'),'A4 size');
 const xref=Number(pdf.match(/startxref\n(\d+)/)[1]);
 assert(pdf.slice(xref,xref+4)==='xref','PDF xref');
 for(const [i,m] of [...pdf.matchAll(/(\d{10}) 00000 n/g)].entries())assert(pdf.slice(Number(m[1])).startsWith((i+1)+' 0 obj'),'PDF object offset');
 const nodeRange=(side,axis)=>Rim.scan(s,side,axis).filter(p=>p.error<=Rim.settings.limit).map(p=>p.angle);
 const tolerances={};for(const view of ['A','B'])for(const axis of ['azimuth','elevation']){
 const v=nodeRange(view,axis);tolerances[view+'_'+axis]=[v[0],v.at(-1)];}
 result.push({scene:s.id,panels:n,perimeterMm:length,minimumHeightMm:Math.min(...g.ring.map(p=>p.z)),maxTargetErrorMm:Math.max(...errors),maxIndependentCameraDifferenceMm:Math.max(...cameraDiff,...scanDiff),maxRefoldErrorMm:errorRoll,maxPanelLengthDriftMm:Math.max(...edgeDrift),finiteBaselineMm:{A:Rim.deviation(s,'A',0),B:Rim.deviation(s,'B',0)},angleIntervalsDegrees:tolerances});
 }
 return result;
};
if(typeof module!=='undefined') module.exports=verify;
