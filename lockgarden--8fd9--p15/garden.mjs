// An original axonometric model. Stone, reeds and water use the same world projection.
import {pools} from './levels.mjs';
const p=(x,z,h=0)=>[349+x*.95-z*.83,76+x*.32+z*.44-h];
const xy=a=>a.map(v=>v.toFixed(1)).join(',');
const poly=(pts,fill,stroke='none',sw=1,extra='')=>'<polygon points="'+pts.map(xy).join(' ')+'" fill="'+fill+'" stroke="'+stroke+'" stroke-width="'+sw+'" '+extra+'/>';
const line=(a,b,color,width=1,extra='')=>'<path d="M'+xy(a)+'L'+xy(b)+'" fill="none" stroke="'+color+'" stroke-width="'+width+'" '+extra+'/>';
const dot=(x,y,rx,ry,color)=>'<ellipse cx="'+x+'" cy="'+y+'" rx="'+rx+'" ry="'+ry+'" fill="'+color+'"/>';
const ribbon=(arr, h)=>arr.map(([x,z])=>p(x,z,h));
const rectangle=(x,z,w,d,c=6)=>[[x+c,z],[x+w-c,z],[x+w,z+c],[x+w,z+d-c],[x+w-c,z+d],[x+c,z+d],[x,z+d-c],[x,z+c]];
function block(footprint,base,top,face,side,front,seams=false) {
  const upper=ribbon(footprint,top), lower=ribbon(footprint,base);
  let svg='';
  for(let i=0;i<upper.length;i++){
    const j=(i+1)%upper.length, a=upper[i],b=upper[j];
    if(b[0]>a[0]) continue;
    svg+=poly([a,b,lower[j],lower[i]],b[1]>a[1]?side:front,'#52604e',.8);
    if(!seams)continue;
    const d=top-base;
    for(let row=1;row*d/3<d;row++)svg+=line([a[0],a[1]+row*d/3],[b[0],b[1]+row*d/3],'#596751',.7,'opacity=".65"');
    const blocks=Math.ceil(Math.hypot(b[0]-a[0],b[1]-a[1])/18);
    for(let row=0;row<3;row++)for(let n=0;n<blocks;n++){
      const t=(n+(row%2?.8:.35))/blocks;
      if(t>1)continue;
      const x=a[0]+(b[0]-a[0])*t, y=a[1]+(b[1]-a[1])*t+row*d/3;
      svg+=line([x,y],[x-.8,y+d/3],'#61694f',.7);
    }
  }
  return svg+poly(upper,face,'#626b50',1);
}
const rng=seed=>()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
function tuft(x,z,scale=1) {
  const [cx,cy]=p(x,z,3);
  let s='';
  for(let i=0;i<5;i++){
    let w=(i-2)*2.1*scale, h=(7-Math.abs(i-2))*scale;
    s+='M'+xy([cx,cy])+'q'+(w*.3)+','+(-h*.6)+' '+w+','+(-h);
  }
  return '<path d="'+s+'" stroke="#65754e" stroke-width="1.3" fill="none"/>';
}
function pine(x,z,h,seed) {
  const [cx,cy]=p(x,z,3),r=rng(seed),w=h*.37;
  let s=dot(cx+4,cy+1,w*.65,3,'#87936b')+poly([[cx-2,cy],[cx+2.6,cy+1],[cx+1.3,cy-h*.65],[cx-.7,cy-h*.7]],'#6d5746');
  for(let k=0;k<3;k++){
    const y=cy-h*(.12+k*.20), broad=w*(1-k*.17),top=y-h*.48;
    const outline=[[cx,top],[cx+broad*.5,y-h*.22],[cx+broad*.52,y-h*.17],[cx+broad,y-3],[cx+broad*.63,y-2],[cx+broad*.7,y+1],[cx,y+3],[cx-broad*.65,y],[cx-broad*.5,y-3],[cx-broad,y-4],[cx-broad*.46,y-h*.21],[cx-broad*.54,y-h*.21]];
    s+=poly(outline,['#415d48','#506d50','#5f7955'][k],'#49664e',.5);
    s+=poly([[cx,top],[cx+broad*.5,y-h*.22],[cx+broad*.45,y-h*.16],[cx+broad,y-3],[cx+2,y+1],[cx+broad*.11,y-h*.12],[cx-broad*.15,y-h*.17]],['#6d8159','#7b8b60','#929e6c'][k]);
    for(let t=0;t<7;t++){
      const dx=(r()-.5)*broad,dy=r()*h*.13;
      s+=line([cx+dx,y-dy],[cx+dx-(dx<0?3:-3),y-dy+2],'#334f40',.7,'opacity=".7"');
    }
  }
  return s;
}
function rock(x,z,size){
  return block(rectangle(x,z,size,size*.57,size*.20),1,3+size*.12,'#bab9a0','#838b74','#969b85');
}
function lantern(x,z) {
  const [cx,cy]=p(x,z);
  return dot(cx,cy,11,3,'#7f8a6d')+block(rectangle(x-4,z-4,9,9,1),2,16,'#b2ad91','#78806e','#9b9a81')+block(rectangle(x-7,z-7,15,15,2),16,24,'#92967e','#687765','#a9a58a')+block(rectangle(x-4,z-4,9,9,1),24,32,'#ded9a5','#8a9b79','#dbd4a4')+poly([[cx-12,cy-32],[cx,cy-39],[cx+12,cy-32],[cx,cy-28]],'#6a775f','#485e4a',.8)+dot(cx,cy-40,2,2,'#758167');
}
const poolSpecs=[[37,18,146,103,47],[4,154,145,87,20],[211,167,132,88,10],[222,27,127,86,30]];
function vessel(i,L,water,active) {
  const [x,z,w,d,top]=poolSpecs[i];
  const outer=rectangle(x,z,w,d,13), wall=rectangle(x+7,z+7,w-14,d-14,11), inner=rectangle(x+12,z+12,w-24,d-24,9);
  let s=block(outer,2,top+14,'#e2d7ac','#898f72','#afb08d',true);
  s+=poly(ribbon(wall,top+14),'#7c8771','#677556',1);
  const bed=ribbon(inner,top+13);
  s+=poly(bed,'#b5b293','#6e806a',1);
  const cp='pond'+i, proportion=water[i]/L.cap[i], y0=Math.min(...bed.map(v=>v[1])),y1=Math.max(...bed.map(v=>v[1]));
  s+='<clipPath id="'+cp+'"><polygon points="'+bed.map(xy).join(' ')+'"/></clipPath><g clip-path="url(#'+cp+')">';
  const rand=rng(i+79);
  for(let j=0;j<48;j++){
    const [a,b]=p(x+rand()*w,z+rand()*d,top+13);
    s+=line([a,b],[a+4,b-1.5],'#858f6c',.8);
  }
  // A planimetric fill gauge on the basin floor stays exact at zero and full.
  if(water[i]>0){
    const surface=y1-(y1-y0)*proportion;
    s+='<rect x="0" y="'+surface+'" width="780" height="170" fill="url(#water)"/>'+line([0,surface],[780,surface],'#d5eed6',2);
    for(let j=0;j<40;j++){
      const [a,b]=p(x+rand()*w,z+rand()*d,top+13);
      if(b<surface+3)continue;
      s+='<path d="M'+xy([a,b])+'q5,-1 10,-.3t9,-.8" fill="none" stroke="'+(j%3?'#a3cfb2':'#437f74')+'" stroke-width="1.1" opacity=".7"/>';
    }
  }
  s+='</g>';
  // Broad capstones surround the inner rim.
  for(let n=14;n<w-10;n+=16){
    s+=line(p(x+n,z,top+14),p(x+n+1,z+6,top+14),'#a0a183',1);
    s+=line(p(x+n,z+d-7,top+14),p(x+n+1,z+d,top+14),'#9ba17c',1);
  }
  for(let n=14;n<d-10;n+=15){
    s+=line(p(x,z+n,top+14),p(x+6,z+n+1,top+14),'#9da280',1);
    s+=line(p(x+w-6,z+n,top+14),p(x+w,z+n+1,top+14),'#9da280',1);
  }
  const [labelX,labelY]=p(x+w*.53,z+d,top+12);
  const reached=water[i]===L.goal[i];
  s+='<g transform="translate('+labelX+','+(labelY+10)+')"><rect x="-31" y="-10" width="62" height="21" rx="3" fill="'+(reached?'#395b4e':'#f4eacd')+'" stroke="#5b705c"/><text text-anchor="middle" y="4.7" font-size="13" font-weight="700" fill="'+(reached?'#fff8df':'#344c42')+'">'+pools[i]+' '+water[i]+'</text></g>';
  if(active.includes(i))s+=poly(ribbon(outer,top+14),'none','#c46b38',2.7,'class="ripple"');
  return s;
}
function environment(four) {
  const footprint=[[-38,10],[15,-24],[293,-24],[390,12],[400,212],[369,274],[277,296],[26,301],[-37,257],[-53,97]];
  let s='<defs><linearGradient id="water" x2=".8" y2="1"><stop stop-color="#4d9083"/><stop offset="1" stop-color="#85beac"/></linearGradient><filter id="shadow" x="-40%" y="-80%" width="190%" height="270%"><feGaussianBlur stdDeviation="7"/></filter></defs>';
  s+=poly(ribbon(footprint,-20).map(([x,y])=>[x+8,y+4]),'#647157','none',1,'opacity=".26" filter="url(#shadow)"');
  s+=block(footprint,-19,1,'#a6b382','#8d9776','#a4a888',true);
  const rand=rng(165);
  for(let j=0;j<240;j++){
    let x=rand()*405-23,z=rand()*267;
    s+= j%7?line(p(x,z,2),p(x+2+rand()*4,z-1,2),'#879666',.8):tuft(x,z,.65);
  }
  const paths=[[[-20,128],[22,117],[84,129],[151,143],[208,140],[259,126],[306,110],[344,120]],[[151,143],[171,168],[174,196],[175,225],[188,259],[211,268],[235,271]]];
  for(const trail of paths){
    for(let i=1;i<trail.length;i++){
      const [x0,z0]=trail[i-1],[x1,z1]=trail[i],d=Math.hypot(x1-x0,z1-z0),count=Math.ceil(d/12);
      for(let j=0;j<count;j++){
        const t=j/count, x=x0+t*(x1-x0),z=z0+t*(z1-z0);
        s+=block(rectangle(x,z,10+rand()*3,7+rand()*3,2),1,2.8,'#d7cba3','#a1a084','#a7a285');
      }
    }
  }
  let items=[];
  for(const [x,z,h,seed] of [[-19,32,50,61],[-21,68,41,62],[11,0,62,63],[192,-3,43,64],[248,-5,58,65],[271,-4,46,66],[356,14,58,70],[364,39,40,72],[371,68,37,75],[-15,265,38,76],[2,264,27,77],[363,232,26,78]]){
    items.push([p(x,z)[1],pine(x,z,h,seed)]);
  }
  for(const [x,z,size] of [[-19,84,21],[2,75,13],[378,91,17],[330,265,16],[312,264,8],[361,241,11],[163,69,12],[280,0,15],[-22,245,15],[-4,259,10]])items.push([p(x,z)[1],rock(x,z,size)]);
  items.push([p(167,254)[1],lantern(167,254)]);
  if(!four){
    items.push([p(277,51)[1],pine(277,51,67,8)],[p(306,71)[1],pine(306,71,41,82)],[p(248,70)[1],rock(248,70,26)]);
  }
  return {s,items};
}
export function drawGarden(level,water,active=[]) {
  const {s,items}=environment(level.cap.length===4);
  for(let i=0;i<water.length;i++){
    const [x,z,w,d]=poolSpecs[i];
    items.push([p(x+w*.55,z+d*.7)[1],vessel(i,level,water,active)]);
  }
  return s+items.sort((a,b)=>a[0]-b[0]).map(x=>x[1]).join('');
}

export function flowArrow(from, to) {
  const center = i => {
    const [x,z,w,d,h] = poolSpecs[i];
    return p(x+w*.5,z+d*.5,h+18);
  };
  const a=center(from),b=center(to);
  const dx=b[0]-a[0], dy=b[1]-a[1], len=Math.hypot(dx,dy);
  const end=[b[0]-dx*11/len,b[1]-dy*11/len];
  const bend=[(a[0]+b[0])/2,(a[1]+b[1])/2-32];
  const path='M'+xy(a)+' Q'+xy(bend)+' '+xy(end);
  return '<defs><marker id="flowhead" markerUnits="userSpaceOnUse" orient="auto" markerWidth="14" markerHeight="15" refX="9" refY="7"><path d="m1 1 11 6-11 6 2-6z" fill="#aa512d" stroke="#ffedcd" stroke-width="1.2"/></marker></defs><path d="'+path+'" stroke="#fff1ca" fill="none" stroke-width="6" stroke-linecap="round"/><path d="'+path+'" stroke="#aa512d" fill="none" stroke-width="2.8" stroke-dasharray="6 3" marker-end="url(#flowhead)"/>'+dot(a[0],a[1],3.5,3.5,'#ad532e');
}
