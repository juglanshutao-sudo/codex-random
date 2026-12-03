'use strict';
const $=id=>document.getElementById(id);
const plates=[
  {name:'停时',code:'STILL HOURS',near:'moth',far:'hourglass',nearTitle:'飞蛾',farTitle:'沙漏',poem:'翅上的纹路绕着同一粒尘。灯熄下去，它还在慢慢落。',anchor:'沙漏的细腰与飞蛾的胸节共用中轴（320, 240）。',ink:[[15,41,46],[96,150,149],[244,241,207]],l:5,h:2},
  {name:'浮灯',code:'DRIFT LIGHT',near:'jelly',far:'bulb',nearTitle:'水母',farTitle:'灯泡',poem:'一盏灯沉进水里。每一根颤动的线，把微光向下牵。',anchor:'水母伞盖的顶点与灯泡冠顶相接（320, 66），两者共用垂直中轴。',ink:[[48,33,41],[169,117,116],[251,233,201]],l:5,h:2},
  {name:'渡影',code:'TIDAL PASSAGE',near:'fish',far:'boat',nearTitle:'游鱼',farTitle:'帆船',poem:'鳞片上有细小的波纹。等风起时，整片水面都向前行。',anchor:'鱼腹的下沿与船舷在（390, 323）附近相切。背鳍同帆面朝向画面上方。',ink:[[31,35,55],[129,135,169],[241,232,207]],l:5,h:2}
];
const storageKey='distant-double.proofs.v1';
let recipes={};
try{const saved=JSON.parse(localStorage.getItem(storageKey));if(saved && typeof saved==='object' && !Array.isArray(saved))recipes=saved;}catch{}
function validInk(l,h){return Number.isInteger(l)&&l>=2&&l<=15&&typeof h==='number'&&Number.isInteger(h*2)&&h>=1&&h<=5;}
function remember(i,l,h){
  recipes[i]={l,h};
  try{localStorage.setItem(storageKey,JSON.stringify(recipes));}catch{}
}
const seq=i=>String(i+1).padStart(2,'0');
const sources=new Map(),initial=new Map();
const master=document.createElement("canvas");master.width=640;master.height=480;
let sample=null, shownWidth=0;
let selected=0, generation=0, renderFrame=0, ready=false;
function pixels(name){
  if(!sources.has(name))sources.set(name,new Promise((resolve,reject)=>{
    const img=new Image();
    img.onload=()=>{
      const c=document.createElement('canvas');c.width=640;c.height=480;
      const ctx=c.getContext('2d');ctx.drawImage(img,0,0);
      try{const raw=ctx.getImageData(0,0,640,480).data;resolve(Float32Array.from({length:640*480},(_,i)=>raw[i*4]/255));}catch(e){reject(e);}
    };
    img.onerror=()=>reject(new Error('读不到源版 '+name));img.src='sources/'+name+'.svg';
  }));
  return sources.get(name);
}
async function calc(p,l,h){
  const [far,near]=await Promise.all([pixels(p.far),pixels(p.near)]);
  return PrintEngine.combine(far,near,640,480,l,h,p.ink);
}
function original(i){
  if(!initial.has(i))initial.set(i,calc(plates[i],plates[i].l,plates[i].h));
  return initial.get(i);
}
function paint(canvas,buf){canvas.getContext('2d').putImageData(new ImageData(buf,640,480),0,0);}
function thumb(i,result){
  const c=document.createElement('canvas');c.width=640;c.height=480;paint(c,result.buffers[0]);
  const t=document.createElement('canvas');t.width=100;t.height=116;
  const [cx,cy]=[[194,158],[180,190],[263,194]][i];
  t.getContext('2d').drawImage(c,cx,cy,78,90,0,0,100,116);
  $('plates').children[i].querySelector('img').src=t.toDataURL();
}
async function render(){
  const token=++generation,i=selected,p=plates[i],l=+$('sigmaL').value,h=+$('sigmaH').value;
  $('lowN').textContent=l+' px';$('highN').textContent=h+' px';
  $('download').disabled=true;ready=false;$('edition').textContent='正在制版';
  try{
    const result=(l===p.l&&h===p.h)?await original(i):await calc(p,l,h);
    if(token!==generation)return;
    paint(master,result.buffers[0]);paint($('low'),result.buffers[1]);paint($('high'),result.buffers[2]);
    sample=PrintEngine.areaSampler(result.buffers[0],640,480);shownWidth=0;size();
    $('plate').dataset.params=[i,l,h].join('/');
    const isOriginal=l===p.l&&h===p.h;
    $('edition').textContent=isOriginal?'光学试印 · 原版':'自调校样 · L'+l+' / H'+h;
    remember(i,l,h);
    $('download').disabled=false;ready=true;
  }catch(e){if(token===generation)$('edition').textContent='制版失败';if(token===generation)$('status').textContent='未能读取原版。请通过本地 HTTP 服务打开画册。';}
}
function size(){
  const well=$('well').getBoundingClientRect(),fit=Math.min(640,well.width-20,(well.height-20)*4/3);
  const w=Math.max(1,Math.round(fit*Number($('scale').value)/100));
  if(sample&&w!==shownWidth){
    const h=Math.max(1,Math.round(w*.75)),canvas=$('plate');
    canvas.width=w;canvas.height=h;
    canvas.getContext('2d').putImageData(new ImageData(sample(w,h),w,h),0,0);shownWidth=w;
  }
  $('paper').style.width=w+'px';$('dimensions').textContent=w+' × '+Math.round(w*.75)+' CSS px';
  $('scaleout').textContent=$('scale').value+'% · 适屏比例';
}
function select(i){
  selected=i;const p=plates[i];
  [...$('plates').children].forEach((b,n)=>b.setAttribute('aria-pressed',String(n===i)));
  $('plateNo').textContent='圖 '+seq(i);$('title').textContent=p.name;$('plateCode').textContent='PL. '+seq(i)+' / '+p.code;
  $('poem').textContent=p.poem;$('lowtext').textContent='低通 · '+p.farTitle;$('hightext').textContent='高通 · '+p.nearTitle+'（中性底显影）';
  const saved=recipes[i];
  const version=saved&&validInk(saved.l,saved.h)?saved:p;
  $('align').textContent=p.anchor;$('sigmaL').value=version.l;$('sigmaH').value=version.h;
  $('proof').open=false;$('scale').value=100;$('status').textContent='';size();return render();
}
plates.forEach((p,i)=>{
  const b=document.createElement('button');b.className='plate';
  b.innerHTML='<img class="thumb" alt=""><span><small>PL. '+seq(i)+'</small><span class="name">'+p.name+'</span></span>';
  b.onclick=()=>select(i);$('plates').appendChild(b);
});
$('scale').oninput=size;
$('far').onclick=()=>{$('scale').value=8;size();};
$('near').onclick=()=>{$('scale').value=100;size();};
for(const id of ['sigmaL','sigmaH'])$(id).oninput=()=>{
  $('download').disabled=true;ready=false;generation++;$('edition').textContent='正在制版';
  cancelAnimationFrame(renderFrame);renderFrame=requestAnimationFrame(render);
};
$('reset').onclick=()=>{const p=plates[selected];$('sigmaL').value=p.l;$('sigmaH').value=p.h;render();};
$('download').onclick=()=>{
  if(!ready)return;
  const name='借远看我-'+seq(selected)+'-'+plates[selected].name+'-L'+$('sigmaL').value+'-H'+$('sigmaH').value+'.png';
  master.toBlob(blob=>{
    if(!blob){$('status').textContent='PNG 编码失败，请再试一次。';return;}
    const link=document.createElement('a');link.href=URL.createObjectURL(blob);link.download=name;link.click();
    setTimeout(()=>URL.revokeObjectURL(link.href),3000);$('status').textContent='已生成 '+name+' · 640 × 480 像素';
  },'image/png');
};
new ResizeObserver(size).observe($('well'));
(async()=>{
  await select(0);
  try{for(let i=0;i<plates.length;i++)thumb(i,await original(i));}catch(e){$('status').textContent='缩略图未载入，请检查原版文件。';}
})();
