'use strict';
const PaperTools=function paperTools(Rim){
 const W=297,H=210,c={ink:'#183f43',fold:'#357c82',glue:'#e0e9e2',paper:'#ffffff',accent:'#aa5032',light:'#aab9b4'};
 function feet(g){
 const ring=g.ring.map(p=>[p.x,p.y]),ready=[];
 const sub=(a,b)=>[a[0]-b[0],a[1]-b[1]];
 const cross=(p,q,r)=>(q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0]);
 function distance(p,a,b){const d=sub(b,a),v=sub(p,a),u=Math.max(0,Math.min(1,(d[0]*v[0]+d[1]*v[1])/(d[0]**2+d[1]**2)));return Math.hypot(v[0]-u*d[0],v[1]-u*d[1]);}
 function gap(a,b,c,d){
 if(cross(a,b,c)*cross(a,b,d)<0&&cross(c,d,a)*cross(c,d,b)<0)return 0;
 return Math.min(distance(a,c,d),distance(b,c,d),distance(c,a,b),distance(d,a,b));
 }
 function inside(p,poly){let v=false;poly.forEach(([x,y],i)=>{const [xx,yy]=poly[(i+1)%poly.length];if((p[1]<y)!==(p[1]<yy)&&p[0]<x+(p[1]-y)*(xx-x)/(yy-y))v=!v;});return v;}
 function valid(poly,index){
 if(!inside(poly[1],ring)||!inside(poly[2],ring))return false;
 return poly.every((a,k)=>{
 const b=poly[(k+1)%poly.length];
 const clearWalls=ring.every((c,j)=>j===index||gap(a,b,c,ring[(j+1)%ring.length])>=.22);
 return clearWalls&&ready.every(({foot})=>!inside(a,foot)&&!inside(foot[0],poly)&&foot.every((c,j)=>gap(a,b,c,foot[(j+1)%foot.length])>=.22));
 });
 }
 for(let i=0;i<ring.length;i+=4){
 const p=ring[i],q=ring[(i+1)%ring.length],L=g.edges[i].length,tx=(q[0]-p[0])/L,ty=(q[1]-p[1])/L;
 let choice;
 for(let depth=4;depth>=.75&&!choice;depth-=.25){
 for(const inset of [.32,.48,.64,.82,1.0,1.2]){
 const bevel=Math.min(.48,(L-2*inset-.72)/2);
 if(bevel<.08)continue;
 const local=[[L-inset,0],[L-inset-bevel,depth],[inset+bevel,depth],[inset,0]];
 const foot=local.map(([u,v])=>[p[0]+tx*u+ty*v,p[1]+ty*u-tx*v]);
 if(valid(foot,i)){choice={index:i,local,foot};break;}
 }}
 if(!choice)throw Error('No printable foot at panel '+(i+1));
 ready.push(choice);
 }
 return ready;
}
 function sheet(scene){
 const g=Rim.mesh(scene),ops=[],feetByPanel=new Map(feet(g).map(tab=>[tab.index,tab]));
 function text(x,y,sz,s,bold=false,color=c.ink){ops.push({type:'text',x,y,sz,s,bold,color});}
 function path(pts,stroke=c.ink,fill='none',width=.3,dash=[]){ops.push({type:'path',pts,stroke,fill,width,dash});}
 const line=(x1,y1,x2,y2,color=c.ink,w=.3,d=[])=>path([[x1,y1],[x2,y2]],color,'none',w,d);
 function rect(x,y,w,h,fill='none',stroke=c.ink){path([[x,y],[x+w,y],[x+w,y+h],[x,y+h],[x,y]],stroke,fill);}
 text(13,16,7,'TIDAL RIM   /   '+scene.latin.toUpperCase(),true);
 text(13,25,3.5,'OPPOSITE-VIEW PAPER SCULPTURE  /  CUT AND ASSEMBLE');
 text(215,15,3.6,'A4 LANDSCAPE   297 x 210 mm',true);
 text(215,23,3.3,'100% SCALE   /   0.16 mm stock');
 line(13,30,284,30);
 text(16,42,4,'1   CUT THE NUMBERED WALL',true);
 const sx=18,sy=88,S=g.stops,rr=g.ring,n=rr.length;
 const top=rr.map((p,i)=>[sx+S[i],sy-p.z]);top.push([sx+g.length,sy-rr[0].z]);
 const end=sx+g.length, seamHeight=rr[0].z;
 const flapWidth=Math.min(4,g.edges[0].length-.45);
 const flapTop=sy-Math.min(seamHeight,rr[1].z)+1;
 const tongue=[[end,flapTop],[end+flapWidth,flapTop+.7],[end+flapWidth,sy-1],[end,sy],[end,flapTop]];
 const wallStart=ops.length;
 path(tongue,'none',c.glue);
 const outline=[...top,[end,flapTop],...tongue.slice(1,4)];
 for(let i=n-1;i>=0;i--){
  const x=sx+S[i],base=feetByPanel.get(i);
  if(base){
   const tab=base.local.map(([u,v])=>[x+u,sy+v]);
   path([...tab,tab[0]],'none',c.glue);outline.push(...tab,[x,sy]);
   line(tab.at(-1)[0],sy,tab[0][0],sy,c.fold,.22,[1,.7]);
  }else outline.push([x,sy]);
 }
 outline.push(top[0]);path(outline);
 for(let i=1;i<=n;i++){
 const x=sx+S[i],p=rr[i%n];
 line(x,sy-p.z+.4,x,sy-.4,c.fold,.15,[1.15,.85]);
 }
 // Clockwise plinth numbering requires increasing vertices to run left on the printed wall.
 const mirror=x=>2*sx+g.length-x;
 for(const op of ops.slice(wallStart))op.pts=op.pts.map(([x,y])=>[mirror(x),y]);
 for(let i=0;i<n;i+=7)text(mirror(sx+S[i])-.5-1.45*String(i+1).length,sy-1.8,2.6,String(i+1),true,c.accent);
 text(sx-1,97,2.7,'END FLAP',true,c.accent);
 text(mirror(sx)-12,97,2.7,'1 / START',true,c.accent);
 text(17,101,3.2,'Cut solid; crease dashed. Start at right. Glue the tinted left flap behind 1, printed face against its blank back.');
 line(13,108,284,108);
 text(16,118,4,'2   CUT OUT THE PLINTH',true);
 const bx=72,by=155,bw=106,bh=58;
 rect(bx-bw/2,by-bh/2,bw,bh);
 for(const {foot} of feetByPanel.values()){
 const target=foot.map(([x,y])=>[bx+x,by-y]);
 path([...target,target[0]],'#96a99e','#e8ede6',.15);
 }
 const points=rr.map(p=>[bx+p.x,by-p.y]);
 path([...points,points[0]],c.fold,'none',.36);
 for(let i=0;i<n;i+=7){
 const [x,y]=points[i],dx=x-bx,dy=y-by,L=Math.hypot(dx,dy)||1;
 line(x,y,x+dx/L*2,y+dy/L*2,c.accent,.28);
 text(x+dx/L*4-1,y+dy/L*4+1.1,2.8,String(i+1),true,c.accent);
 }
 text(bx-8,by-bh/2+5,2.8,'B  /  LEAF',true,c.accent);
 text(bx-8,by+bh/2-2,2.8,'A  /  POOL',true,c.accent);
 text(139,118,4,'3   SET THE SIGHTLINE',true);
 const rows=[
 'Fold the tabs inward. Glue ink-side down on tinted pads.',
 'Keep numbers outside; match 1, 8, 15 and the rest.',
 'View A from the POOL edge. Walk around for view B.',
 'Use one eye. Aim at the centre, 23 mm above the base.',
 'Eye position: 551 mm horizontally from the centre,',
 '367 mm above the tabletop (650 mm sight distance).',
 'Start at 32 degrees elevation. Move slowly sideways.'
 ];
 rows.forEach((s,i)=>text(139,130+i*6,3.35,s));
 text(139,178,3.15,'CHECK BEFORE CUTTING: the bar below must measure 50 mm.',true);
 line(140,185,190,185,c.ink,.5);
 for(let i=0;i<=10;i++){const h=i%5===0?3.3:1.6;line(140+5*i,185-h,140+5*i,185+h,c.ink,.3);}
 text(138,193,3,'0');text(185,193,3,'50 mm');
 text(16,198,3,'Footprint = wall midline. Glue onto the plinth; do not cut out the inner contour.');
 return ops;
 }
 const f=n=>Number(n.toFixed(3)),rgb=h=>[1,3,5].map(i=>f(parseInt(h.slice(i,i+2),16)/255)).join(' ');
 const esc=s=>s.replace(/&/g,'&amp;').replace(/</g,'&lt;');
 function svg(ops){
 return '<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 297 210"><title>Tidal Rim / A4 cutting sheet</title>'+ops.map(o=>{
 if(o.type==='text')return '<text x="'+o.x+'" y="'+o.y+'" font-family="Arial, sans-serif" font-size="'+o.sz+'" font-weight="'+(o.bold?700:400)+'" fill="'+o.color+'">'+esc(o.s)+'</text>';
 return '<path d="'+o.pts.map(([x,y],i)=>(i?'L':'M')+f(x)+' '+f(y)).join(' ')+'" stroke="'+o.stroke+'" fill="'+o.fill+'" stroke-width="'+o.width+'" stroke-linejoin="round" stroke-dasharray="'+(o.dash.join(' ')||'none')+'"/>';
 }).join('\n')+'</svg>\n';
 }
 // ASCII-only, deterministic PDF 1.4, physical units in millimetres.
 function pdf(ops){
 const scale=72/25.4, data=[];
 const px=n=>f(n*scale),py=n=>f((H-n)*scale);
 for(const o of ops){
 if(o.type==='text'){
 const str=o.s.replace(/([\\()])/g,'\\$1');
 data.push('BT /'+(o.bold?'FB':'FR')+' '+px(o.sz)+' Tf '+rgb(o.color)+' rg 1 0 0 1 '+px(o.x)+' '+py(o.y)+' Tm ('+str+') Tj ET');continue;
 }
 data.push('q '+px(o.width)+' w 1 j ['+o.dash.map(px).join(' ')+'] 0 d');
 if(o.stroke!=='none')data.push(rgb(o.stroke)+' RG');
 if(o.fill!=='none')data.push(rgb(o.fill)+' rg');
 data.push(o.pts.map(([x,y],i)=>px(x)+' '+py(y)+' '+(i?'l':'m')).join('\n'));
 data.push((o.stroke==='none'?'f':o.fill==='none'?'S':'B')+' Q');
 }
 const stream=data.join('\n')+'\n';
 const obj=['<< /Type /Catalog /Pages 2 0 R >>','<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
 '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 '+px(W)+' '+px(H)+'] /Resources << /Font << /FR 4 0 R /FB 5 0 R >> >> /Contents 6 0 R >>',
 '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>','<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>',
 '<< /Length '+stream.length+' >>\nstream\n'+stream+'endstream'];
 let out='%PDF-1.4\n',offsets=[0];
 obj.forEach((s,i)=>{offsets.push(out.length);out+=(i+1)+' 0 obj\n'+s+'\nendobj\n';});
 const xref=out.length;out+='xref\n0 7\n0000000000 65535 f \n'+offsets.slice(1).map(n=>String(n).padStart(10,'0')+' 00000 n \n').join('');
 return out+'trailer\n<< /Size 7 /Root 1 0 R >>\nstartxref\n'+xref+'\n%%EOF\n';
 }
 return {sheet,svg,pdf};
};
if(typeof module !== 'undefined') module.exports=PaperTools;
