'use strict';
const $=id=>document.getElementById(id);
const {stage,layout,printable,esc,fmt,code,color}=Drawing;
const storageKey='blocking-folio-draft-v1';
let book=structuredClone(SAMPLE),sceneNumber=0,time=0,hits=[],highlight=null,previous=null,playing=false,frame=0,drag=null;
let notice='样剧已打开 · 编辑会保存到本机。';
let draftDB=null,draftVersion=0,openedFile=0,baseRevision=null;
let saveQueue=Promise.resolve(),conflict=false,unsaved=false;
function guardClose(e){e.preventDefault();e.returnValue=''}
function setUnsaved(value){
  if(unsaved===value)return;
  unsaved=value;
  if(value)window.addEventListener('beforeunload',guardClose);
  else window.removeEventListener('beforeunload',guardClose);
}
function lockEditor(value){
  document.querySelector('main').inert=value;
  document.querySelector('header').inert=value;
}
async function restore(){
  lockEditor(true);
  try{
    draftDB=await Archive.openDraftStore();
    const head=await Archive.loadDraft(draftDB);
    baseRevision=head.revision;
    if(head.book){book=head.book;notice='已恢复本机草稿。'}
  }catch{
    draftDB=null;
    notice='本机草稿无法读取，请使用项目文件。';
    try{
      const old=localStorage.getItem(storageKey);
      if(old){book=Folio.validate(JSON.parse(old));notice='已恢复旧草稿；请保存项目文件。'}
    }catch{}
  }finally{
    lockEditor(false);
    render();say(notice);
  }
}
const scene=()=>book.scenes[sceneNumber];
const normalOpen=$('open').textContent,normalSave=$('save').textContent;
function setConflict(value){
  conflict=value;
  $('open').textContent=value?'取回已存稿':normalOpen;
  $('save').textContent=value?'导出本页副本':normalSave;
}
function say(msg){
  $('status').textContent=conflict?msg+'。关闭本页前可导出副本，或取回已存稿。':msg;
}
function stop(){playing=false;cancelAnimationFrame(frame);$('play').textContent='▶';$('play').setAttribute('aria-label','播放走位')}
function persist(msg){
  const version=++draftVersion,snapshot=book;
  setUnsaved(true);
  if(conflict){say(msg+' · 仅保留在本页，可导出副本');return}
  say(msg+' · 正在保存草稿…');
  // Each write compares against the last durable version this tab observed,
  // including the preceding write from this queue. Later snapshots supersede queued work.
  saveQueue=saveQueue.then(async()=>{
    if(conflict||version!==draftVersion)return;
    if(!draftDB)throw Error('本机存储不可用');
    const result=await Archive.saveDraft(draftDB,baseRevision,snapshot);
    if(result.conflict){
      setConflict(true);
      say('草稿冲突 · 本页修改尚未写入本机草稿');
      return;
    }
    baseRevision=result.revision;
    if(version===draftVersion){setUnsaved(false);say(msg+' · 已存本机')}
  }).catch(()=>{
    if(version===draftVersion)say(msg+' · 本机草稿未更新，请保存项目文件');
  });
}
function exportLocal(){
  download(book.title+(conflict?'－本页副本':'')+'.json',Archive.encode(book),'application/json');
  // A download request cannot certify delivery to disk. Keep the conflict visible.
  say(conflict?'已请求导出本页副本 · 本机仍保留已确认稿':'已导出可编辑项目文件。');
}
async function recoverDraft(){
  if(!window.confirm('将下载本页副本，然后载入本机已确认的草稿。继续吗？'))return;
  lockEditor(true);++openedFile;
  try{
    exportLocal();
    await saveQueue;
    const head=await Archive.loadDraft(draftDB);
    if(!head.book)throw Error('找不到已确认草稿');
    previous={book,sceneNumber,time,localConflict:true};
    stop();book=head.book;baseRevision=head.revision;sceneNumber=0;time=0;
    highlight=null;setConflict(false);
    setUnsaved(false);render();say('已请求导出本页副本，并载入已确认的本机草稿。');
  }catch(err){say('载入失败 · '+err.message+'。本页编辑仍可导出。')}
  finally{lockEditor(false)}
}
function commit(edit,message,after){
  const next=structuredClone(book);
  edit(next.scenes[sceneNumber],next);
  Folio.validate(next);
  Archive.encode(next);
  previous={book,sceneNumber,time};book=next;
  if(after)after();
  stop();highlight=null;
  time=Folio.clamp(time,0,Folio.duration(scene()));
  render();persist(message);
}
function badge(i){return '<span class="badge" style="background:'+color(i)+'">'+code(i)+'</span>'}
function draw(){
  $('pickAt').hidden=!highlight;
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
  stop();
  if(previous.localConflict)setConflict(true);
  ({book,sceneNumber,time}=previous);previous=null;highlight=null;render();persist('已撤销');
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
function editMark(i=0,j,lockedTime){
  const s=scene(),existing=j!==undefined;
  const a=s.actors[i],fixed=lockedTime!==undefined;
  const k=existing?a.marks[j]:{t:fixed?lockedTime:Math.max(Math.ceil(time),a.marks.at(-1).t+1),...Folio.at(a,time),cue:''};
  const who=existing||fixed?'<div class="wide">'+badge(i)+'　'+esc(a.name)+'</div>':'<label class="wide">演员<select id="who">'+s.actors.map((a,n)=>'<option value="'+n+'">'+esc(a.name)+'</option>').join('')+'</select></label>';
  modal(existing?'编辑定点':'新增定点',who+numberInput('markTime','到位秒数 / s',k.t)+numberInput('markX','横坐标 X / m',k.x)+numberInput('markY','纵坐标 Y / m',k.y)+'<label class="wide">对白提示<textarea id="cue" rows="2" maxlength="240">'+esc(k.cue)+'</textarea></label>',()=>{
    const idx=existing||fixed?i:Number($('who').value);
    const mark={t:number('markTime'),x:number('markX'),y:number('markY'),cue:values('cue')};
    commit(dst=>{const arr=dst.actors[idx].marks;if(existing)arr[j]=mark;else arr.push(mark);arr.sort((a,b)=>a.t-b.t)},'定点已更新',()=>{time=mark.t});
  },existing&&a.marks.length>1?()=>commit(dst=>dst.actors[i].marks.splice(j,1),'定点已移除'):null);
  if(!existing&&!fixed)$('who').onchange=()=>{const target=s.actors[Number($('who').value)],p=Folio.at(target,time);$('markTime').value=Math.max(Math.ceil(time),target.marks.at(-1).t+1);$('markX').value=fmt(p.x);$('markY').value=fmt(p.y)};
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
function choosePerformer(indices){
  stop();
  $('pickTime').textContent=fmt(time)+' s · 选择要编辑的演员定点';
  $('choices').innerHTML=indices.map(i=>{
    const a=scene().actors[i],p=Folio.at(a,time);
    return '<button class="choose" data-i="'+i+'">'+badge(i)+'<b>'+esc(a.name)+'</b><span>'+fmt(p.x)+', '+fmt(p.y)+' m</span></button>';
  }).join('');
  $('pickDialog').showModal();
}
$('closePick').onclick=()=>$('pickDialog').close();
$('choices').onclick=e=>{
  const choice=e.target.closest('button');if(!choice)return;
  const i=Number(choice.dataset.i),a=scene().actors[i];
  const exact=a.marks.find(k=>k.t===time);
  const t=exact?time:Math.round(time*100)/100;
  const j=a.marks.findIndex(k=>k.t===t);
  $('pickDialog').close();editMark(i,j>=0?j:undefined,t);
};
function screenPosition(actor){
  const p=Folio.at(actor,time),{ox,oy,unit}=layout(scene());
  return new DOMPoint(ox+unit*p.x,oy+unit*p.y).matrixTransform(board.querySelector('svg').getScreenCTM());
}
function nearActors(x,y,radius){
  const result=[];
  scene().actors.forEach((actor,i)=>{
    const p=screenPosition(actor);
    if(Math.hypot(x-p.x,y-p.y)<=radius)result.push(i);
  });
  return result;
}
$('pickAt').onclick=()=>{
  if(!highlight)return;
  const p=screenPosition(scene().actors[highlight.i]);
  const nearby=nearActors(p.x,p.y,26);
  if(highlight.type==='actor'&&!nearby.includes(highlight.j))nearby.push(highlight.j);
  choosePerformer(nearby);
};
// The gesture has one activation owner. Open a dialog only from the board's
// completed click, after touchend and the browser's click target selection.
let tapAction=null;
board.onpointerdown=e=>{
  if(!e.isPrimary||e.button!==0)return;
  tapAction=null;
  const g=e.target.closest('[data-actor]');
  const candidates=nearActors(e.clientX,e.clientY,e.pointerType==='touch'?26:8);
  const i=g?Number(g.dataset.actor):null;
  if(i!==null&&!candidates.includes(i))candidates.push(i);
  if(i===null&&candidates.length<2)return;
  stop();
  const pointer=coords(e),p=i===null?pointer:Folio.at(scene().actors[i],time);
  drag={i,candidates,canMove:i!==null&&(e.pointerType!=='touch'||candidates.length<2),dx:p.x-pointer.x,dy:p.y-pointer.y,t:Math.round(time*100)/100,startX:e.clientX,startY:e.clientY,id:e.pointerId,moved:false};
  board.setPointerCapture(e.pointerId);
};
board.onclick=()=>{
  const action=tapAction;tapAction=null;
  if(!action)return;
  if(action.candidates.length>1)choosePerformer(action.candidates);
  else if(action.i!==null)editActor(action.i);
};
function dragPosition(e,d){
  const p=coords(e),s=scene();
  return {x:Math.round(100*Folio.clamp(p.x+d.dx,0,s.width))/100,y:Math.round(100*Folio.clamp(p.y+d.dy,0,s.depth))/100};
}
board.onpointermove=e=>{
  if(!drag||e.pointerId!==drag.id)return;
  drag.moved ||= Math.hypot(e.clientX-drag.startX,e.clientY-drag.startY)>3;
  if(!drag.moved||!drag.canMove)return;
  const copy=structuredClone(scene());moveMark(copy,drag.i,drag.t,dragPosition(e,drag));
  board.innerHTML=stage(copy,drag.t,{compact:matchMedia('(max-width:600px)').matches});
};
board.onpointerup=e=>{
  if(!drag||e.pointerId!==drag.id)return;
  const action=drag;drag=null;
  if(!action.moved){tapAction=action;return}
  if(!action.canMove)return;
  const {i,t}=action,p=dragPosition(e,action);
  try{commit(dst=>moveMark(dst,i,t,p),'已移动 '+scene().actors[i].name,()=>{time=t})}catch(err){draw();say(err.message)}
};
board.onpointercancel=()=>{drag=null;tapAction=null;draw()};
function download(filename,data,type){
  const url=URL.createObjectURL(new Blob([data],{type})),link=document.createElement('a');
  link.href=url;link.download=filename;link.hidden=true;document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);
}
$('save').onclick=exportLocal;
$('export').onclick=()=>{download(book.title+'-走台图册.html',printable(book),'text/html;charset=utf-8');say('图册文件已生成，打开后可打印或另存为 PDF。')};
$('open').onclick=()=>{if(conflict)recoverDraft();else $('file').click()};
$('file').onchange=async e=>{
  const file=e.target.files[0];if(!file)return;
  const sequence=++openedFile;
  try{
    const data=await Archive.read(file);
    if(sequence!==openedFile)return;
    previous={book,sceneNumber,time};book=data;sceneNumber=0;time=0;highlight=null;stop();render();persist('已打开 '+book.title);
  }catch(err){if(sequence===openedFile)say('打开失败 · '+err.message)}
  if(sequence===openedFile)e.target.value='';
};
restore();
