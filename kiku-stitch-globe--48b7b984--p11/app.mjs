import {example,surfaceLength,compile,validate,clamp,TAU,mm} from './model.mjs';
import {Globe} from './globe.mjs';
import {patternPDF} from './pdf.mjs';
const $=id=>document.getElementById(id),key='temari-studio:p11:v1',globe=new Globe($('globe'));
let d=example(),errorOnLoad='';
try {const stored=localStorage.getItem(key);if(stored)d=validate(JSON.parse(stored));}catch(e){errorOnLoad='本地工程无法读取，已显示示例。'+e.message;}
let seg=compile(d),step=seg.length,selected=0,group=d.rows[0].group,editing=false,grid=true,timer=null,gesture=null;
const undo=[],redo=[];
const equal=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
function status(message,bad=false){$('status').textContent=message;$('status').dataset.error=String(bad);}
function persist(){
  try{localStorage.setItem(key,JSON.stringify(d));status('已自动保存在此浏览器');}catch{status('浏览器无法保存，请下载工程备份',true);}
}
function push(prior){
  undo.push(prior);if(undo.length>60)undo.shift();redo.length=0;persist();
}
function halt(){if(timer!==null){clearInterval(timer);timer=null;}$('play').textContent='播放';}
function snapshot(){
  return {design:d,index:selected,group};
}
function selectRow(index,activeGroup=group){
  selected=index<0?d.rows.findIndex(row=>row.group===activeGroup):clamp(index,0,d.rows.length-1);
  group=selected<0?activeGroup:d.rows[selected].group;
}
function setDesign(next,index=selected,activeGroup=group,full=false){
  validate(next);const wasFull=step===seg.length;
  d=next;seg=compile(d);selectRow(index,activeGroup);
  step=full||wasFull?seg.length:Math.min(step,seg.length);
}
function modify(fn,index=selected){
  const next=structuredClone(d);
  try{fn(next);validate(next);if(equal(next,d)){render();return;}const prior=snapshot();setDesign(next,index);push(prior);}catch(e){status(e.message,true);}
  halt();render();
}
function history(from,to){
  if(!from.length)return;
  halt();to.push(snapshot());const prior=from.pop();setDesign(prior.design,prior.index,prior.group);persist();render();
}
function draw(){globe.draw(d,seg,step,{group,edit:editing,grid});}
function pressed(id,state){$(id).setAttribute('aria-pressed',String(state));}
function displayStep() {
  $('step').max=seg.length;$('step').value=step;$('stepOut').textContent=step+' / '+seg.length;
  $('prev').disabled=step===0;$('next').disabled=step===seg.length;
  const s=seg[Math.max(0,step-1)];
  $('stepText').textContent=step?'正在预览 · 第 '+(s.row+1)+' 圈 · '+s.group+' 组　M'+s.a.line+' → M'+s.b.line+'　'+(s.j%2?(s.level?'内折，绕住前圈':'内折，固定首圈'):'外尖，小针固定')+(step===seg.length?'　·　全图完成':'　·　白点为当前针尖'):'正在预览 · 尚未落针，从 M'+s.a.line+' 的近极点出针';
}
function render(){
  $('nameDisplay').textContent=d.name;$('circ').value=d.circumference;$('thread').value=d.thread;
  $('start').value=d.start;const a=d.anchors[group],q=d.circumference/4;
  $('near').value=mm(100*a.near);$('far').value=mm(100*(1-a.far));$('nearOut').textContent=mm(a.near*q)+' mm';$('farOut').textContent=mm((1-a.far)*q)+' mm';
  pressed('a',group==='A');pressed('b',group==='B');pressed('rotate',!editing);pressed('edit',editing);pressed('grid',grid);
  $('hint').textContent=editing?'拖动内、外针位 · 经线吸附':'拖动旋转 · 方向键微调';
  const tight=seg.some(x=>x.j===0&&x.level>0&&d.rows[x.row].gap*q<d.thread);
  $('crowd').textContent=tight?'圈距小于线径，交叉处可能拥挤。':'极至赤道 '+mm(q)+' mm　／　赤道线距 '+mm(q/2)+' mm';
  $('crowd').classList.toggle('warn',tight);$('undo').disabled=!undo.length;$('redo').disabled=!redo.length;
  const fragment=document.createDocumentFragment();d.rows.forEach((row,i)=>{
    const b=document.createElement('button');b.className='bobbin';b.style.setProperty('--yarn',row.color);
    b.textContent=row.group+' '+String(i+1).padStart(2,'0');b.setAttribute('aria-pressed',String(selected===i));b.setAttribute('aria-label','第 '+(i+1)+' 圈，'+row.group+' 组');
    b.onclick=()=>{selectRow(i);render();$('rows').children[i].focus({preventScroll:true});};fragment.append(b);
  });$('rows').replaceChildren(fragment);
  const row=d.rows[selected];
  $('rowLabel').textContent=row?'正在编辑 · 第 '+(selected+1)+' 圈 · '+group+' 组':group+' 组尚无绣圈';
  $('length').textContent=row?'本圈球面线长 '+mm(surfaceLength(seg.slice(selected*8,selected*8+8),d.circumference))+' mm（另留固定线头）':'可先定位，再加一圈。';
  $('color').disabled=!row;$('color').value=row?.color??'#888888';
  $('gap').value=row?mm(q*row.gap):'';$('gap').min=mm(q*.004);$('gap').max=mm(q*.1);
  const first=!row||!d.rows.slice(0,selected).some(r=>r.group===group);
  $('gap').disabled=first;$('gapLabel').title=first?'每组首圈由定位点决定':'至同组前一圈的距离';
  $('up').disabled=selected<=0;$('down').disabled=!row||selected===d.rows.length-1;
  $('add').disabled=d.rows.length>=32;$('remove').disabled=!row||d.rows.length<=1;
  displayStep();draw();
}
for(let i=1;i<=8;i++)$('start').add(new Option('M'+i,i));
function setGroup(g){selectRow(-1,g);render();}
$('a').onclick=()=>setGroup('A');$('b').onclick=()=>setGroup('B');
$('edit').onclick=()=>{editing=true;globe.tilt=0;render();};$('rotate').onclick=()=>{editing=false;render();};
$('grid').onclick=()=>{grid=!grid;render();};$('pole').onclick=()=>{globe.tilt=0;globe.yaw=-Math.PI/2;draw();};$('side').onclick=()=>{globe.tilt=Math.PI/2;draw();};
for(const [id,prop] of [['circ','circumference'],['thread','thread'],['start','start']])$(id).onchange=()=>modify(next=>{next[prop]=Number($(id).value);});
for(const id of ['near','far'])$(id).onchange=()=>modify(next=>{const f=Number($(id).value)/100;next.anchors[group][id]=id==='near'?f:1-f;});
$('color').onchange=()=>modify(n=>{n.rows[selected].color=$('color').value;});
$('gap').onchange=()=>modify(n=>{n.rows[selected].gap=Number($('gap').value)/(d.circumference/4);});
for(const [id,delta] of [['up',-1],['down',1]])$(id).onclick=()=>modify(n=>{
  const i=selected+delta;[n.rows[selected],n.rows[i]]=[n.rows[i],n.rows[selected]];
},selected+delta);
$('add').onclick=()=>{
  const insert=selected<0?d.rows.length:selected+1;
  modify(n=>{
    const row=selected<0?{group,color:group==='A'?'#d87944':'#a9b39a',gap:.038}:{...n.rows[selected]};
    n.rows.splice(insert,0,row);
  },insert);
};
$('remove').onclick=()=>modify(n=>{n.rows.splice(selected,1);});
$('undo').onclick=()=>history(undo,redo);$('redo').onclick=()=>history(redo,undo);
function go(k,stop=true){if(stop)halt();step=clamp(k,0,seg.length);displayStep();draw();}
$('prev').onclick=()=>go(step-1);$('next').onclick=()=>go(step+1);$('step').oninput=()=>go(Number($('step').value));
$('play').onclick=()=>{if(timer!==null){halt();return;}if(step===seg.length)go(0);$('play').textContent='暂停';timer=setInterval(()=>{go(step+1,false);if(step===seg.length)halt();},190);};
const canvas=$('globe');
const pos=e=>{const rect=canvas.getBoundingClientRect();return {x:e.clientX-rect.left,y:e.clientY-rect.top};};
canvas.onpointerdown=e=>{
  if(gesture||e.button!==0)return;const p=pos(e);
  const handle=editing&&globe.handles.find(h=>Math.hypot(h.x-p.x,h.y-p.y)<22);
  if(editing&&!handle){status('请拖动标有「内」或「外」的针位，亦可使用右侧滑轨');return;}
  halt();gesture={...p,id:e.pointerId,handle,prior:d,yaw:globe.yaw,tilt:globe.tilt};canvas.setPointerCapture(e.pointerId);
};
canvas.onpointermove=e=>{
  if(gesture?.id!==e.pointerId)return;const p=pos(e),g=gesture;
  if(g.handle){
    const f=globe.closest(g.handle,p.x,p.y);if(f===null)return;
    const next=structuredClone(g.prior);next.anchors[group][g.handle.name]=f;
    try{setDesign(next);render();}catch(err){status(err.message,true);}
  }else{globe.yaw=g.yaw-(p.x-g.x)/globe.layout.r;globe.tilt=clamp(g.tilt+(p.y-g.y)/globe.layout.r,0,Math.PI);draw();}
};
function finish(e,cancel=false){
  if(gesture?.id!==e.pointerId)return;
  const prior=gesture.prior;
  if(gesture.handle&&!equal(d,prior)){if(cancel)setDesign(prior);else push({design:prior,index:selected,group});}
  gesture=null;render();
}
canvas.onpointerup=e=>finish(e);canvas.onpointercancel=e=>finish(e,true);
canvas.onkeydown=e=>{
  const dirs={ArrowLeft:[-.1,0],ArrowRight:[.1,0],ArrowUp:[0,-.1],ArrowDown:[0,.1]};
  if(!dirs[e.key])return;e.preventDefault();globe.yaw+=dirs[e.key][0];globe.tilt=clamp(globe.tilt+dirs[e.key][1],0,Math.PI);draw();
};
document.addEventListener('keydown',e=>{
  if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='z'&&!['INPUT','SELECT'].includes(e.target.tagName)){
    e.preventDefault();if(e.shiftKey)history(redo,undo);else history(undo,redo);
  }
});
function download(data,name,type){
  const url=URL.createObjectURL(new Blob([data],{type})),a=document.createElement('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),15000);
}
const fileName=()=>d.name.replace(/[\\/:*?"<>|]/g,'_');
$('save').onclick=()=>{download(JSON.stringify(d,null,2),fileName()+'.kiku.json','application/json');status('已导出工程 JSON');};
$('pdf').onclick=()=>{download(patternPDF(d),fileName()+'-针路卡.pdf','application/pdf');status('已导出 A4 针路卡 · 请以 100% 实际大小打印');};
$('open').onclick=()=>$('file').click();$('file').onchange=async()=>{
  const file=$('file').files[0];$('file').value='';if(!file)return;
  try{if(file.size>150000)throw Error('文件上限为 150 KB');const n=validate(JSON.parse(await file.text()));
    const old=snapshot();halt();setDesign(n,0,n.rows[0].group,true);push(old);render();status('已打开工程「'+d.name+'」');
  }catch(e){status('打开失败 · '+e.message,true);}
};
$('rename').onclick=()=>{$('newName').value=d.name;$('naming').showModal();$('newName').select();};
$('naming').onclose=()=>{if($('naming').returnValue==='ok')modify(n=>{n.name=$('newName').value.trim();});};
new ResizeObserver(draw).observe(canvas);render();if(errorOnLoad)status(errorOnLoad,true);
