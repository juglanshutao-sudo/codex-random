'use strict';
module.exports=function auditStock(id,files,checkFeet=false){
 const assert=(ok,s)=>{if(!ok)throw Error(id+' '+s);};
 const obj=files['meshes/'+id+'.obj'],svg=files['patterns/'+id+'.svg'],pdf=files['patterns/'+id+'.pdf'];
 const pathTags=[...svg.matchAll(/<path d="([^"]+)" stroke="([^"]+)" fill="([^"]+)"/g)].map(m=>({pts:[...m[1].matchAll(/[ML](-?[\d.]+) (-?[\d.]+)/g)].map(a=>[+a[1],+a[2]]),stroke:m[2],fill:m[3]}));
 const pdfPaths=[...pdf.matchAll(/\bq [^\n]* w 1 j [^\n]* d\n([\s\S]*?)\n(?:S|f|B) Q/g)].map(m=>[...m[1].matchAll(/^([\d.-]+) ([\d.-]+) [ml]$/gm)].map(a=>[+a[1]*25.4/72,210-a[2]*25.4/72]));
 assert(pdfPaths.length===pathTags.length,'PDF/SVG path count');
 let pdfDelta=0;for(const [i,p] of pathTags.entries()){
 assert(p.pts.length===pdfPaths[i].length,'PDF subpath length');for(const [j,q] of p.pts.entries())pdfDelta=Math.max(pdfDelta,Math.hypot(q[0]-pdfPaths[i][j][0],q[1]-pdfPaths[i][j][1]));
 }
 assert(pdfDelta<.0011,'PDF path geometry');
 const rv=[...obj.matchAll(/^v ([^\n]+)$/gm)].map(m=>m[1].split(' ').map(Number)),uv=[...obj.matchAll(/^vt ([^\n]+)$/gm)].map(m=>m[1].split(' ').map(Number));
 const ring=rv.filter((p,i)=>i%2===0).map(p=>p.slice(0,2)),n=ring.length,top=rv.filter((p,i)=>i%2!==0);
 const outline=pathTags.find(o=>o.stroke==='#183f43'&&o.pts.length>2*n);
 const plinth=pathTags.find(o=>o.stroke==='#357c82'&&o.pts.length===n+1);
 assert(outline&&plinth,'cutline/plinth');
 const dx=plinth.pts[0][0]-ring[0][0],dy=plinth.pts[0][1]+ring[0][1];
 const wall=outline.pts.slice(0,n+1),sy=wall[0][1]+top[0][2];
 const total=wall[0][0]-wall[n][0];let worst=0;
 function inside([x,y],polygon){let v=false;for(let i=0,j=polygon.length-1;i<polygon.length;j=i++){
 const [a,b]=polygon[i],[c,d]=polygon[j];if((b>y)!==(d>y)&&x<(c-a)*(y-b)/(d-b)+a)v=!v;
 }return v;}
 const sub=(p,q)=>[p[0]-q[0],p[1]-q[1]];
 const length=p=>Math.hypot(...p);
 const crosses=(p,q,r,s)=>{const d=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);return d(p,q,r)*d(p,q,s)<0&&d(r,s,p)*d(r,s,q)<0;};
 function pointDistance(p,q,r){const e=sub(r,q),a=sub(p,q),u=Math.min(1,Math.max(0,(e[0]*a[0]+e[1]*a[1])/(e[0]*e[0]+e[1]*e[1])));return Math.hypot(a[0]-u*e[0],a[1]-u*e[1]);}
 const segmentDistance=(a,b,c,d)=>crosses(a,b,c,d)?0:Math.min(pointDistance(a,c,d),pointDistance(b,c,d),pointDistance(c,a,b),pointDistance(d,a,b));
 for(let i=0;i<n;i++){
 const p=ring[i],q=ring[(i+1)%n],d=sub(q,p),L=length(d),px=wall[i+1][0]-wall[i][0];
 assert(px<0&&Math.abs(-px-L)<.0011,'strip orientation/length at '+i);
 const mid=[(p[0]+q[0])/2,(p[1]+q[1])/2];
 const printNormal=[Math.sign(px)*d[1]/L,-Math.sign(px)*d[0]/L];
 assert(!inside(mid.map((v,k)=>v+.02*printNormal[k]),ring)&&inside(mid.map((v,k)=>v-.02*printNormal[k]),ring),'inward print at '+i);
 assert(Math.abs(uv[i*2][0]*total+wall[n][0]-wall[i][0])<.0011,'OBJ UV print sign');
 worst=Math.max(worst,Math.hypot(dx+p[0]-plinth.pts[i][0],dy-p[1]-plinth.pts[i][1]),Math.abs(sy-top[i][2]-wall[i][1]));
 }
 assert(worst<.002,'plinth or top mismatch');
 const glue=pathTags.filter(o=>o.fill==='#e0e9e2'),seam=glue.find(o=>Math.min(...o.pts.map(p=>p[0]))<wall[n][0]-.5);
 assert(seam,'left seam');const width=wall[n][0]-Math.min(...seam.pts.map(p=>p[0]));
 assert(width>1&&width<wall[0][0]-wall[1][0]-.2,'seam exceeds receiving face');
 assert(seam.pts.every(([x,y])=>y>=Math.max(wall[0][1],wall[1][1])+.95&&y<=sy+.002),'seam exceeds first panel height');
 // Read registration numbers from both actual print subassemblies.
 const labels=[...svg.matchAll(/<text x="([^"]+)" y="([^"]+)"[^>]*>(\d+)<\/text>/g)].map(m=>[+m[1],+m[2],+m[3]]);
 for(let i=0;i<n;i+=7){
 const nums=labels.filter(p=>p[2]===i+1);
 assert(nums.some(p=>p[0]<=wall[i][0]&&wall[i][0]-p[0]<5&&Math.abs(p[1]-(sy-1.8))<.002),'wall number');
 assert(nums.some(p=>length(sub(p,plinth.pts[i]))<=6),'base number');
 }
 const report={id,outwardPanels:n,matchedWallAndBaseLabels:n/7,seamWidthMm:width,maximumPrintPathDeltaMm:pdfDelta};
 if(checkFeet){
 const measured=[],folded=[];
 for(const tab of glue.filter(o=>o!==seam)){
 const coords=tab.pts.slice(0,-1),root=coords.filter(p=>Math.abs(p[1]-sy)<.002),peak=Math.max(...coords.map(p=>p[1]))-sy;
 assert(root.length===2,'tab root');const centre=root.reduce((v,p)=>v+p[0],0)/2;
 const i=wall.slice(0,-1).findIndex((p,k)=>p[0]>centre&&wall[k+1][0]<centre);
 assert(i>=0,'tab fold');const p=ring[i],q=ring[(i+1)%n],d=sub(q,p),l=length(d),t=d.map(v=>v/l),insideN=[t[1],-t[0]];
 const poly=coords.map(([x,y])=>[p[0]+(wall[i][0]-x)*t[0]+(y-sy)*insideN[0],p[1]+(wall[i][0]-x)*t[1]+(y-sy)*insideN[1]]);
 for(const [k,v] of poly.entries())if(coords[k][1]>sy+.01)assert(inside(v,ring),'foot '+(i+1)+' corner outside');
 let gap=Infinity;
 for(let k=0;k<poly.length;k++)for(let j=0;j<n;j++)if(i!==j)gap=Math.min(gap,segmentDistance(poly[k],poly[(k+1)%poly.length],ring[j],ring[(j+1)%n]));
 assert(gap>=.18,'foot '+(i+1)+' clearance '+gap);
 for(const other of folded)for(let k=0;k<poly.length;k++)for(let j=0;j<other.length;j++)assert(segmentDistance(poly[k],poly[(k+1)%poly.length],other[j],other[(j+1)%other.length])>=.18&&!inside(poly[k],other)&&!inside(other[j],poly),'tab overlap');
 // Plinth has a printed registration pad at this exact folded position (page x,+y downward).
 const pad=pathTags.find(o=>o.fill==='#e8ede6'&&Math.hypot(...sub(o.pts[0],[dx+poly[0][0],dy-poly[0][1]]))<.003);
 assert(pad&&poly.every((r,k)=>length(sub(pad.pts[k],[dx+r[0],dy-r[1]]))<.004),'missing or incorrect plinth glue guide');
 folded.push(poly);measured.push({panel:i+1,depthMm:+peak.toFixed(3),otherWallClearanceMm:+gap.toFixed(3)});
 }
 assert(measured.length===14,'number of feet');report.feet=measured.sort((a,b)=>a.panel-b.panel);
 }
 return report;
};
