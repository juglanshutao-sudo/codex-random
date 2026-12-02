import {levels, pools, ordinals} from './levels.mjs';
import {amount, shortest, trace, sum, status} from './engine.mjs';
import {drawGarden} from './garden.mjs';

const $ = id => document.getElementById(id);
const bestLength = levels.map(l => shortest(l).length);
const key = 'lockgarden-8fd9-p15-v1';
const empty = () => ({index:0,mode:'normal',runs:{},records:{}});
const runId = () => data.index+'-'+data.mode;
const level = () => levels[data.index];
const budgetFor = (i,mode) => bestLength[i]+(mode==='exact'?0:levels[i].slack);
const budget = () => budgetFor(data.index,data.mode);
let canSave=true;
function load() {
  const clean=empty();
  try{
    const saved=JSON.parse(localStorage.getItem(key));
    if(!saved || typeof saved!=='object')return clean;
    if(Number.isInteger(saved.index) && levels[saved.index])clean.index=saved.index;
    if(saved.mode==='exact')clean.mode='exact';
    levels.forEach((l,i)=>['normal','exact'].forEach(mode=>{
      const id=i+'-'+mode, limit=budgetFor(i,mode);
      for(const field of ['runs','records']){
        const raw=saved[field]?.[id];
        if(!Array.isArray(raw)) continue;
        const moves=raw.slice(0,limit);
        const frames=trace(l,moves);
        if(frames.length!==moves.length+1)continue;
        if(field==='records' && status(l,frames.at(-1),moves.length,limit)!=='won')continue;
        clean[field][id]=moves;
      }
    }));
  }catch(e){if(e.name!=='SyntaxError')canSave=false;}
  return clean;
}
let data=load(), message='', marked=null, highlight=[], rewind=null;
const moves = () => data.runs[runId()]??[];
const now = () => trace(level(),moves()).at(-1);
const outcome = () => status(level(),now(),moves().length,budget());
function persist() {
  try {localStorage.setItem(key,JSON.stringify(data));canSave=true;}catch{canSave=false;}
}
function clearNotice(){message='';marked=null;highlight=[];}
function focusId(){const el=document.activeElement;return el?.dataset.gate!==undefined?'gate'+el.dataset.gate:el?.id;}
function render() {
  const focused=focusId(), L=level(), used=moves().length, result=outcome();
  const frame=rewind?rewind.frames[rewind.at]:now(), visible=rewind?rewind.at:used;
  $('chapter').textContent='第'+ordinals[data.index]+'庭  /  '+L.lesson;
  $('name').textContent=L.name;
  for(const m of ['normal','exact'])$(m).setAttribute('aria-pressed',String(m===data.mode));
  $('total').textContent='庭中共 '+sum(L.start)+' 格水';
  $('modelCaption').textContent='庭园水位图 · '+L.cap.length+' 池';
  $('garden').innerHTML=drawGarden(L,frame,highlight);
  $('garden').setAttribute('aria-label',pools.slice(0,frame.length).map((n,i)=>n+'现有'+frame[i]+'格，目标'+L.goal[i]+'格').join('。'));
  $('gauges').innerHTML=frame.map((v,i)=>{
    const cap=L.cap[i],goal=L.goal[i],ticks=Array.from({length:cap},(_,j)=>'<i class="'+(j<v?'wet':'')+'"></i>').join('');
    return '<div class="gauge"><div class="read"><strong>'+pools[i]+'</strong><span>'+v+'<small> / '+cap+'</small></span></div><div class="ticks" aria-hidden="true">'+ticks+'<b class="target" style="left:'+100*goal/cap+'%"></b></div><div class="target-text '+(goal===v?'em':'')+'">目标 '+goal+(goal===v?' ✓':'')+'</div></div>';
  }).join('');
  $('budget').innerHTML=rewind?'回看 <b>'+visible+'</b> / '+rewind.moves.length:'余 <b>'+(budget()-used)+'</b> / '+budget()+' 步';
  $('note').textContent=L.note;
  $('gates').innerHTML=L.gates.map(([a,b,kind],g)=>{
    const q=amount(L,frame,g), disabled=!q || result!=='playing' || rewind, title=kind==='平'?'平衡闸':'满流闸';
    const reason=frame[b]===L.cap[b]?'去池已满':frame[a]===0?'来池已空':'水差不足';
    return '<button class="gate '+(marked===g?'preview':'')+'" id="gate'+g+'" data-gate="'+g+'" '+(disabled?'disabled':'')+' aria-label="'+(g+1)+'号'+title+'，'+pools[a]+'至'+pools[b]+'，'+(q?'转移'+q+'格':reason)+'"><span class="num">'+String(g+1).padStart(2,'0')+'</span><span class="route">'+pools[a]+'<i>→</i>'+pools[b]+'<span class="kind">'+title+'</span></span><span class="when">'+(q?'放 '+q+' 格':reason)+'</span></button>';
  }).join('');
  $('undo').disabled=!used || !!rewind;
  $('hint').disabled=result!=='playing'||!!rewind;
  $('replay').disabled=!!rewind || (!used && !data.records[runId()]);
  $('reset').disabled=!used || !!rewind;
  const fb=$('feedback');fb.className='';
  if(rewind){
    const g=visible?rewind.moves[visible-1]:null;
    fb.innerHTML='<b>闸序回看</b>　'+(g===null?'初始水位':'第 '+visible+' 步 · '+(g+1)+' 号闸')+'<br><button class="light" id="prevFrame" '+(!visible?'disabled':'')+'>上一步</button><button id="nextFrame" '+(visible===rewind.moves.length?'disabled':'')+'>下一步</button><button class="light" id="endReplay">返回对局</button>';
  } else if(result==='won'){
    fb.className='good';
    fb.innerHTML='<b>水位齐了 · 本庭通关</b><br>'+used+' 步完成，最短解 '+bestLength[data.index]+' 步。<br><button id="advance">'+(data.index===levels.length-1?'查看庭园图册':'进入下一庭 →')+'</button>';
  } else if(result!=='playing'){
    fb.className='bad';
    fb.innerHTML='<b>'+(result==='spent'?'步数已尽':'水闸停流')+'</b><br>水位尚未对齐。撤一步改换闸序，或重开本庭。';
  } else if(message){fb.textContent=message;}
  else{fb.textContent='对齐每池的目标水量。点亮着的闸放水。';}
  const count=levels.filter((_,i)=>data.records[i+'-'+data.mode]).length;
  $('session').textContent=(data.mode==='exact'?'精算':'游园')+' · 已通 '+count+' / '+levels.length+' 庭';
  $('save').textContent=canSave?'进度存于此浏览器':'本次进度仅在当前页面保留';
  if(focused && !$(focused)?.disabled && document.activeElement===document.body)$(focused)?.focus({preventScroll:true});
}
function openGate(g){
  if(rewind || outcome()!=='playing')return;
  const L=level(), q=amount(L,now(),g);
  if(!q)return;
  const [a,b]=L.gates[g];
  data.runs[runId()]=[...moves(),g];clearNotice();highlight=[a,b];
  message=(g+1)+' 号闸 · '+pools[a]+'向'+pools[b]+'放了 '+q+' 格水。';
  if(outcome()==='won'){
    const best=data.records[runId()];
    if(!best || moves().length<best.length)data.records[runId()]=[...moves()];
  }
  persist();render();
}
function undo(){
  if(rewind || !moves().length)return;
  data.runs[runId()]=moves().slice(0,-1);clearNotice();message='已撤回上一次开闸。';persist();render();
}
function change(i,m){
  data.index=i;data.mode=m;rewind=null;clearNotice();persist();render();
}
function modal(title,html){
  $('dialogTitle').textContent=title;$('dialogBody').innerHTML=html;
  $('dialog').showModal();$('close').focus();
}
function atlas(){
  const buttons=levels.map((L,i)=>{
    const record=data.records[i+'-'+data.mode];
    const detail=record?'已通 · '+record.length+' 步':(data.runs[i+'-'+data.mode]?.length?'推演中':'最短 '+bestLength[i]+' 步');
    return '<button class="'+(i===data.index?'on':'')+'" data-level="'+i+'"><span class="idx">'+String(i+1).padStart(2,'0')+'</span><strong>'+L.name+'</strong><small>'+detail+'</small></button>';
  });
  modal('庭园图册','<div class="garden-list">'+buttons.join('')+'</div>');
}
$('gates').onclick=e=>{const btn=e.target.closest('[data-gate]');if(btn)openGate(Number(btn.dataset.gate));};
$('undo').onclick=undo;
$('hint').onclick=()=>{
  const answer=shortest(level(),now()), left=budget()-moves().length;
  marked=null;highlight=[];
  if(!answer)message='此局面无法抵达目标。撤一步，试试另一道闸。';
  else if(answer.length>left)message='此处至少还需 '+answer.length+' 步，但只余 '+left+' 步。可撤一步改道。';
  else{marked=answer[0];message='最短还需 '+answer.length+' 步。先开 '+(marked+1)+' 号闸。';}
  render();
};
$('reset').onclick=()=>{
  modal('重开本庭？','<p class="rules-text">将本次水位还原至开局。已通关的步数记录会保留。</p><button id="confirmReset" class="solid">重开本庭</button>');
};
$('replay').onclick=()=>{
  const seq=moves().length?moves():data.records[runId()];
  if(!seq?.length)return;
  rewind={moves:[...seq],frames:trace(level(),seq),at:0};clearNotice();render();$('nextFrame')?.focus({preventScroll:true});
};
$('feedback').onclick=e=>{
  if(e.target.id==='advance'){
    if(data.index===levels.length-1){atlas();return;}
    change(data.index+1,data.mode);$('name').scrollIntoView({block:'nearest'});return;
  }
  if(!rewind)return;
  if(e.target.id==='prevFrame')rewind.at=Math.max(0,rewind.at-1);
  if(e.target.id==='nextFrame')rewind.at=Math.min(rewind.moves.length,rewind.at+1);
  if(e.target.id==='endReplay')rewind=null;
  highlight=rewind?.at?level().gates[rewind.moves[rewind.at-1]].slice(0,2):[];render();
};
$('normal').onclick=()=>change(data.index,'normal');$('exact').onclick=()=>change(data.index,'exact');
$('map').onclick=atlas;
$('rules').onclick=()=>modal('开闸手册','<div class="rules-text"><p><strong>目标</strong>　在步数内，让每池的当前格数等于刻度下方的目标值。水只在池之间移动，全庭总水量恒定。</p><p><strong>平衡闸</strong>　只顺箭头流动。两池相差至少两格时，每次开闸移动水差的一半，向下取整，直到去池满为止。例如 8 与 2 变成 5 与 5。</p><p><strong>满流闸</strong>　顺箭头一直放水，至来池空或去池满。例如来池有 6 格，去池只空 2 格，这次就放 2 格。</p><p><strong>难度</strong>　游园多给两至三步；精算只给最短解的步数。两种难度分开存档，每庭都可从图册进入。</p><p><strong>键盘</strong>　数字 1–6 开对应闸，Z 撤一步，Tab 切换控件，Enter 确认。回看按步查看，返回后可接着推演。</p></div>');
$('dialogBody').onclick=e=>{
  const btn=e.target.closest('[data-level]');
  if(btn){$('dialog').close();change(+btn.dataset.level,data.mode);}
  if(e.target.id==='confirmReset'){$('dialog').close();data.runs[runId()]=[];clearNotice();persist();render();}
};
$('close').onclick=()=>$('dialog').close();
document.addEventListener('keydown',e=>{
  if(e.repeat || e.altKey || e.ctrlKey || e.metaKey || $('dialog').open || rewind)return;
  if(/^[1-6]$/.test(e.key)){e.preventDefault();openGate(+e.key-1);}
  if(e.key.toLowerCase()==='z'){e.preventDefault();undo();}
});
render();
