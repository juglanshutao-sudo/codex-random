// Cartesian coordinates stay on one physical sheet regardless of display scale.
export const W=960, H=560;
export const inks=['#253958','#b14a36','#34322f'];
export const layers=['原稿','第一联','第二联','第三联'];
export const MAX_STROKES=600, MAX_POINTS=60000, MAX_PER_STROKE=3000;
const clip=(x,lo,hi)=>Math.max(lo,Math.min(x,hi));
const round=x=>Math.round(x*1000)/1000;
export function density(pressure,depth){
  const threshold=[0,.17,.38,.64][depth];
  return Math.max(0,(pressure-threshold)/(1-threshold))*[1,.78,.58,.43][depth];
}
export function pressureFor(kind,raw,fallback,detected){
  if(kind==='mouse' || !Number.isFinite(raw) || raw<=0 || (raw===.5 && !detected)) return fallback;
  return clip(raw,0,1);
}
export function grain(seed,index,depth,channel){
  let n=(seed^Math.imul(index+1,0x9e3779b1)^Math.imul(depth+1,0x85ebca6b)^Math.imul(channel+1,0xc2b2ae35))>>>0;
  n=Math.imul(n^(n>>>16),0x21f0aaad);
  n=Math.imul(n^(n>>>15),0x735a2d97);
  return ((n^(n>>>15))>>>0)/4294967296;
}
export function offset(depth,drift){
  if(!drift || !depth) return [0,0];
  return [drift*depth,drift*[0,-.42,.53,.16][depth]];
}
export function mark(stroke,layer,drift,index){
  const depth=layer-stroke.origin;
  if(depth<0) return null;
  const end=stroke.points[index],start=stroke.points[Math.max(0,index-1)];
  const value=density((start[2]+end[2])/2,depth);
  if(!value) return null;
  const fiber=grain(stroke.seed,index,depth,0);
  if(depth && fiber < (1-value)*depth*.071) return null;
  const [dx,dy]=offset(depth,drift);
  const fuzz=(i,c)=>(grain(stroke.seed,i,depth,c)-.5)*(.26+depth*.27);
  const first=Math.max(0,index-1);
  return {x0:start[0]+dx+fuzz(first,1),y0:start[1]+dy+fuzz(first,2),
    x1:end[0]+dx+fuzz(index,1),y1:end[1]+dy+fuzz(index,2),
    radius:stroke.width*(.22+value*.85)/2,
    alpha:Math.min(1,(depth===0?.28:.12)+value*(.58+.24*fiber)),color:inks[stroke.ink]};
}
export function paint(ctx,stroke,layer,drift,index){
  const m=mark(stroke,layer,drift,index);
  if(!m)return;
  ctx.globalAlpha=m.alpha;
  if(index===0 || (m.x0===m.x1 && m.y0===m.y1)){
    ctx.fillStyle=m.color; ctx.beginPath(); ctx.arc(m.x1,m.y1,m.radius,0,Math.PI*2); ctx.fill();
  } else {
    ctx.strokeStyle=m.color;ctx.lineWidth=m.radius*2;ctx.lineCap='round';
    ctx.beginPath();ctx.moveTo(m.x0,m.y0);ctx.lineTo(m.x1,m.y1);ctx.stroke();
  }
  ctx.globalAlpha=1;
}
export function blank(seed=1){
  return {format:'carbon-echo',version:1,seed:seed>>>0,title:'未题纸组',drift:2,strokes:[]};
}
export function sample(){
  const doc=blank(170319); doc.title='潮褶'; 
  // Cross-sections through a single twisting band. Each section is a recorded stroke.
  for(let k=0;k<62;k++){
    const v=k/61,points=[];
    for(let i=0;i<=110;i++){
      const u=i/110, theta=-2.38+u*5.75;
      const lift=Math.sin(Math.PI*u);
      const x=470+278*Math.cos(theta)+(v-.5)*(98*Math.cos(theta)+101*Math.sin(2*theta+.5))+31*Math.sin(2*theta);
      const y=280+129*Math.sin(theta)+59*Math.sin(2*theta+.35)+(v-.5)*(95*Math.sin(theta)+113*Math.cos(2*theta+.5));
      const p=clip(.41+.42*lift+.13*Math.sin(theta*3+v*4)-.1*v,.12,1);
      points.push([round(x),round(y),round(p)]);
    }
    doc.strokes.push({seed:170319+k,origin:0,ink:0,width:k%9===0?2.65:1.85,points});
  }
  // A second short sweep crosses the opening, as a separate vermilion plate.
  for(let k=0;k<13;k++){
    const v=k/12,points=[];
    for(let i=0;i<=55;i++){
      const u=i/55;
      points.push([round(272+431*u+22*v*Math.sin(u*4)),round(369-147*u+42*Math.sin(u*6-.8)+v*(7+15*Math.sin(Math.PI*u))),round(.64+.24*Math.sin(Math.PI*u))]);
    }
    doc.strokes.push({seed:10800+k,origin:0,ink:1,width:1.55,points});
  }
  return doc;
}
const between=(n,a,b)=>Number.isFinite(n)&&n>=a&&n<=b;
const integer=(n,a,b)=>Number.isInteger(n)&&between(n,a,b);
export function loadFolio(text){
  if(typeof text!=='string'||text.length>5000000) throw Error('画稿超过 5 MB');
  const d=JSON.parse(text);
  if(!d || d.format!=='carbon-echo'||d.version!==1||!integer(d.seed,0,4294967295)||
    typeof d.title!=='string'||!d.title.trim()||d.title.length>70||!between(d.drift,0,12)||
    !Array.isArray(d.strokes)||d.strokes.length>MAX_STROKES) throw Error('格式或版本不兼容');
  let total=0;
  for(const s of d.strokes){
    if(!s||!integer(s.seed,0,4294967295)||!integer(s.origin,0,3)||!integer(s.ink,0,2)||
       !between(s.width,1,15)||!Array.isArray(s.points)||!s.points.length||s.points.length>MAX_PER_STROKE) throw Error('笔画参数异常');
    total+=s.points.length;
    if(total>MAX_POINTS) throw Error('超过 60,000 个采样点');
    for(const p of s.points){
      if(!Array.isArray(p)||p.length!==3||!between(p[0],0,W)||!between(p[1],0,H)||!between(p[2],0,1)) throw Error('笔画采样点越界');
    }
  }
  return {format:d.format,version:d.version,seed:d.seed,title:d.title,drift:d.drift,
    strokes:d.strokes.map(s=>({seed:s.seed,origin:s.origin,ink:s.ink,width:s.width,points:s.points}))};
}
