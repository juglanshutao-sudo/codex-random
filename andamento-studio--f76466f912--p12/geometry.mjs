import {measure,fitClearances} from './seams.mjs';
export const W=840, H=480;
export const COLORS=['#e9daba','#bd9256','#bd684e','#944932','#797a5b','#515e5b','#393d36'];
export const colorNames=['石灰白','黄赭','熟陶红','铁锈','橄榄石','青板岩','玄青'];
export const presets=[
  {name:'赤陶河湾',sub:'陶土与石灰',points:[[68,324],[168,263],[268,176],[368,136],[468,176],[568,263],[668,324],[768,307]],rows:[3,2,1,0,2,3,0,4,5],count:30},
  {name:'橄榄山脊',sub:'橄榄与青板岩',points:[[63,322],[193,247],[298,135],[421,178],[553,267],[685,217],[770,140]],rows:[5,4,0,4,1,0,5],count:34},
  {name:'折返浅滩',sub:'黄赭与玄青',points:[[80,328],[183,172],[344,117],[382,201],[333,304],[459,362],[616,292],[762,143]],rows:[6,1,0,2,0,1,6],count:41}
];
export function fresh(id=0){
  const p=presets[id];
  return {schema:1,preset:id,points:p.points.map(p=>[...p]),pitch:14,gap:2.1,stagger:true,repair:false,cuts:[],paint:[]};
}
export function validate(s){
  const finite=(n,a,b)=>Number.isFinite(n)&&n>=a&&n<=b;
  if(!s||s.schema!==1||!Number.isInteger(s.preset)||!presets[s.preset]) return false;
  const p=presets[s.preset];
  const pos=(v)=>finite(v,0,1);
  const entry=(v)=>v&&Number.isInteger(v.row)&&v.row>=0&&v.row<p.rows.length;
  return Array.isArray(s.points)&&s.points.length===p.points.length&&s.points.every(v=>Array.isArray(v)&&v.length===2&&finite(v[0],0,W)&&finite(v[1],0,H))&&finite(s.pitch,8,22)&&finite(s.gap,1,4)&&typeof s.stagger==='boolean'&&(s.repair===undefined||typeof s.repair==='boolean')&&Array.isArray(s.cuts)&&s.cuts.length<=1500&&s.cuts.every(v=>entry(v)&&pos(v.at))&&Array.isArray(s.paint)&&s.paint.length<=3000&&s.paint.every(v=>entry(v)&&pos(v.lo)&&pos(v.hi)&&v.lo<v.hi&&Number.isInteger(v.color)&&v.color>=0&&v.color<COLORS.length);
}
const dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
const mix=(a,b,t)=>a+(b-a)*t;
export function pathTable(points){
  const table=[];
  for(let i=0;i<points.length-1;i++){
    const b=points[i], c=points[i+1];
    const a=points[i-1]??b.map((v,j)=>2*v-c[j]);
    const d=points[i+2]??c.map((v,j)=>2*v-b[j]);
    const steps=Math.max(14,Math.ceil(dist(b,c)/2.5));
    for(let k=(i?1:0);k<=steps;k++){
      const t=k/steps;
      const xy=b.map((v,j)=>0.5*((2*v)+(-a[j]+c[j])*t+(2*a[j]-5*v+4*c[j]-d[j])*t*t+(-a[j]+3*v-3*c[j]+d[j])*t*t*t));
      const prev=table.at(-1), delta=prev?dist(xy,prev.xy):0;
      if(prev&&delta<1e-5)continue;
      table.push({xy,s:(prev?.s??0)+delta});
    }
  }
  for(let i=0;i<table.length;i++){
    const a=table[Math.max(0,i-1)].xy, b=table[Math.min(i+1,table.length-1)].xy;
    const len=dist(a,b)||1;
    table[i].n=[(a[1]-b[1])/len,(b[0]-a[0])/len];
  }
  return table;
}
function sample(table,s){
  let lo=0,hi=table.length-1;
  while(hi-lo>1){const mid=(lo+hi)>>1;if(table[mid].s<s)lo=mid;else hi=mid;}
  const a=table[lo],b=table[hi], t=Math.min(1,Math.max(0,(s-a.s)/(b.s-a.s||1)));
  const n=a.n.map((v,i)=>mix(v,b.n[i],t)),len=Math.hypot(...n)||1;
  return {xy:a.xy.map((v,i)=>mix(v,b.xy[i],t)),n:n.map(v=>v/len)};
}
const offset=({xy,n},d)=>[xy[0]+n[0]*d,xy[1]+n[1]*d];
const cross=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
export const area=(p)=>p.reduce((s,a,i)=>{const b=p[(i+1)%p.length];return s+a[0]*b[1]-a[1]*b[0];},0)/2;
function intersects(a,b,c,d){
  return cross(a,b,c)*cross(a,b,d)<-1e-9&&cross(c,d,a)*cross(c,d,b)<-1e-9;
}
function simple(poly){
  function onEdge(a,b,p){
    return Math.abs(cross(a,b,p))<1e-9&&p[0]>=Math.min(a[0],b[0])-1e-9&&p[0]<=Math.max(a[0],b[0])+1e-9&&p[1]>=Math.min(a[1],b[1])-1e-9&&p[1]<=Math.max(a[1],b[1])+1e-9;
  }
  for(let i=0;i<poly.length;i++)for(let j=i+2;j<poly.length;j++){
    if(!i&&j===poly.length-1)continue;
    const a=poly[i],b=poly[(i+1)%poly.length],c=poly[j],d=poly[(j+1)%poly.length];
    if(intersects(a,b,c,d)||onEdge(a,b,c)||onEdge(a,b,d)||onEdge(c,d,a)||onEdge(c,d,b))return false;
  }
  return true;
}
function contains(p,a){
  let inside=false;
  for(let i=0,j=p.length-1;i<p.length;j=i++){
    const b=p[i],c=p[j];
    if((b[1]>a[1])!==(c[1]>a[1])&&a[0]<(c[0]-b[0])*(a[1]-b[1])/(c[1]-b[1])+b[0])inside=!inside;
  }
  return inside;
}
const edgesCross=(p,q)=>p.some((a,i)=>q.some((b,j)=>intersects(a,p[(i+1)%p.length],b,q[(j+1)%q.length])));
const bounds=(p)=>[Math.min(...p.map(v=>v[0])),Math.min(...p.map(v=>v[1])),Math.max(...p.map(v=>v[0])),Math.max(...p.map(v=>v[1]))];
export function overlap(a,b){
  const [l,t,r,d]=a.box,[x,y,X,Y]=b.box;
  return l<X&&x<r&&t<Y&&y<d&&(edgesCross(a.poly,b.poly)||contains(a.poly,b.poly[0])||contains(b.poly,a.poly[0]));
}
function shape(table,start,end,low,high){
  const left=[],right=[];
  let folded=false,prev=null;
  const steps=Math.max(2,Math.ceil((end-start)/3));
  for(let i=0;i<=steps;i++){
    const pt=sample(table,mix(start,end,i/steps)), a=offset(pt,low),b=offset(pt,high);
    if(prev){
      const tangent=[pt.xy[0]-prev.xy[0],pt.xy[1]-prev.xy[1]];
      const back=(cur,old)=>(cur[0]-old[0])*tangent[0]+(cur[1]-old[1])*tangent[1]<=0;
      if(back(a,left.at(-1))||back(b,right.at(-1)))folded=true;
    }
    left.push(a);right.push(b);prev=pt;
  }
  const poly=left.concat(right.reverse()).map(p=>p.map(v=>Math.round(v*1000)/1000));
  const broken=poly.some((a,i)=>poly.some((b,j)=>j>i+1&&!(i===0&&j===poly.length-1)&&intersects(a,poly[(i+1)%poly.length],b,poly[(j+1)%poly.length])));
  return {poly,box:bounds(poly),folded:folded||broken||area(poly)<=0.2};
}
function shade(hex,n){
  return '#'+[1,3,5].map(i=>Math.max(0,Math.min(255,parseInt(hex.slice(i,i+2),16)+n)).toString(16).padStart(2,'0')).join('');
}
export function layout(s){
  const spec=presets[s.preset], table=pathTable(s.points), length=table.at(-1)?.s??0, stones=[], holes=[];
  if(length<8)return {stones,holes,table,length,short:true,seams:measure(stones,s.gap)};
  for(let row=0;row<spec.rows.length;row++){
    const d=(row-(spec.rows.length-1)/2)*s.pitch, h=(s.pitch-s.gap)/2;
    const phase=s.stagger&&row%2?0.5:0;
    const stops=[0,1,...s.cuts.filter(c=>c.row===row).map(c=>c.at)];
    for(let i=1;i<=spec.count;i++){const u=(i-phase)/spec.count;if(u>0&&u<1)stops.push(u);}
    const ticks=[...new Set(stops)].sort((a,b)=>a-b);
    for(let i=0;i<ticks.length-1;i++){
      const lo=ticks[i],hi=ticks[i+1],u=(lo+hi)/2;
      const center=offset(sample(table,length*u),d);
      const bad=reason=>holes.push({row,lo,hi,center,reason});
      const start=lo*length+s.gap/2,end=hi*length-s.gap/2;
      if(end-start<1.5){bad('片长不足');continue;}
      const form=shape(table,start,end,d-h,d+h);
      if(form.folded){bad('内弯翻折');continue;}
      const [x,y,X,Y]=form.box;
      if(x<0||y<0||X>W||Y>H){bad('超出画板');continue;}
      if(stones.some(st=>overlap(st,form))){bad('石片相交');continue;}
      const edit=s.paint.findLast(v=>v.row===row&&u>=v.lo&&u<=v.hi);
      const color=edit?.color??spec.rows[row];
      const variation=Math.round(Math.sin((row+1)*71.25+lo*299.53)*8);
      stones.push({...form,row,lo,hi,center,color,fill:shade(COLORS[color],variation),id:row+'-'+lo.toFixed(7)});
    }
  }
  let seams=measure(stones,s.gap),changed=0;
  if(s.repair&&seams.narrow.length){
    const {changed:shaped,lost}=fitClearances(stones,s.gap,seams.narrow);
    changed=shaped.size;
    for(let i=stones.length-1;i>=0;i--){
      const st=stones[i];
      if(lost.has(st.id)||!simple(st.poly)){
        holes.push({row:st.row,lo:st.lo,hi:st.hi,center:st.center,reason:lost.has(st.id)?'修边后过小':'修边后轮廓退化'});
        stones.splice(i,1);
      }
    }
    seams=measure(stones,s.gap);
  }
  return {stones,holes,table,length,short:false,seams,changed};
}
export function split(s,stone,length){
  if((stone.hi-stone.lo)*length/2<s.gap+1.5||s.cuts.length>=1500)return false;
  s.cuts.push({row:stone.row,at:(stone.lo+stone.hi)/2});return true;
}
export function paint(s,stone,color){
  s.paint=s.paint.filter(v=>v.row!==stone.row||v.lo<stone.lo||v.hi>stone.hi);
  if(s.paint.length>=3000)return false;
  s.paint.push({row:stone.row,lo:stone.lo,hi:stone.hi,color});return true;
}
export const pts=p=>p.map(q=>q.join(',')).join(' ');
export function svgText(s,model=layout(s)){
  return '<svg xmlns="http://www.w3.org/2000/svg" width="840" height="480" viewBox="0 0 840 480"><title>'+presets[s.preset].name+'</title><rect width="840" height="480" fill="#272b28"/><g id="tesserae">'+model.stones.map(st=>'<polygon data-stone="'+st.id+'" fill="'+st.fill+'" points="'+pts(st.poly)+'"/>').join('')+'</g></svg>';
}
