import {view,order,esc,gaze} from './model.mjs';
const num=x=>Number(x.toFixed(2));
const ink='#242b2b', teal='#347671',rust='#b35e43',gold='#f5bc56';
function actorFigure(p,key,pose){
  const face=pose==='left'?-1:1;
  if(!p)return '';
  const color=key==='a'?teal:rust, accent=key==='a'?'#81aaa0':'#d99574';
  const hair=key==='a'
    ? '<path d="M-9 15Q-14 6-8 0Q-1-5 7 0L11 6L5 6L4 14L0 10L-1 23L-11 25Z" fill="#263433"/>'
    : '<path d="M-10 10L-11 4Q-7-3 0-2L8 0L12 4L9 7L3 5L0 11L-3 10L-4 15L-9 16Z" fill="#543c31"/>';
  if(pose==='front'||pose==='back'){
    const front=pose==='front',hairColor=key==='a'?'#263433':'#543c31';
    const head=front
      ? `<path d="M-8 5Q0-4 8 5L8 13Q5 21 0 21Q-7 18-8 13Z" fill="#d2a88a"/><path d="M-9 11Q-11-4 1-3Q10-3 10 10L6 5L1 6L-4 3L-7 10Z" fill="${hairColor}"/><path d="M-5 10h2m6 0h2m-6 6h3" fill="none"/>`
      : `<path d="M-9 9Q-10-4 0-3Q11-4 10 10L8 19L-8 19Z" fill="${hairColor}"/><path d="M-6 6Q-2 1 4 2" stroke="#ffffff44" fill="none"/>`;
    return `<g transform="translate(${num(p.x)} ${num(p.y)}) scale(${num(p.scale*.155)})" stroke="${ink}" stroke-width="1.25" stroke-linejoin="round"><path d="M-15 68h30l1 39H4L0 80l-5 27h-11Z" fill="#414a49"/><path d="M-8 20L-17 24Q-23 30-25 66L-19 69L-15 42L-15 73Q0 77 15 73V42L19 69L25 66Q23 30 17 24L8 20Z" fill="${color}"/><path d="M-6 17v5q6 5 12 0v-5Z" fill="#bd9275"/>${front?'<path d="M-8 22L0 31L8 22M0 31v40" fill="none"/>':'<path d="M-13 33Q0 39 13 33" fill="none"/>'}${head}</g>`;
  }
  return `<g transform="translate(${num(p.x)} ${num(p.y)}) scale(${num(face*p.scale*.155)} ${num(p.scale*.155)})" stroke="${ink}" stroke-width="1.25" stroke-linejoin="round">
  <path d="M-16 68L14 67L12 107L2 107L0 79L-5 107L-16 107Z" fill="#414a49"/>
  <path d="M-8 20Q-16 22-19 31L-25 65L-20 69L-15 57L-16 74Q0 77 17 70L14 32Q11 24 5 22Z" fill="${color}"/>
  <path d="M-8 23L-4 42L5 28L10 38L7 24L3 20Z" fill="${accent}"/>
  <path d="M-15 32L-12 48L-16 70M8 39L7 70M-10 56L-2 55" fill="none"/>
  <path d="M-4 15L-5 23L1 27L6 22L5 16Z" fill="#b68c70"/>
  <path d="M-8 6Q-5-1 4 1Q9 2 9 9L13 13L9 14L8 19Q4 22-2 18L-6 15Z" fill="#d2a88a"/>
  ${hair}<path d="M5 9L8 9M6 16L9 16" fill="none"/>
  <path d="M-19 67L-23 65L-24 71L-20 74Z" fill="#ca9a7c"/></g>`;
}
function station(s,v){
  const f=640*s.lens/36;
  function camera([x,y,z]){
    const dx=x-s.c.x,dy=y-s.c.y;
    return [dx*-v.fy+dy*v.fx,14-z,dx*v.fx+dy*v.fy];
  }
  function polygon(vertices,fill,stroke='none',sw=1){
    const pts=vertices.map(camera),out=[];
    for(let i=0;i<pts.length;i++){
      const a=pts[(i+pts.length-1)%pts.length],b=pts[i];
      if((a[2]>=1)!==(b[2]>=1)){
        const t=(1-a[2])/(b[2]-a[2]);out.push([a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]),1]);
      }
      if(b[2]>=1)out.push(b);
    }
    if(out.length<3)return '';
    return `<polygon points="${out.map(([x,y,d])=>num(320+x*f/d)+','+num(132+y*f/d)).join(' ')}" fill="${fill}" stroke="${stroke}" stroke-width="${sw}"/>`;
  }
  const wall=v.fy<=0?-24:88;
  const rect=(x1,x2,z1,z2,fill,delta=0,stroke='none',sw=1)=>polygon([[x1,wall+delta,z1],[x2,wall+delta,z1],[x2,wall+delta,z2],[x1,wall+delta,z2]],fill,stroke,sw);
  let out=rect(-500,500,0,70,'#d5ccae');
  for(let x=-440;x<470;x+=32){
    out+=rect(x+1,x+30,8,32,'#97aaa0',0,'#777e6d',2);
    out+=rect(x+2,x+29,26,30,'#c5cbb7');
    out+=rect(x+14.5,x+15.5,8,32,'#656f63');
    out+=rect(x+1,x+30,16.5,17.5,'#657467');
    out+=rect(x+30,x+32,0,40,'#70766b');
  }
  out+=rect(-500,500,0,6,'#7e8979')+rect(-500,500,32.5,35,'#616c60')+rect(-500,500,35,36,'#d5b87d');
  for(let x=-120;x<=220;x+=18)out+=polygon([[x,wall,0],[x+.14,wall,0],[x+.14,130,0],[x,130,0]],'#b8ad94');
  for(let y=-12;y<=100;y+=11)out+=polygon([[-150,y,0],[230,y,0],[230,y+.12,0],[-150,y+.12,0]],'#ab9f86');
  return out;
}
export function frame(s,{hud=false,index=1}={}){
  const v=view(s);
  let contents='<rect width="640" height="360" fill="#dbcfb1"/>';
  if(v.aimValid){
    contents+=station(s,v);
    const figures=['a','b'].filter(k=>v[k]).sort((x,y)=>v[y].depth-v[x].depth);
    for(const k of figures){
      contents+=actorFigure(v[k],k,gaze(s,v,k).pose);
    }
  }else contents+='<text x="320" y="180" fill="#323831" text-anchor="middle" font-size="21">移动机位以确定拍摄方向</text>';
  if(hud){
    contents+=`<g stroke="#fff7db" stroke-width="2" fill="none" opacity=".9"><path d="M20 54V22H59M581 22H620V54M20 305V338H59M581 338H620V305"/><path d="M313 180H327M320 173V187" opacity=".8"/></g><g font-family="monospace" font-size="13" fill="#fff7e1"><rect x="27" y="28" width="101" height="22" fill="#28302c" opacity=".88"/><text x="35" y="44">CAM ${String(index).padStart(2,'0')} · 16:9</text></g>`;
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 360" role="img" aria-label="机位投影，${esc(order(v))}">${contents}</svg>`;
}
export function stage(s,active){
  const v=view(s),sx=5,ox=26,oy=15;
  const X=p=>ox+p.x*sx,Y=p=>oy+p.y*sx;
  const a=s.a,b=s.b,c=s.c,f=v.fx,g=v.fy;
  const k=18/s.lens;
  let out='<rect width="552" height="350" fill="#e5e3d4"/><g stroke="#afbaae" stroke-width=".6">';
  for(let n=0;n<=100;n+=5)out+=`<path d="M${26+n*5} 15v320"/>`;
  for(let n=0;n<=64;n+=5)out+=`<path d="M26 ${15+n*5}h500"/>`;
  out+='</g><rect x="26" y="15" width="500" height="320" fill="none" stroke="#7a897c" stroke-dasharray="3 3"/>';
  if(v.aimValid)out+=`<path d="M${X(c)} ${Y(c)}l${(f-g*k)*255} ${(g+f*k)*255}L${X(c)+(f+g*k)*255} ${Y(c)+(g-f*k)*255}Z" fill="#eab85f" fill-opacity=".25" stroke="#b58b43" stroke-dasharray="5 5"/>`;
  const dx=b.x-a.x,dy=b.y-a.y;
  if(v.side!==null)out+=`<path d="M${X(a)-dx*90} ${Y(a)-dy*90}L${X(b)+dx*90} ${Y(b)+dy*90}" stroke="#5e7166" stroke-dasharray="9 6" stroke-width="1.7"/>`;
  // Arrow and signed normal stay attached to the directed actor axis as it rotates.
  if(v.side!==null){
    const length=Math.hypot(dx,dy),ux=dx/length,uy=dy/length;
    const mx=(X(a)+X(b))/2,my=(Y(a)+Y(b))/2,angle=Math.atan2(uy,ux)*180/Math.PI;
    out+=`<g transform="translate(${mx} ${my}) rotate(${angle})" stroke="#465e50" stroke-width="2" fill="none"><path d="M-10 0h20l-5-4m5 4-5 4"/><path d="M0 6v13" stroke-width="1"/></g>`;
    out+=`<text x="${mx-uy*27}" y="${my+ux*27+4}" text-anchor="middle" fill="#355444" stroke="#e5e3d4" stroke-width="3" paint-order="stroke" font-size="14" font-family="sans-serif">＋</text>`;
  }
  out+='<g font-family="monospace" font-size="11" fill="#455448"><text x="35" y="33">10 × 6.4 m</text><path d="M35 311v5h50v-5" stroke="currentColor" fill="none"/><text x="92" y="319">1 m</text></g>';
  for(const [key,color,mark] of [['a',teal,'A'],['b',rust,'B'],['c',gold,'C']]){
    const p=s[key],x=X(p),y=Y(p);
    out+=`<g data-point="${key}" transform="translate(${x} ${y})" style="cursor:grab"><circle r="24" fill="transparent"/>${active===key?'<circle r="20" stroke="#373e32" stroke-dasharray="3 3" fill="none"/>':''}`;
    if(key==='c')out+=`<g transform="rotate(${Math.atan2(g,f)*180/Math.PI+90})"><path d="M-7-9L0-16L7-9" fill="#353e36"/><rect x="-12" y="-8" width="24" height="19" rx="3" fill="${color}" stroke="#514935" stroke-width="2"/></g><text y="5" text-anchor="middle" fill="#293027" font-size="12" font-family="monospace" font-weight="bold">C</text>`;
    else out+=`<circle r="14" fill="${color}" stroke="#f7f2df" stroke-width="2"/><text y="5" text-anchor="middle" fill="white" font-family="monospace" font-weight="bold" font-size="16">${mark}</text>`;
    out+='</g>';
  }
  return out;
}
