'use strict';
const ArtTools=function artTools(Rim){
 const fmt=n=>Number(n.toFixed(2));
 const points=pts=>pts.map(p=>fmt(p[0])+','+fmt(p[1])).join(' ');
 const path=(pts,close=false)=>'M'+pts.map(p=>fmt(p[0])+' '+fmt(p[1])).join(' L')+(close?' Z':'');
 function blend(a,b,t){const hx=s=>[1,3,5].map(i=>parseInt(s.slice(i,i+2),16));const A=hx(a),B=hx(b);return '#'+A.map((v,i)=>Math.max(0,Math.min(255,Math.round(v+(B[i]-v)*t))).toString(16).padStart(2,'0')).join('');}
 function silhouette(s,side){
 const shape=Rim.mesh(s).ring.map(p=>[side==='A'?p.x:-p.x,-(side==='A'?p.a:p.b)]);
 return path(shape,true);
 }
 function flat(g,f){
 let last=0,turn=0,x=0,y=0;
 const vertices=g.edges.map((edge,i)=>{
 const delta=i===0?edge.angle:Math.atan2(Math.sin(edge.angle-last),Math.cos(edge.angle-last));
 turn+=delta;last=edge.angle;
 const p={x,y,z:g.ring[i].z};const direction=turn*f+Math.PI*(1-f);
  x+=edge.length*Math.cos(direction);y+=edge.length*Math.sin(direction);return p;
 });
 vertices.push({x,y,z:g.ring[0].z});
 const midX=(Math.max(...vertices.map(p=>p.x))+Math.min(...vertices.map(p=>p.x)))/2;
 const midY=(Math.max(...vertices.map(p=>p.y))+Math.min(...vertices.map(p=>p.y)))/2;
 return vertices.map(p=>({...p,x:p.x-midX,y:p.y-midY}));
 }
 function terrain(seed){
 let d='';
 for(let j=0;j<14;j++){
 const line=[];
 const r=84+j*10;
 for(let i=0;i<=110;i++){
 const a=i/110*Math.PI*2,w=r*(1+.047*Math.cos(a*5+seed)+.033*Math.sin(a*3-1)+.02*Math.sin(a*11+seed));
 line.push([344+1.96*w*Math.cos(a),165+.60*w*Math.sin(a)]);
 }
 d+='<path d="'+path(line,true)+'" fill="none" stroke="#6c9582" stroke-width="'+(j%4===0?.85:.55)+'" opacity="'+(j%4===0?.44:.28)+'"/>';
 }
 return d;
 }
 function sculpture(s,az,el,fold=1){
 const g=Rim.mesh(s),v=fold===1?[...g.ring,g.ring[0]]:flat(g,fold);
 const proj=p=>Rim.project(p,az,el),raw=v.flatMap(p=>[proj(p),proj({...p,z:0})]);
 const xmin=Math.min(...raw.map(p=>p.x)),xmax=Math.max(...raw.map(p=>p.x)),ymin=Math.min(...raw.map(p=>p.y)),ymax=Math.max(...raw.map(p=>p.y));
 const scale=Math.min(474/Math.max(1,xmax-xmin),180/Math.max(1,ymax-ymin),6.1);
 const xy=p=>{const q=proj(p);return [340+(q.x-(xmin+xmax)/2)*scale,159-(q.y-(ymin+ymax)/2)*scale];};
 const polys=[];
 for(let i=0;i<g.ring.length;i++){
 const p=v[i],q=v[i+1],lo={...p,z:0},end={...q,z:0},dx=q.x-p.x,dy=q.y-p.y,ln=Math.hypot(dx,dy);
 const facing=(dy*Math.sin(az*Math.PI/180)+dx*Math.cos(az*Math.PI/180))/ln;
 const lit=(dy*.26-dx*.62)/ln;
 const color=facing>0?blend(s.color,'#fff1cf',.30+lit*.32):blend(s.color,'#45655a',.42+lit*.15);
 const pts=[xy(p),xy(q),xy(end),xy(lo)];
 const fibre=(f,h)=>xy({x:p.x+dx*f,y:p.y+dy*f,z:h*(p.z+(q.z-p.z)*f)});
 let detail='';
 for(let k=1;k<=3;k++){
 const f=k/4,den=.10+.04*Math.sin(i*1.7+k),h=.38+.20*Math.sin(i*.8+k*1.2);
 detail+='<path d="'+path([fibre(f,den),fibre(f+.014,h)])+'" stroke="#674f3b" opacity=".19" stroke-width=".62"/>';
 }
 const top=path([xy(p),xy(q)]);
 polys.push({depth:(proj(p).depth+proj(q).depth+proj(lo).depth+proj(end).depth)/4,
 svg:'<polygon points="'+points(pts)+'" fill="'+color+'" stroke="'+color+'" stroke-width=".65"/>'+detail+'<path d="'+top+'" stroke="#f8e1b5" stroke-width="2.3" stroke-linecap="round"/>'});
 }
 // Vertical wall panels are painter-sorted along the horizontal eye direction.
 polys.sort((a,b)=>a.depth-b.depth);
 return '<ellipse cx="341" cy="'+fmt(163+(ymax-ymin)*scale*.5)+'" rx="'+fmt(Math.max(38,(xmax-xmin)*scale*.46))+'" ry="9" fill="#102e2c" opacity=".55"/>'+polys.map(x=>x.svg).join('');
 }
 function profile(s,side){
 return '<path d="'+silhouette(s,side)+'" fill="'+s.color+'" stroke="#263f39" stroke-width=".65" stroke-linejoin="round"/>';
 }
 function galleryArt(s,mode='A'){
 const side=mode==='A'?'A':'B',id=Rim.scenes.indexOf(s)+1;
 return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 62" aria-hidden="true"><path d="M9 41 Q45 32 78 39 T151 36 M8 46 Q44 37 80 44 T153 40" fill="none" stroke="#9da58b" stroke-width=".6"/><g transform="translate(80 31) scale(1.65)">'+profile(s,side)+'</g><path d="M9 54 H151" stroke="#a7ae96" stroke-width=".55" stroke-dasharray="'+id+' 4"/></svg>';
 }
 return {points,path,blend,silhouette,flat,terrain,sculpture,profile,galleryArt};
};
if(typeof module!=='undefined') module.exports=ArtTools;
