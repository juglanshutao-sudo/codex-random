import {sample,validate,view,cut,clone,uid,clamp,projectionText,sideText,esc,gaze,neutralBridge} from './model.mjs';
import {frame,stage} from './drawing.mjs';
import {asPaper,readProject} from './paper.mjs';
const $=id=>document.getElementById(id), key='axis-cutboard.v1';
let doc=sample(),pos=0,active='c',timer=null,drag=null,notice=null;
let storeText='本机自动保存';
try{
  const cached=localStorage.getItem(key);
  if(cached)doc=validate(JSON.parse(cached));
}catch{storeText='本机缓存不可用，请保存工程';}
const shot=()=>doc.shots[pos],pad=n=>String(n).padStart(2,'0');
function msg(t){$('message').textContent=t;clearTimeout(notice);notice=setTimeout(()=>$('message').textContent='',4100);}
function persist(){
  try{localStorage.setItem(key,JSON.stringify(doc));storeText='已保存到本机';}
  catch{storeText='本机存储不可用，请保存工程';}
  $('storage').textContent=storeText;
}
function drawViews(){
  const s=shot(),w=cut(doc.shots[pos-1],s);
  $('stage').innerHTML=stage(s,active);$('frame').innerHTML=frame(s,{hud:true,index:pos+1});
  $('take').textContent='CAM '+pad(pos+1)+' / 16:9';
  $('cutPair').textContent=pos?'剪接 '+pad(pos)+' → '+pad(pos+1):'空间关系 / '+pad(1);
  $('cutTitle').textContent=w.title;$('detail').textContent=w.detail;
  const before=w.old?sideText(w.old)+' '+projectionText(w.old)+' → ':'';
  $('order').textContent=before+sideText(w.v)+' '+projectionText(w.v);
  $('compare').hidden=pos===0;
  $('comparePair').textContent=pos?pad(pos)+' / '+pad(pos+1):'';
  if($('compare').open&&pos)drawPair();
  $('bridge').disabled=doc.shots.length>=120;
  document.querySelector('.witness').dataset.code=w.code;
  for(const b of document.querySelectorAll('[data-select]'))b.setAttribute('aria-pressed',String(b.dataset.select===active));
}
function drawPair(){
  if(!pos)return;
  $('pairFrames').innerHTML=[pos-1,pos].map((i,j)=>{
    const s=doc.shots[i],v=view(s);
    const position=`C (${(s.c.x/10).toFixed(2)}, ${(s.c.y/10).toFixed(2)}) m`;
    const eyes=['a','b'].map(k=>k.toUpperCase()+' '+gaze(s,v,k).label).join(' · ');
    return `<figure><figcaption>${j?'切入':'切出'} ${pad(i+1)}　${esc(s.title)}</figcaption>${frame(s)}<div><b>${sideText(v)} · ${s.lens} mm</b><span>${position}</span></div><p>${esc(projectionText(v))}</p><p>视线　${eyes}</p></figure>`;
  }).join('');
}
$('compare').ontoggle=()=>{if($('compare').open)drawPair();};
$('bridge').onclick=()=>{
  if(!pos||doc.shots.length>=120)return;
  try{
    const bridge=neutralBridge(shot());
    doc.shots.splice(pos,0,bridge);
    saveDraw();
    msg('已插入 2 秒轴上镜。选择下一镜可检查空间重建。');
  }catch(e){msg(e.message);}
};
function tile(s,i){
  return `<button class="shot" data-shot="${i}" aria-current="${i===pos}" aria-label="选择镜头 ${i+1} ${esc(s.title)}"><span class="thumb">${frame(s)}</span><span class="strip-meta"><span>${pad(i+1)}</span><span>${s.seconds}s</span></span><strong>${esc(s.title)||'未命名镜头'}</strong></button>`;
}
function changeThumb(){const el=$('strip').children[pos];if(el)el.outerHTML=tile(shot(),pos);}
function draw(){
  const s=shot();drawViews();
  $('sceneTitle').textContent=doc.title||'未命名场景';
  $('summary').textContent=doc.shots.length+' 镜　/　'+doc.shots.reduce((n,s)=>n+s.seconds,0)+' 秒';
  $('storage').textContent=storeText;$('strip').innerHTML=doc.shots.map(tile).join('');
  $('aim').value=s.aim;$('lens').value=s.lens;$('focal').textContent=s.lens+' mm';
  $('reset').checked=s.reset;$('reset').disabled=pos===0;
  $('shotTitle').value=s.title;$('seconds').value=s.seconds;$('note').value=s.note;
  $('shotnum').textContent='SHOT '+pad(pos+1);$('earlier').disabled=pos===0;$('later').disabled=pos===doc.shots.length-1;
  $('remove').disabled=doc.shots.length===1;$('duplicate').disabled=doc.shots.length>=120;
  $('play').textContent=timer===null?'▶ 播放预演':'■ 停止预演';
}
function stop(){if(timer!==null)clearTimeout(timer);timer=null;$('play').textContent='▶ 播放预演';}
function select(i){stop();pos=i;draw();}
function reveal(){
  const strip=$('strip'),item=strip.children[pos],box=strip.getBoundingClientRect(),b=item.getBoundingClientRect();
  if(b.left<box.left||b.right>box.right)strip.scrollLeft+=b.left-box.left;
}
function saveDraw(){stop();persist();draw();reveal();}
$('play').onclick=()=>{
  if(timer!==null){stop();return;}
  pos=0;
  function tick(){
    timer=setTimeout(()=>{if(pos===doc.shots.length-1){stop();msg('预演结束');return;}pos++;tick();},shot().seconds*1000);
    draw();reveal();
  }
  tick();
};
$('strip').onclick=e=>{const t=e.target.closest('[data-shot]');if(t)select(Number(t.dataset.shot));};
for(const el of document.querySelectorAll('[data-select]'))el.onclick=()=>{stop();active=el.dataset.select;drawViews();};
function locate(e){
  const svg=$('stage'),pt=new DOMPoint(e.clientX,e.clientY).matrixTransform(svg.getScreenCTM().inverse());
  return {x:clamp(Math.round((pt.x-26)*2)/10,0,100),y:clamp(Math.round((pt.y-15)*2)/10,0,64)};
}
function movePoint(point){shot()[active]=point;drawViews();changeThumb();}
const board=$('stage');
board.onpointerdown=e=>{
  if(drag!==null||e.button!==0)return;stop();
  const t=e.target.closest('[data-point]');if(t)active=t.dataset.point;
  drag=e.pointerId;board.setPointerCapture(drag);
  if(t)drawViews();else movePoint(locate(e));
  board.focus({preventScroll:true});
};
board.onpointermove=e=>{if(drag===e.pointerId)movePoint(locate(e));};
board.onpointerup=board.onpointercancel=e=>{if(drag===e.pointerId){drag=null;persist();}};
board.onkeydown=e=>{
  const d={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
  if(!d)return;e.preventDefault();stop();const p=shot()[active],step=e.shiftKey?5:1;
  movePoint({x:clamp(p.x+d[0]*step,0,100),y:clamp(p.y+d[1]*step,0,64)});persist();
};
$('lens').oninput=()=>{stop();shot().lens=Number($('lens').value);$('focal').textContent=shot().lens+' mm';drawViews();changeThumb();persist();};
$('aim').onchange=()=>{shot().aim=$('aim').value;saveDraw();};
$('reset').onchange=()=>{shot().reset=$('reset').checked;saveDraw();};
for(const [id,prop] of [['shotTitle','title'],['note','note']]){
  $(id).oninput=()=>{stop();shot()[prop]=$(id).value;changeThumb();if($('compare').open)drawPair();persist();};
}
$('seconds').onchange=()=>{
  const n=$('seconds').valueAsNumber;if(!Number.isInteger(n)||n<1||n>60){$('seconds').value=shot().seconds;msg('每镜时长为 1 至 60 整秒');return;}
  shot().seconds=n;saveDraw();
};
$('duplicate').onclick=()=>{
  if(doc.shots.length>=120)return;const s=clone(shot());s.id=uid();s.title=(s.title.slice(0,76)+' 副本').trim();s.reset=false;
  doc.shots.splice(++pos,0,s);saveDraw();
};
for(const [id,d] of [['earlier',-1],['later',1]])$(id).onclick=()=>{
  const next=pos+d;if(next<0||next>=doc.shots.length)return;
  [doc.shots[next],doc.shots[pos]]=[doc.shots[pos],doc.shots[next]];pos=next;saveDraw();
};
$('remove').onclick=()=>{if(doc.shots.length<=1)return;doc.shots.splice(pos,1);pos=Math.min(pos,doc.shots.length-1);saveDraw();};
$('rename').onclick=()=>{stop();$('renameInput').value=doc.title;$('dialog').showModal();$('renameInput').select();};
$('dialog').onclose=()=>{if($('dialog').returnValue==='ok'){doc.title=$('renameInput').value.trim()||'未命名场景';saveDraw();}};
function download(content,suffix,type){
  const blob=new Blob([content],{type}),u=URL.createObjectURL(blob),a=document.createElement('a');
  a.href=u;a.download=(doc.title||'双人戏').replace(/[\\/:*?"<>|]/g,'_')+suffix;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),2000);
}
$('save').onclick=()=>{download(JSON.stringify(doc,null,2),'.axis.json','application/json');msg('已生成可编辑工程');};
$('export').onclick=()=>{download(asPaper(doc),'.storyboard.html','text/html;charset=utf-8');msg('分镜纸已生成，可打印或重新打开编辑');};
$('open').onclick=()=>{stop();$('file').click();};
$('file').onchange=async()=>{
  const f=$('file').files?.[0];if(!f)return;
  try{if(f.size>16*1024*1024)throw Error('文件超过 16 MB。');const x=readProject(await f.text());doc=x;pos=0;saveDraw();msg('已打开「'+doc.title+'」');}
  catch(e){msg(e instanceof SyntaxError?'文件内容无法解析，当前工程已保留。':e.message);}
  $('file').value='';
};
draw();
