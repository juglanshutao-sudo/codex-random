'use strict';
const {tau,wrap,dimensions,solve}=MirrorOptics, {svg,actor,backdrop,filmSheet}=MirrorArt;
const $=id=>document.getElementById(id);
const stage=$('stage'), ctx=stage.getContext('2d');
let count=12, phase=0, observer=0, running=false, lastTime=0, request=0;
let cells=[], scenery=null, generation=0, sceneGeneration=0, activeCell=-1;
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
  $('frames').innerHTML=source.map((body,i)=>'<button class="frame" aria-label="选择第 '+(i+1)+' 格" aria-pressed="false" data-index="'+i+'">'+svg(180,120,body)+'<span>'+String(i+1).padStart(2,'0')+'</span></button>').join('');
  const images=await Promise.all(source.map(body=>picture(svg(540,360,'<g transform="scale(3)">'+body+'</g>'))));
  if(version===generation){cells=images;activeCell=-1;render();}
}
async function loadScene(){
  const version=++sceneGeneration, img=await picture(svg(800,380,backdrop($('scene').value)));
  if(version===sceneGeneration){scenery=img;render();}
}
function diagram(hit){
  const ox=149, oy=102, radius=77, point=(p,r=radius)=>[ox+p[0]*r,oy+p[1]*r];
  const xy=(p,r)=>point(p,r).map(v=>v.toFixed(2)).join(',');
  const polar=(angle,length)=>[Math.sin(angle)*length,Math.cos(angle)*length];
  const step=tau/count;
  let draw='<circle cx="'+ox+'" cy="'+oy+'" r="'+(radius+5)+'" fill="none" stroke="#bcb095"/><circle cx="'+ox+'" cy="'+oy+'" r="'+radius+'" fill="#e0d4b7" stroke="#807b69"/><circle cx="'+ox+'" cy="'+oy+'" r="'+(radius-7)+'" fill="#eee5d1"/>';
  for(let i=0;i<count;i++){
    const angle=phase-i*step;
    const start=polar(angle-step/2,1),end=polar(angle+step/2,1);
    if(i===hit.cell)draw+='<path d="M'+xy(start)+' A77 77 0 0 0 '+xy(end)+'" fill="none" stroke="#ad472b" stroke-width="6"/>';
    draw+='<path d="M'+xy(start)+' L'+xy(polar(angle-step/2,.90))+'" stroke="#857a67"/>';
    const corners=[polar(angle-step/2,.5/Math.cos(step/2)),polar(angle+step/2,.5/Math.cos(step/2))];
    draw+='<path d="M'+xy(corners[0])+' L'+xy(corners[1])+'" stroke="'+(i===hit.facet?'#a13f24':'#5a7478')+'" stroke-width="'+(i===hit.facet?5:3)+'"/>';
    const [tx,ty]=point(polar(angle,.80));
    draw+='<text x="'+tx+'" y="'+(ty+2.4)+'" text-anchor="middle" font-size="7.5" fill="#716b5c" font-family="monospace">'+String(i+1).padStart(2,'0')+'</text>';
  }
  // The observer is at 3R. A small axis break clips only the illustrated incoming segment.
  const eyeDir=[Math.sin(observer),Math.cos(observer)], endpoint=eyeDir.map(v=>1.43*v);
  draw+='<path d="M'+xy(endpoint)+' L'+xy(hit.mirror)+'" stroke="#4b6c76" stroke-width="2" stroke-dasharray="3 3"/><path d="M'+xy(hit.mirror)+' L'+xy(hit.strip)+'" stroke="#b84d2c" stroke-width="2.7"/>';
  for(const [p,color] of [[hit.mirror,'#ad472b'],[hit.strip,'#ad472b'],[endpoint,'#466676']]){
    const [x,y]=point(p);draw+='<circle cx="'+x+'" cy="'+y+'" r="3.5" fill="'+color+'"/>';
  }
  const [lx,ly]=point(endpoint);draw+='<text x="'+lx+'" y="'+(ly+11)+'" font-size="9" text-anchor="middle" fill="#405758">观察点 · 3R</text>';
  $('optics').innerHTML=draw;
}
function render(){
  const center=solve(count,phase,observer);if(!center)return;
  if(scenery)ctx.drawImage(scenery,0,0,800,380);
  if(cells.length===count){
    const w=354, x0=(800-w)/2, half=.5*Math.tan(Math.PI/count);
    for(let x=0;x<w;x++){
      const ray=solve(count,phase,observer,(2*(x+.5)/w-1)*half*.92);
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
function choose(i){stop();phase=wrap(observer+wrap(i,count)*tau/count,tau);render();}
function measure(){const m=dimensions(count,Number($('diameter').value));$('measure').textContent='画带 '+m.strip.toFixed(1)+' mm　·　单镜面宽 '+m.facet.toFixed(2)+' mm';}
$('play').addEventListener('click',toggle);
$('previous').addEventListener('click',()=>choose(solve(count,phase,observer).cell-1));
$('next').addEventListener('click',()=>choose(solve(count,phase,observer).cell+1));
$('angle').addEventListener('input',()=>{stop();phase=radians(Number($('angle').value));render();});
$('eye').addEventListener('input',()=>{observer=radians(Number($('eye').value));render();});
$('count').addEventListener('change',()=>{stop();count=Number($('count').value);cells=[];activeCell=-1;loadCells().catch(sceneError);measure();});
$('scene').addEventListener('change',()=>loadScene().catch(sceneError));
$('subject').addEventListener('change',()=>loadCells().catch(sceneError));
$('diameter').addEventListener('change',measure);
$('frames').addEventListener('click',event=>{const frame=event.target.closest('button[data-index]');if(frame)choose(Number(frame.dataset.index));});
$('download').addEventListener('click',()=>{
 const size=Number($('diameter').value), blob=new Blob([filmSheet(count,size,$('subject').value)],{type:'image/svg+xml;charset=utf-8'}),link=document.createElement('a');
 const url=URL.createObjectURL(blob);link.href=url;link.download='mirror-reel-'+$('subject').value+'-'+count+'x-'+size+'mm.svg';
 link.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
});
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();});
stop();measure();loadScene().catch(sceneError);loadCells().catch(sceneError);
