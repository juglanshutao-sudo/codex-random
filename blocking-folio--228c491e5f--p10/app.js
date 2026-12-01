'use strict';
const $=id=>document.getElementById(id);
const {stage,layout,printable,esc,fmt,code,color}=Drawing;
const storageKey='blocking-folio-draft-v1';
let book=structuredClone(SAMPLE),sceneNumber=0,time=0,hits=[],highlight=null,previous=null,playing=false,frame=0,drag=null;
let notice='样剧已打开 · 编辑会保存到本机。';
try{
  const saved=localStorage.getItem(storageKey);
  if(saved){book=Folio.validate(JSON.parse(saved));notice='已恢复本机草稿。'}
}catch{notice='本机草稿无法读取，已打开样剧。'}
const scene=()=>book.scenes[sceneNumber];
function say(msg){$('status').textContent=msg}
function stop(){playing=false;cancelAnimationFrame(frame);$('play').textContent='▶';$('play').setAttribute('aria-label','播放走位')}
function persist(msg){
  try{localStorage.setItem(storageKey,JSON.stringify(book));say(msg+' · 已存本机')}
  catch{say(msg+' · 本机存储不可用，请保存项目文件')}
}
function commit(edit,message,after){
  const next=structuredClone(book);
  edit(next.scenes[sceneNumber],next);
  Folio.validate(next);
  previous={book,sceneNumber,time};book=next;
  if(after)after();
  stop();highlight=null;
  time=Folio.clamp(time,0,Folio.duration(scene()));
  render();persist(message);
}
function badge(i){return '<span class="badge" style="background:'+color(i)+'">'+code(i)+'</span>'}
function draw(){
  $('board').innerHTML=stage(scene(),time,{hit:highlight,compact:matchMedia('(max-width:600px)').matches});$('clock').textContent=fmt(time)+' s';$('scrub').value=time;
}
function render(){
  const s=scene(),end=Folio.duration(s);
  hits=Folio.analyze(s);
  $('showName').textContent=book.title+'　 /　 排练提示本';
  $('sceneTitle').textContent=s.name;
  $('scenePicker').innerHTML=book.scenes.map((v,i)=>'<option value="'+i+'">第 '+String(i+1).padStart(2,'0')+' 场 · '+esc(v.name)+'</option>').join('');
  $('scenePicker').value=sceneNumber;
  $('stageDims').textContent=fmt(s.width)+' × '+fmt(s.depth)+' m';
  const rows=s.actors.flatMap((a,i)=>a.marks.map((m,j)=>({a,i,m,j}))).sort((a,b)=>a.m.t-b.m.t||a.i-b.i);
  let current=-1,html='';
  for(const {a,i,m,j} of rows){
    if(current!==m.t){html+='<div class="timehead">'+fmt(m.t)+' s</div>';current=m.t}
    html+='<button class="cue" data-i="'+i+'" data-j="'+j+'">'+badge(i)+'<b>'+esc(a.name)+'</b><span>'+esc(m.cue||'未写对白')+'</span></button>';
  }
  $('cueList').innerHTML=html||'<p class="blank">新增演员后记录第一条走位。</p>';
  $('cast').innerHTML=s.actors.map((a,i)=>'<button class="entry" data-i="'+i+'">'+badge(i)+'<span>'+esc(a.name)+'</span><small>'+a.marks.length+' 点　›</small></button>').join('');
  $('sets').innerHTML=s.sets.map((r,i)=>'<button class="entry" data-i="'+i+'"><b>▧</b><span>'+esc(r.name)+'</span><small>'+fmt(r.w)+' × '+fmt(r.h)+' m　›</small></button>').join('');
  $('addMark').disabled=!s.actors.length;$('scrub').max=end;$('scrub').disabled=end===0;$('play').disabled=end===0;$('total').textContent='/ '+fmt(end)+' s';$('undo').disabled=!previous;
  $('count').textContent=hits.length+' 处重叠';
  $('warnings').innerHTML=hits.map((h,i)=>{
    const names=s.actors[h.i].name+' × '+(h.type==='actor'?s.actors:s.sets)[h.j].name;
    return '<button class="warning" data-i="'+i+'"><b>'+esc(names)+'</b>　'+fmt(h.start)+'–'+fmt(h.end)+' s　↗<small>最近 '+fmt(h.time)+' s · 间距 '+fmt(h.dist)+' m · 身位阈值 '+fmt(h.radius)+' m · 坐标 ('+fmt(h.point.x)+', '+fmt(h.point.y)+')</small></button>';
  }).join('')||'<p class="clear">✓ 当前走位未检出重叠。</p>';
  draw();
}
function seek(t){stop();highlight=null;time=Folio.clamp(t,0,Folio.duration(scene()));draw()}
$('scrub').oninput=e=>seek(Number(e.target.value));
$('play').onclick=()=>{
  if(playing){stop();return}
  const end=Folio.duration(scene());if(time>=end)time=0;
  highlight=null;playing=true;$('play').textContent='Ⅱ';$('play').setAttribute('aria-label','暂停走位');
  const origin=performance.now()-time*1000;
  function tick(now){time=Math.min((now-origin)/1000,end);draw();if(time<end&&playing)frame=requestAnimationFrame(tick);else stop()}
  frame=requestAnimationFrame(tick);
};
$('warnings').onclick=e=>{
  const row=e.target.closest('button');if(!row)return;
  const h=hits[Number(row.dataset.i)];seek(h.time);highlight=h;draw();say('已定位至最近时刻 '+fmt(h.time)+' s。');
};
$('scenePicker').onchange=e=>{stop();sceneNumber=Number(e.target.value);time=0;highlight=null;render()};
$('undo').onclick=()=>{
  if(!previous)return;
  stop();({book,sceneNumber,time}=previous);previous=null;highlight=null;render();persist('已撤销');
};
function textInput(id,title,value,wide=true){
  return '<label class="'+(wide?'wide':'')+'">'+title+'<input id="'+id+'" maxlength="72" value="'+esc(value)+'" required></label>';
}
function numberInput(id,title,value){return '<label>'+title+'<input id="'+id+'" type="number" step="any" value="'+Number(value)+'" required></label>'}
function values(id){return $(id).value.trim()}
function number(id){return $(id).valueAsNumber}
function modal(title,fields,onApply,onRemove){
  stop();$('formTitle').textContent=title;$('fields').innerHTML=fields;$('error').textContent='';$('remove').hidden=!onRemove;
  $('form').onsubmit=e=>{e.preventDefault();try{onApply();$('dialog').close()}catch(err){$('error').textContent=err.message}};
  $('remove').onclick=()=>{try{onRemove();$('dialog').close()}catch(err){$('error').textContent=err.message}};
  $('dialog').showModal();
}
$('cancel').onclick=()=>$('dialog').close();
function editScene(isNew=false,fresh=false){
  const s=scene();modal(fresh?'新建空白项目':isNew?'新增场次':'场地设置',textInput('title','剧名',fresh?'新剧本':book.title)+textInput('name','场名',fresh?'第一场':isNew?'新场 '+(book.scenes.length+1):s.name)+numberInput('width','舞台宽 / m',s.width)+numberInput('depth','舞台深 / m',s.depth),()=>{
    const data={name:values('name'),width:number('width'),depth:number('depth')};
    commit((dst,copy)=>{copy.title=values('title');if(fresh)copy.scenes=[{...data,actors:[],sets:[]}];else if(isNew)copy.scenes.push({...data,actors:[],sets:[]});else Object.assign(dst,data)},'场地已更新',()=>{if(isNew){sceneNumber=book.scenes.length-1;time=0}});
  },!isNew&&book.scenes.length>1?()=>commit((dst,b)=>b.scenes.splice(sceneNumber,1),'场次已移除',()=>{sceneNumber=Math.min(sceneNumber,book.scenes.length-1);time=0}):null);
}
$('newProject').onclick=()=>editScene(true,true);$('sceneEdit').onclick=()=>editScene();$('newScene').onclick=()=>editScene(true);
function editActor(i){
  const s=scene(),existing=i!==undefined;
  const a=existing?s.actors[i]:{name:'演员 '+(s.actors.length+1),radius:0.35};
  modal(existing?'演员设置':'新增演员',textInput('name','角色名',a.name)+numberInput('radius','身位半径 / m',a.radius)+(existing?'':numberInput('firstTime','首次定点 / s',Math.round(time*100)/100)+numberInput('actorX','横坐标 X / m',s.width/2)+numberInput('actorY','纵坐标 Y / m',s.depth/2)),()=>{
    commit(dst=>{
      const changes={name:values('name'),radius:number('radius')};
      if(existing)Object.assign(dst.actors[i],changes);
      else dst.actors.push({...changes,marks:[{t:number('firstTime'),x:number('actorX'),y:number('actorY'),cue:''}]});
    },'演员已更新');
  },existing?()=>commit(dst=>dst.actors.splice(i,1),'演员已移除'):null);
}
$('addActor').onclick=()=>editActor();$('cast').onclick=e=>{const b=e.target.closest('button');if(b)editActor(Number(b.dataset.i))};
function editSet(i){
  const s=scene(),existing=i!==undefined;
  const r=existing?s.sets[i]:{name:'布景 '+(s.sets.length+1),x:0,y:0,w:1,h:1};
  modal(existing?'布景设置':'新增布景',textInput('name','布景名',r.name)+numberInput('setX','左后角 X / m',r.x)+numberInput('setY','左后角 Y / m',r.y)+numberInput('setW','宽度 / m',r.w)+numberInput('setH','深度 / m',r.h),()=>{
    const data={name:values('name'),x:number('setX'),y:number('setY'),w:number('setW'),h:number('setH')};
    commit(dst=>{if(existing)dst.sets[i]=data;else dst.sets.push(data)},'布景已更新');
  },existing?()=>commit(dst=>dst.sets.splice(i,1),'布景已移除'):null);
}
$('addSet').onclick=()=>editSet();$('sets').onclick=e=>{const b=e.target.closest('button');if(b)editSet(Number(b.dataset.i))};
function editMark(i=0,j){
  const s=scene(),existing=j!==undefined;
  const a=s.actors[i],k=existing?a.marks[j]:{t:Math.max(Math.ceil(time),a.marks.at(-1).t+1),...Folio.at(a,time),cue:''};
  const who=existing?'<div class="wide">'+badge(i)+'　'+esc(a.name)+'</div>':'<label class="wide">演员<select id="who">'+s.actors.map((a,n)=>'<option value="'+n+'">'+esc(a.name)+'</option>').join('')+'</select></label>';
  modal(existing?'编辑定点':'新增定点',who+numberInput('markTime','到位秒数 / s',k.t)+numberInput('markX','横坐标 X / m',k.x)+numberInput('markY','纵坐标 Y / m',k.y)+'<label class="wide">对白提示<textarea id="cue" rows="2" maxlength="240">'+esc(k.cue)+'</textarea></label>',()=>{
    const idx=existing?i:Number($('who').value);
    const mark={t:number('markTime'),x:number('markX'),y:number('markY'),cue:values('cue')};
    commit(dst=>{const arr=dst.actors[idx].marks;if(existing)arr[j]=mark;else arr.push(mark);arr.sort((a,b)=>a.t-b.t)},'定点已更新',()=>{time=mark.t});
  },existing&&a.marks.length>1?()=>commit(dst=>dst.actors[i].marks.splice(j,1),'定点已移除'):null);
  if(!existing)$('who').onchange=()=>{const target=s.actors[Number($('who').value)],p=Folio.at(target,time);$('markTime').value=Math.max(Math.ceil(time),target.marks.at(-1).t+1);$('markX').value=fmt(p.x);$('markY').value=fmt(p.y)};
}
$('addMark').onclick=()=>editMark();$('cueList').onclick=e=>{const b=e.target.closest('button');if(b){const i=Number(b.dataset.i),j=Number(b.dataset.j);seek(scene().actors[i].marks[j].t);editMark(i,j)}};
const board=$('board');
function coords(e){
  const svg=board.querySelector('svg'),point=new DOMPoint(e.clientX,e.clientY).matrixTransform(svg.getScreenCTM().inverse());
  const s=scene(),{ox,oy,unit}=layout(s);
  return {x:Math.round(100*Folio.clamp((point.x-ox)/unit,0,s.width))/100,y:Math.round(100*Folio.clamp((point.y-oy)/unit,0,s.depth))/100};
}
function moveMark(s,i,t,p){
  const a=s.actors[i],existing=a.marks.find(k=>k.t===t);
  if(existing)Object.assign(existing,p);else{a.marks.push({t,...p,cue:''});a.marks.sort((a,b)=>a.t-b.t)}
}
board.onpointerdown=e=>{
  const g=e.target.closest('[data-actor]');if(!g||e.button!==0)return;
  e.preventDefault();stop();const i=Number(g.dataset.actor);
  const p=Folio.at(scene().actors[i],time),pointer=coords(e);
  drag={i,dx:p.x-pointer.x,dy:p.y-pointer.y,t:Math.round(time*100)/100,startX:e.clientX,startY:e.clientY,id:e.pointerId,moved:false};
  board.setPointerCapture(e.pointerId);
};
function dragPosition(e,d){
  const p=coords(e),s=scene();
  return {x:Math.round(100*Folio.clamp(p.x+d.dx,0,s.width))/100,y:Math.round(100*Folio.clamp(p.y+d.dy,0,s.depth))/100};
}
board.onpointermove=e=>{
  if(!drag||e.pointerId!==drag.id)return;
  drag.moved ||= Math.hypot(e.clientX-drag.startX,e.clientY-drag.startY)>3;
  if(!drag.moved)return;
  const copy=structuredClone(scene());moveMark(copy,drag.i,drag.t,dragPosition(e,drag));
  board.innerHTML=stage(copy,drag.t,{compact:matchMedia('(max-width:600px)').matches});
};
board.onpointerup=e=>{
  if(!drag||e.pointerId!==drag.id)return;
  const {i,t,moved}=drag,p=dragPosition(e,drag);drag=null;
  if(!moved){editActor(i);return}
  try{commit(dst=>moveMark(dst,i,t,p),'已移动 '+scene().actors[i].name,()=>{time=t})}catch(err){draw();say(err.message)}
};
board.onpointercancel=()=>{drag=null;draw()};
function download(filename,data,type){
  const url=URL.createObjectURL(new Blob([data],{type})),link=document.createElement('a');
  link.href=url;link.download=filename;link.click();setTimeout(()=>URL.revokeObjectURL(url),30000);
}
$('save').onclick=()=>{download(book.title+'.json',JSON.stringify(book,null,2),'application/json');say('已导出可编辑项目文件。')};
$('export').onclick=()=>{download(book.title+'-走台图册.html',printable(book),'text/html;charset=utf-8');say('图册文件已生成，打开后可打印或另存为 PDF。')};
$('open').onclick=()=>$('file').click();
$('file').onchange=async e=>{
  const file=e.target.files[0];if(!file)return;
  try{
    if(file.size>4*1024*1024)throw Error('文件超过 4 MB');
    const data=Folio.validate(JSON.parse(await file.text()));
    previous={book,sceneNumber,time};book=data;sceneNumber=0;time=0;highlight=null;stop();render();persist('已打开 '+book.title);
  }catch(err){say('打开失败 · '+err.message)}
  e.target.value='';
};
render();say(notice);
