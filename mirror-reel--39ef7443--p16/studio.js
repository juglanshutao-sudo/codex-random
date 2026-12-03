'use strict';
const {tau,wrap,dimensions,solve}=MirrorOptics, {svg,actor,backdrop,filmSheet,registrationJig}=MirrorArt;
const $=id=>document.getElementById(id);
const stage=$('stage'), ctx=stage.getContext('2d');
let count=12, phase=8*Math.PI/180, observer=0, running=false, lastTime=0, request=0;
let cells=[], scenery=null, generation=0, sceneGeneration=0, activeCell=-1;
let offsetCells=0;
const trace=(offset=0)=>solve(count,phase,observer,offset,offsetCells*tau/count);
const radians=deg=>deg*Math.PI/180;
function picture(source){
  return new Promise((resolve,reject)=>{
    const img=new Image();
    img.onload=()=>resolve(img);img.onerror=()=>reject(new Error('图像未能载入'));
    img.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(source);
  });
}
function sceneError(){ $('stageCue').textContent='画面载入失败，请刷新'; }
async function loadCells(){
  const version=++generation, kind=$('subject').value;
  const source=Array.from({length:count},(_,i)=>actor(i,count,kind));
  $('frames').style.setProperty('--count',count);
  $('frames').innerHTML=source.map((body,i)=>'<button class="frame" aria-label="选择第 '+(i+1)+' 格" aria-pressed="false" data-index="'+i+'">'+svg(180,120,'<g transform="translate(180 0) scale(-1 1)">'+body+'</g>')+'<span>'+String(i+1).padStart(2,'0')+'</span></button>').join('');
  const images=await Promise.all(source.map(body=>picture(svg(540,360,'<g transform="scale(3)">'+body+'</g>'))));
  if(version===generation){cells=images;activeCell=-1;render();}
}
async function loadScene(){
  const version=++sceneGeneration, img=await picture(svg(800,380,backdrop($('scene').value)));
  if(version===sceneGeneration){scenery=img;render();}
}
function diagram(hit){
  const radius=79, step=tau/count;
  const xy=p=>p.map(v=>(radius*v).toFixed(2)).join(',');
  const polar=(angle,length)=>[Math.sin(angle)*length,Math.cos(angle)*length];
  const pointBetween=(a,b,k)=>a.map((v,j)=>v+(b[j]-v)*k);
  const path=(a,b)=>'M'+xy(a)+' L'+xy(b);
  let draw='<defs><marker id="arrow-strip" markerWidth="5" markerHeight="5" refX="4" refY="2.5" orient="auto"><path d="M0 0l5 2.5-5 2.5z" fill="#a74122"/></marker><marker id="arrow-eye" markerWidth="5" markerHeight="5" refX="4" refY="2.5" orient="auto"><path d="M0 0l5 2.5-5 2.5z" fill="#1c5869"/></marker></defs><circle r="83" fill="none" stroke="#aa9d80"/><circle r="79" fill="#d9ccaf" stroke="#71664e"/><circle r="70" fill="#eee5d1"/>';
  for(let i=0;i<count;i++){
    const angle=phase-i*step, bandAngle=angle+offsetCells*step;
    const start=polar(bandAngle-step/2,1), end=polar(bandAngle+step/2,1);
    if(i===hit.cell)draw+='<path d="M'+xy(start)+' A79 79 0 0 0 '+xy(end)+'" fill="none" stroke="#ad472b" stroke-width="6"/>';
    draw+='<path d="'+path(start,polar(bandAngle-step/2,.89))+'" stroke="#70654f"/>';
    const cornerRadius=.5/Math.cos(step/2);
    draw+='<path d="'+path(polar(angle-step/2,cornerRadius),polar(angle+step/2,cornerRadius))+'" stroke="'+(i===hit.facet?'#a13f24':'#536e71')+'" stroke-width="'+(i===hit.facet?4:2.5)+'"/>';
  }
  const eye=polar(observer,1.35);
  draw+='<path d="'+path(hit.strip,hit.mirror)+'" stroke="#a74122" stroke-width="4.8"/><path d="'+path(hit.mirror,eye)+'" stroke="#1c5869" stroke-width="2" stroke-dasharray="4 3"/>';
  draw+='<path d="'+path(pointBetween(hit.strip,hit.mirror,.28),pointBetween(hit.strip,hit.mirror,.56))+'" stroke="#a74122" stroke-width="2" marker-end="url(#arrow-strip)"/>';
  draw+='<path d="'+path(pointBetween(hit.mirror,eye,.79),eye)+'" stroke="#1c5869" stroke-width="2" marker-end="url(#arrow-eye)"/>';
  for(const [p,color] of [[hit.strip,'#a74122'],[hit.mirror,'#a74122']])draw+='<circle cx="'+(p[0]*radius)+'" cy="'+(p[1]*radius)+'" r="3" fill="'+color+'"/>';
  const gap=polar(observer,1.15);
  draw+='<g transform="translate('+xy(gap)+') rotate('+(-observer*360/tau)+')"><path d="M-5 1L5 -3 M-5 5L5 1" stroke="#eee5d1" stroke-width="4"/><path d="M-5 1L5 -3 M-5 5L5 1" stroke="#244f5a" stroke-width="1.45"/></g>';
  draw+='<text x="'+(eye[0]*radius)+'" y="'+(eye[1]*radius+16)+'" font-family="sans-serif" font-size="15" text-anchor="middle" fill="#193f49">眼 · 3R</text>';
  $('optics').innerHTML=draw;
  $('optics').setAttribute('aria-label','第 '+(hit.cell+1)+' 格发出的光经第 '+(hit.facet+1)+' 面镜反射到观察点。');
}
function render(){
  const center=trace();if(!center)return;
  const subject=$('subject').value==='marks'?'向右的方向校准箭头':'向右跃动的红狐';
  const background=$('scene').value==='plain'?'素纸':'月夜林地';
  stage.setAttribute('aria-label',background+'景片中，镜面呈现'+subject+'，第 '+(center.cell+1)+' 格。');
  if(scenery)ctx.drawImage(scenery,0,0,800,380);
  if(cells.length===count){
    const w=354, x0=(800-w)/2, half=.5*Math.tan(Math.PI/count);
    for(let x=0;x<w;x++){
      const ray=trace((2*(x+.5)/w-1)*half*.92);
      if(!ray)continue;
      const image=cells[ray.cell], sx=Math.max(0,Math.min(image.width-2,ray.u*image.width));
      ctx.drawImage(image,sx,0,2,image.height,x0+x,28,1,322);
    }
  }
  diagram(center);
  const pad=n=>String(n+1).padStart(2,'0');
  $('facet').textContent=pad(center.facet);$('cell').textContent=pad(center.cell);
  $('angle').value=wrap(phase*360/tau,360).toFixed(1);
  $('degrees').textContent=Number($('angle').value).toFixed(1)+'°';
  $('eyeValue').textContent=$('eye').value+'°';
  if(activeCell!==center.cell){
    Array.from($('frames').children).forEach((el,i)=>el.setAttribute('aria-pressed',String(i===center.cell)));
    activeCell=center.cell;
  }
}
function stop(){running=false;cancelAnimationFrame(request);lastTime=0;$('play').textContent='▶ 放映';$('play').setAttribute('aria-pressed','false');}
function advance(time){
  if(!running)return;
  if(lastTime){const dt=Math.min((time-lastTime)/1000,.2);phase=wrap(phase+dt*Number($('speed').value)*tau/60*Number($('direction').value),tau);}
  lastTime=time;render();request=requestAnimationFrame(advance);
}
function toggle(){
  if(running){stop();return;}
  running=true;$('play').textContent='Ⅱ 暂停';$('play').setAttribute('aria-pressed','true');request=requestAnimationFrame(advance);
}
function choose(i){
  stop();
  const shift=solve(count,observer,observer,0,offsetCells*tau/count).cell;
  phase=wrap(observer+wrap(i-shift,count)*tau/count,tau);render();
}
function measure(){
  const m=dimensions(count,Number($('diameter').value)), magnitude=Math.abs(offsetCells);
  $('measure').textContent='画带 '+m.strip.toFixed(1)+' mm　·　单镜面宽 '+m.facet.toFixed(2)+' mm';
  $('offsetValue').textContent=(offsetCells>0?'+':'')+offsetCells.toFixed(2)+' 格';
  $('correction').textContent=offsetCells===0?'画格与镜面中心已对齐。':('外带偏移 '+(magnitude*360/count).toFixed(2)+'°。从上方看，将外带'+(offsetCells>0?'顺时针':'逆时针')+'移动 '+(m.pitch*magnitude).toFixed(2)+' mm 可复位。');
}
$('play').addEventListener('click',toggle);
$('previous').addEventListener('click',()=>choose(trace().cell-1));
$('next').addEventListener('click',()=>choose(trace().cell+1));
$('angle').addEventListener('input',()=>{stop();phase=radians(Number($('angle').value));render();});
$('eye').addEventListener('input',()=>{observer=radians(Number($('eye').value));render();});
$('count').addEventListener('change',()=>{stop();count=Number($('count').value);cells=[];activeCell=-1;loadCells().catch(sceneError);measure();});
$('scene').addEventListener('change',()=>loadScene().catch(sceneError));
$('subject').addEventListener('change',()=>loadCells().catch(sceneError));
$('diameter').addEventListener('change',measure);
$('frames').addEventListener('click',event=>{const frame=event.target.closest('button[data-index]');if(frame)choose(Number(frame.dataset.index));});
$('offset').addEventListener('input',()=>{stop();offsetCells=Number($('offset').value)/100;measure();render();});
$('resetOffset').addEventListener('click',()=>{stop();offsetCells=0;$('offset').value='0';measure();render();});
function downloadSheet(jig){
  const size=Number($('diameter').value), kind=$('subject').value;
  const content=jig?registrationJig(count,size):filmSheet(count,size,kind);
  const url=URL.createObjectURL(new Blob([content],{type:'image/svg+xml;charset=utf-8'}));
  const link=document.createElement('a');
  link.href=url;link.download='mirror-reel-'+(jig?'jig':kind)+'-'+count+'x-'+size+'mm.svg';
  link.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
}
$('download').addEventListener('click',()=>downloadSheet(false));
$('jig').addEventListener('click',()=>downloadSheet(true));
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();});
stop();measure();loadScene().catch(sceneError);loadCells().catch(sceneError);
