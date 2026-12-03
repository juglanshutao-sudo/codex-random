'use strict';
const $=id=>document.getElementById(id), E=Paper, clone=o=>JSON.parse(JSON.stringify(o));
const names={umber:'深褐',vermilion:'朱红',clay:'赭红',cream:'奶油',gold:'金黄',pine:'松青'};
const storageKey='paper-eclipse-studio/score/1';
let score=E.example(), frame=0, layer=-1, vertex=0, mirror=false, timer=null, drag=null;
const onion={previous:false,next:false,opacity:60};
function neighbour(offset){return (frame+offset+score.frames.length)%score.frames.length}
function ghost(direction, index){
  if(!onion[direction]) return '';
  const shapes=score.frames[index].map(s=>'<polygon points="'+s.points.map(p=>p.join(',')).join(' ')+'"/>').join('');
  return '<g class="ghost '+direction+'" data-source-frame="'+index+'" opacity="'+(onion.opacity/100)+'" pointer-events="none" aria-hidden="true">'+shapes+'</g>';
}
const tell=s=>{$('status').textContent=s};
try{
  const saved=localStorage.getItem(storageKey);
  if(saved){score=E.validate(JSON.parse(saved));tell('已恢复本机草稿')}
}catch{tell('旧草稿无法读取，已打开示例')}
function record(msg='已更新本机草稿'){
  try{localStorage.setItem(storageKey,JSON.stringify(score));tell(msg)}catch{tell('本机存储不可用，请使用保存作品')}
}
function stop(){
  if(timer!==null) clearInterval(timer);
  timer=null;$('play').textContent='▶ 播放镜中样片';$('play').setAttribute('aria-pressed','false');
}
function choose(i){stop();frame=i;layer=-1;vertex=0;render()}
function showPlate(){
  const n=score.frames.length;
  $('plateTab').setAttribute('aria-pressed',String(!mirror));
  $('mirrorTab').setAttribute('aria-pressed',String(mirror));
  $('plateTitle').textContent=mirror?'镜中取样':'印刷盘面';
  $('plateCaption').textContent=mirror?'槽 '+String(frame+1).padStart(2,'0')+' / '+n+'  ·  转角 '+E.round(E.sample(n,frame).angle)+'°':'Ø 174 mm  ·  '+n+' 槽  ·  A4';
  if(mirror){
    $('plateView').innerHTML=E.xml('<defs>'+E.buildPlate(score,'mirrorPlate')+E.aperture(n,'mirrorWindow')+'</defs><g clip-path="url(#mirrorWindow)">'+E.exposure(score,frame,'mirrorPlate')+'</g>',E.region(n),320,320,'aria-label="从印刷盘面取样的镜像姿势"');
  }else{
    $('plateView').innerHTML=E.xml(E.buildPlate(score,'studioPlate'),'-90 -90 180 180',350,350,'aria-label="旋盘印刷正面"');
  }
}
function showDraw(){
  const shapes=score.frames[frame], shape=shapes[layer];
  let handles='';
  if(shape){
    handles='<polygon points="'+shape.points.map(p=>p.join(',')).join(' ')+'" fill="none" stroke="#164941" stroke-width=".65" stroke-dasharray="1 1" pointer-events="none"/>'+
      shape.points.map(([x,y],i)=>'<g data-vertex="'+i+'"><circle cx="'+x+'" cy="'+y+'" r="3.3" fill="transparent"/><circle cx="'+x+'" cy="'+y+'" r="1.45" fill="'+(vertex===i?'#173f36':'#fffbee')+'" stroke="#173f36" stroke-width=".5"/></g>').join('');
  }
  const prev=neighbour(-1), next=neighbour(1);
  $('draw').innerHTML=E.art(shapes)+ghost('previous',prev)+ghost('next',next)+handles;
  $('ghostPrev').textContent='前 '+String(prev+1).padStart(2,'0');
  $('ghostNext').textContent='后 '+String(next+1).padStart(2,'0');
  $('ghostPrev').setAttribute('aria-pressed',String(onion.previous));
  $('ghostNext').setAttribute('aria-pressed',String(onion.next));
  $('opacityControl').hidden=!onion.previous&&!onion.next;
  $('current').textContent=String(frame+1).padStart(2,'0')+' / '+String(score.frames.length).padStart(2,'0');
}
function showTools(){
  const shapes=score.frames[frame], shape=shapes[layer];
  $('layers').innerHTML='<option value="-1">选择色块</option>'+shapes.map((s,i)=>'<option value="'+i+'">'+String(i+1).padStart(2,'0')+' · '+names[s.ink]+'</option>').join('');
  $('layers').value=layer;
  $('del').disabled=!shape;$('point').disabled=!shape||shape.points.length>=80;$('add').disabled=shapes.length>=32;
  document.querySelectorAll('#swatches button').forEach(b=>{
    b.disabled=!shape;b.setAttribute('aria-pressed',String(shape?.ink===b.dataset.ink));
  });
}
function showStrip(){
  const box=$('frames');box.style.setProperty('--count',score.frames.length);
  box.innerHTML=score.frames.map((f,i)=>'<button aria-label="选择第 '+(i+1)+' 帧" aria-pressed="'+(i===frame)+'" data-index="'+i+'"><span class="thumbNo">'+String(i+1).padStart(2,'0')+'</span>'+E.xml(E.art(f),'0 0 100 100',70,50)+'</button>').join('');
  $('dup').disabled=score.frames.length>=16;$('remove').disabled=score.frames.length<=6;
}
function render(){showPlate();showDraw();showTools();showStrip();$('title').value=score.title;$('fps').value=score.fps}
$('back').onclick=()=>choose(neighbour(-1));
$('forward').onclick=()=>choose(neighbour(1));
for(const [id,direction] of [['ghostPrev','previous'],['ghostNext','next']]){
  $(id).onclick=()=>{stop();onion[direction]=!onion[direction];showDraw()};
}
$('opacity').oninput=e=>{onion.opacity=Number(e.target.value);showDraw()};
for(const [ink,color] of Object.entries(E.inks)){
  const b=document.createElement('button');b.style.background=color;b.dataset.ink=ink;b.setAttribute('aria-label','用墨：'+names[ink]);b.title=names[ink];
  b.onclick=()=>{stop();score.frames[frame][layer].ink=ink;record();render()};$('swatches').append(b);
}
$('plateTab').onclick=()=>{stop();mirror=false;showPlate()};
$('mirrorTab').onclick=()=>{stop();mirror=true;showPlate()};
$('play').onclick=()=>{
  if(timer!==null){stop();return}
  mirror=true;layer=-1;render();$('play').textContent='Ⅱ 暂停样片';$('play').setAttribute('aria-pressed','true');
  timer=setInterval(()=>{frame=(frame+1)%score.frames.length;showPlate();showDraw();showTools();
    $('frames').querySelector('[aria-pressed=true]').setAttribute('aria-pressed','false');
    $('frames').children[frame].setAttribute('aria-pressed','true')},1000/score.fps);
};
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});
$('frames').onclick=e=>{const b=e.target.closest('[data-index]');if(b){choose(+b.dataset.index);$('frames').children[frame].focus()}};
$('layers').onchange=e=>{stop();layer=+e.target.value;vertex=0;showDraw();showTools()};
function change(action){
  stop();action(score.frames[frame]);record();render();
}
$('add').onclick=()=>change(f=>{f.push({ink:'pine',points:[[35,60],[50,30],[65,60]]});layer=f.length-1;vertex=0});
$('point').onclick=()=>change(f=>{const p=f[layer].points,a=p[vertex],b=p[(vertex+1)%p.length];
  p.splice(vertex+1,0,a.map((v,i)=>E.round((v+b[i])/2)));vertex++});
$('del').onclick=()=>change(f=>{f.splice(layer,1);layer=-1;vertex=0});
$('dup').onclick=()=>change(f=>{score.frames.splice(frame+1,0,clone(f));frame++;layer=-1;vertex=0});
$('remove').onclick=()=>change(()=>{score.frames.splice(frame,1);frame=Math.min(frame,score.frames.length-1);layer=-1;vertex=0});
$('draw').addEventListener('pointerdown',e=>{
  if(!e.isPrimary||e.button!==0)return;
  stop();
  const handle=e.target.closest('[data-vertex]'), poly=e.target.closest('[data-layer]');
  if(handle){vertex=+handle.dataset.vertex;drag=e.pointerId;$('draw').setPointerCapture(drag)}
  else{layer=poly?+poly.dataset.layer:-1;vertex=0}
  $('draw').focus({preventScroll:true});showDraw();showTools();
});
$('draw').addEventListener('pointermove',e=>{
  if(drag!==e.pointerId)return;
  const svg=$('draw'),p=new DOMPoint(e.clientX,e.clientY).matrixTransform(svg.getScreenCTM().inverse());
  score.frames[frame][layer].points[vertex]=[p.x,p.y].map(v=>E.round(E.clamp(v)));
  showDraw();showPlate();showStrip();
});
for(const name of ['pointerup','pointercancel','lostpointercapture']){
  $('draw').addEventListener(name,e=>{if(drag===e.pointerId){drag=null;record()}});
}
$('draw').addEventListener('keydown',e=>{
  if(layer<0)return;const points=score.frames[frame][layer].points;
  if(e.key==='['||e.key===']'){
    vertex=(vertex+points.length+(e.key===']'?1:-1))%points.length;showDraw();e.preventDefault();return;
  }
  const move={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];if(!move)return;
  e.preventDefault();stop();
  points[vertex]=points[vertex].map((v,i)=>E.clamp(v+move[i]*(e.shiftKey?5:1)));record();render();
});
function field(id,key,read){
  $(id).onchange=e=>{stop();
    try{const copy={...score,[key]:read(e.target.value)};score=E.validate(copy);record()}
    catch(err){tell(err.message)}render();
  };
}
field('title','title',s=>s.trim());field('fps','fps',Number);
function download(data,name,type){
  const url=URL.createObjectURL(new Blob([data],{type}));
  const a=document.createElement('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),2000);
}
function stem(){return score.title.replace(/[^\p{L}\p{N}_-]+/gu,'-').replace(/^-+|-+$/g,'')||'paper-eclipse'}
$('save').onclick=()=>{download(JSON.stringify(score),stem()+'.json','application/json');tell('已导出可编辑作品 JSON')};
$('print').onclick=()=>{download(E.sheet(score),stem()+'-A4.svg','image/svg+xml');tell('已导出 A4 印刷 SVG')};
$('film').onclick=()=>{download(E.proof(score),stem()+'-mirror.svg','image/svg+xml');tell('已导出可播放的镜中样片 SVG')};
$('new').onclick=()=>{
  if(!window.confirm('以六个空白帧开始新作品？当前草稿将被替换，请先保存需要保留的版本。'))return;
  score={format:'paper-eclipse/1',title:'新作品',fps:8,frames:Array.from({length:6},()=>[])};mirror=false;choose(0);record('已新建六帧空白作品');
};
$('open').onclick=()=>$('file').click();
$('file').onchange=async e=>{
  const file=e.target.files[0];if(!file)return;
  try{if(file.size>2e6)throw Error('文件大于 2 MB');
    const next=E.validate(JSON.parse(await file.text()));score=next;mirror=false;choose(0);record('已打开 '+score.title);
  }catch(err){tell('打开失败：'+err.message)}e.target.value='';
};
render();
