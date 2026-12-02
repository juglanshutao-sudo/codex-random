import {pose, dot} from './geometry.mjs';
const NS='http://www.w3.org/2000/svg';
function svg(tag,attrs,parent){
  const node=document.createElementNS(NS,tag);
  for(const [key,v] of Object.entries(attrs))node.setAttribute(key,v);
  parent.append(node);return node;
}
const mix=(a,b,t)=>a.map((n,i)=>n*(1-t)+b[i]*t);
const pigments=[['#ffe6a9','#e6a15a'],['#e68b78','#a74e42'],['#f5b678','#d2694f'],['#ffda91','#de8849'],['#e79879','#b5584c'],['#f6cb87','#dd8d60']];
const letters='ABCDEF';
export const panelName=i=>letters[i];
export const edgeName=e=>e.split('-').map(i=>letters[i]).join(' ↔ ');
export function draw(stage,mesh,state,join,release) {
  const faces=pose(mesh,state.tree,state.opening/100);
  const y=state.yaw*Math.PI/180,p=state.pitch*Math.PI/180;
  const right=[-Math.sin(y),Math.cos(y),0],up=[-Math.cos(y)*Math.sin(p),-Math.sin(y)*Math.sin(p),Math.cos(p)],depth=[Math.cos(y)*Math.cos(p),Math.sin(y)*Math.cos(p),Math.sin(p)];
  const raw=faces.map(panel=>panel.map(v=>[dot(v,right),-dot(v,up),dot(v,depth)]));
  const width=stage.clientWidth||760,height=stage.clientHeight||460;
  stage.setAttribute('viewBox','0 0 '+width+' '+height);
  const points=raw.flat(),axis=i=>points.map(v=>v[i]);
  const minX=Math.min(...axis(0)),maxX=Math.max(...axis(0)),minY=Math.min(...axis(1)),maxY=Math.max(...axis(1));
  const scale=Math.min((width-2*(width<450?24:58))/Math.max(.4,maxX-minX),(height-2*(height<330?48:49))/Math.max(.4,maxY-minY));
  const panels=raw.map(panel=>panel.map(v=>[(v[0]-(minX+maxX)/2)*scale+width/2,(v[1]-(minY+maxY)/2)*scale+height/2,v[2]]));
  stage.replaceChildren();
  const defs=svg('defs',{},stage);
  const order=panels.map((panel,face)=>({face,panel,z:panel.reduce((s,q)=>s+q[2],0)/4})).sort((a,b)=>a.z-b.z);
  for(const {panel,face} of order){
    const g=svg('g',{},stage);
    const xy=(u,v)=>mix(mix(panel[0],panel[1],u),mix(panel[3],panel[2],u),v).slice(0,2);
    const pathUV=(uv)=>uv.map(([u,v],i)=>(i?'L':'M')+xy(u,v).map(n=>n.toFixed(2)).join(' ')).join('');
    const outline=panel.map(q=>q.slice(0,2).join(',')).join(' ');
    const grad=svg('linearGradient',{id:'pigment'+face,x1:'0%',y1:'0%',x2:'100%',y2:'100%'},defs);
    pigments[face].forEach((c,i)=>svg('stop',{offset:i,'stop-color':c},grad));
    svg('polygon',{points:outline,fill:'url(#pigment'+face+')',stroke:'#493a2b','stroke-width':1.2},g);
    const clip=svg('clipPath',{id:'panel'+face},defs);
    svg('polygon',{points:outline},clip);
    const motif=svg('g',{'clip-path':'url(#panel'+face+')','pointer-events':'none'},g);
    const curve=(uv,color,w,opacity=1)=>svg('path',{d:pathUV(uv),fill:'none',stroke:color,'stroke-width':w,opacity},motif);
    // Fine silk warp and a fan whose ink stays fixed to the material.
    for(let a=1;a<26;a++)curve([[a/26,0],[a/26,1]],'#693f29',.42,.30);
    for(let a=1;a<15;a++)curve([[0,a/15],[1,a/15]],'#fff3c2',.48,.39);
    const origin=face%2?[1,.92]:[0,.92],sign=face%2?-1:1;
    for(let k=1;k<=11;k++){
      const radius=k*.122,uv=[];
      for(let step=0;step<=34;step++){const angle=step*Math.PI/2/34;
        uv.push([origin[0]+sign*radius*Math.cos(angle),origin[1]-radius*Math.sin(angle)]);}
      curve(uv,'#72432e',k%3===0?2.1:.85,k%3===0?.76:.64);
    }
    for(let k=0;k<=8;k++){const angle=k*Math.PI/16;curve([origin,[origin[0]+sign*1.5*Math.cos(angle),origin[1]-1.5*Math.sin(angle)]],'#75452f',.85,.5);}
    curve([[.042,.042],[.958,.042],[.958,.958],[.042,.958],[.042,.042]],'#fff0bc',1.05,.85);
    const edges=mesh.edges.filter(e=>e.a===face||e.b===face);
    for(const e of edges){
      const [a,b]=e.ends.map(v=>panel[mesh.faces[face].indexOf(v)]);
      const d='M'+a.slice(0,2).join(' ')+'L'+b.slice(0,2).join(' ');
      const hinge=state.tree.includes(e.id),selected=e.id===join,drop=e.id===release;
      svg('path',{d,fill:'none',stroke:selected?'#124e52':drop?'#793e25':hinge?'#694634':'#f3dfb2','stroke-width':selected||drop?2.7:1.4,'stroke-dasharray':selected?'6 3':hinge?'none':'3 4','pointer-events':'none'},g);
      const target=svg('path',{d,fill:'none',stroke:'transparent','stroke-width':14,'pointer-events':'stroke','data-edge':e.id,style:'cursor:pointer'},g);
      svg('title',{},target).textContent=(hinge?'Hinge ':'Cut edge ')+edgeName(e.id);
    }
    const area=Math.abs(panel.reduce((sum,a,i)=>{const b=panel[(i+1)%4];return sum+a[0]*b[1]-a[1]*b[0];},0)/2);
    if(area>680){
      const [x,y]=xy(.51,.46),r=Math.min(10,Math.max(6,Math.sqrt(area)/16));
      svg('circle',{cx:x,cy:y,r,fill:'#ffedc9',stroke:'#7a4e34','stroke-width':.7,'pointer-events':'none'},g);
      svg('text',{x,y:y+.5,'text-anchor':'middle','dominant-baseline':'middle',fill:'#5c3926','font-family':'Georgia,serif','font-size':r*1.35,'pointer-events':'none'},g).textContent=letters[face];
    }
  }
  // Identify the proposed cut and hinge even if a pigmented panel hides them.
  const layer=svg('g',{'pointer-events':'none','aria-hidden':'true'},stage);
  const tags=[];
  for(const [id,label,ink] of [[join,'+','#075c5e'],[release,'−','#7d311e']]){
    const edge=mesh.edges.find(e=>e.id===id);
    if(!edge)continue;
    const copies=[edge.a,edge.b].map(face=>edge.ends.map(v=>panels[face][mesh.faces[face].indexOf(v)]));
    const [a,b]=copies.sort((a,b)=>b[0][2]+b[1][2]-a[0][2]-a[1][2])[0];
    const line='M'+a.slice(0,2).join(' ')+'L'+b.slice(0,2).join(' ');
    svg('path',{d:line,stroke:'#fff1cd','stroke-width':4.6},layer);
    svg('path',{d:line,stroke:ink,'stroke-width':2.7,'stroke-dasharray':id===join?'6 3':'none'},layer);
    const [x,y]=mix(a,b,.5);
    const tx=Math.max(28,Math.min(width-28,x+(id===join?-22:22)));
    let ty=Math.max(36,Math.min(height-42,y+(id===join?-14:14)));
    if(tags.some(t=>Math.abs(tx-t.x)<50&&Math.abs(ty-t.y)<21))ty+=24;
    tags.push({x:tx,y:ty});
    svg('path',{d:'M'+x+' '+y+'L'+tx+' '+ty,stroke:ink,'stroke-width':1.4},layer);
    svg('rect',{x:tx-21,y:ty-9,width:42,height:18,rx:3,fill:ink,stroke:'#fff1cd','stroke-width':.9},layer);
    svg('text',{x:tx,y:ty+3.5,'text-anchor':'middle',fill:'#fff4d8','font-family':'monospace','font-size':11},layer).textContent=label+' '+panelName(edge.a)+panelName(edge.b);
  }

}

export function drawPlan(stage,panels){
  stage.replaceChildren();
  const points=panels.flat();
  const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]);
  const x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys);
  const scale=Math.min(94/(x1-x0),64/(y1-y0));
  stage.setAttribute('viewBox','0 0 104 74');
  panels.forEach((panel,i)=>{
    const xy=panel.map(([x,y])=>[(x-(x0+x1)/2)*scale+52,((y0+y1)/2-y)*scale+37]);
    svg('polygon',{points:xy.map(p=>p.join(',')).join(' '),fill:pigments[i][0],stroke:'#654330','stroke-width':.8},stage);
  });
}
