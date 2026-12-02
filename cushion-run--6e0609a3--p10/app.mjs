import {levels} from './levels.mjs';
import {clamp,replay,positionAt} from './physics.mjs';
import {surface,furniture,drawTargets,drawAim,drawBall,drawTrail,drawContact} from './board.mjs';
import {timeline,eventText} from './timeline.mjs';
const $=id=>document.getElementById(id);
const key='cushion-run.edition-1';
const emptyRecord=()=>({shots:[],best:null});
const fresh=()=>({level:0,rounds:levels.map(emptyRecord)});
let store=fresh(),storageMessage='';
function validShots(level,shots){
 if(!Array.isArray(shots)||shots.length>level.strokes) throw Error('杆数超过本关限制');
 return replay(level,shots);
}
function decodeRun(data){
 if(data?.format!=='cushion-run/1'||!Number.isInteger(data.level)||!levels[data.level]) throw Error('杆谱格式或球台编号无效');
 const level=levels[data.level],play=validShots(level,data.shots);
 return {i:data.level,shots:data.shots.map(s=>({angle:s.angle,power:s.power})),play};
}
try{
 const raw=localStorage.getItem(key);
 if(raw){
  const saved=JSON.parse(raw);
  if(!Number.isInteger(saved.level)||!levels[saved.level]||!Array.isArray(saved.rounds)||saved.rounds.length!==levels.length) throw Error();
  saved.rounds.forEach((r,i)=>{
   validShots(levels[i],r.shots);
   if(r.best!==null&&(!Number.isInteger(r.best)||r.best<1||r.best>levels[i].strokes)) throw Error();
  });
  store=saved;
 }
}catch{storageMessage='未能读取本机记录，已进入新局。';}
function save(){try{localStorage.setItem(key,JSON.stringify(store));}catch{storageMessage='浏览器无法保存，可使用导出杆谱。';}}
let i=store.level,level,round,play,angle,power,busy=false,animation=0;
let inspection=null;
const resultText=()=>({won:'清台成功',exhausted:'杆数用完',hazard:'落入陷阱',rest:'准备出杆'})[play.result];
function loadLevel(index,focus=false){
 endInspection();animation++;busy=false;i=index;store.level=i;level=levels[i];round=store.rounds[i];play=validShots(level,round.shots);
 angle=level.angle;power=level.power;
 if(round.shots.length){const last=round.shots.at(-1);angle=last.angle;power=last.power;}
 furniture(level);$('level-count').textContent='TABLE '+String(i+1).padStart(2,'0');$('level-name').textContent=level.name;$('par').textContent='标准 '+level.par+' 杆';$('note').textContent=level.note;
 $('file-status').textContent='';render();save();
 if(focus) $('table').focus({preventScroll:true});
}
function updateAim(){
 $('angle').value=angle;$('power').value=power;$('angle-out').textContent=angle+'°';$('power-out').textContent=power+'%';
 $('angle').style.setProperty('--fill',angle/359*100+'%');$('power').style.setProperty('--fill',(power-1)/99*100+'%');
 if(!busy&&play.result==='rest')drawAim(level,play.pos,angle,power,play.next);
}
function seq(next){
 $('sequence').innerHTML=level.targets.map((t,j)=>`<span class="target-chip ${j<next?'done':j===next?'active':''}" aria-label="${j+1} 号${j<next?'已命中':j===next?'当前目标':'待命中'}">${j<next?'✓':j+1}</span>`).join('');
}
function courses(){
 const wins=store.rounds.filter(r=>r.best).length;
 $('tally').textContent=wins+' / '+levels.length+' 已清台';
 $('course-list').innerHTML=levels.map((l,j)=>`<button type="button" data-index="${j}" aria-current="${i===j}"><b>${String(j+1).padStart(2,'0')}</b><strong>${l.name}${store.rounds[j].best?' ✓':''}</strong><small>${store.rounds[j].best?'最佳 '+store.rounds[j].best+' 杆':l.en}</small></button>`).join('');
}
function locks(){
 const locked=busy||play.result!=='rest';
 for(const id of ['shoot','angle','power']) $(id).disabled=locked;
 $('export').disabled=busy||!round.shots.length;$('replay').disabled=!round.shots.length;
 $('replay').textContent=busy?'停止播放':'回放本局';
 $('reset').disabled=false;$('import').disabled=busy;
 $('inspect').hidden=!round.shots.length;$('inspect').disabled=busy;
 $('inspect-log').disabled=busy||!round.shots.length;
}
function render(message=''){
 $('remaining').textContent=level.strokes-round.shots.length;$('total').textContent='/ '+level.strokes;seq(play.next);drawTargets(level,play.next);drawBall(play.pos);
 $('aim').innerHTML='';updateAim();courses();locks();
 const terminal=play.result!=='rest';$('board-result').hidden=!terminal;
 $('result-kicker').textContent=play.result==='won'?'TABLE CLEARED':'END OF RUN';
 $('result-title').textContent=play.result==='won'&&store.rounds.every(r=>r.best)?'五台全清 · '+round.shots.length+' 杆收台':resultText()+(play.result==='won'?' · '+round.shots.length+' 杆':'');
 $('result-action').textContent=play.result==='won'&&i<levels.length-1?'下一台 →':'再试一次';
 $('live').textContent=storageMessage||message||(terminal?resultText()+'。可回放或重开。':round.shots.length?'白球已停稳，准备下一杆。':'点按台面瞄准，或直接开球。');
 $('record-empty').textContent=round.shots.length?'本局逐杆记录':'出杆后，这里会记录碰库与命中的顺序。';
 $('log').replaceChildren(...play.turns.map((t,j)=>{
  const li=document.createElement('li'),s=round.shots[j];
  li.textContent=s.angle+'° · '+s.power+'%　'+(t.events.map(eventText).join(' → ')||'未触碰目标');return li;
 }));
}
function best(){
 if(play.result==='won')round.best=Math.min(round.best??Infinity,round.shots.length);
}
function animateTurn(turn,firstNext,token,stroke){
 return new Promise(resolve=>{
  let start=null,shown=-1,seen=-1;
  const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
  const maxD=160+stroke.power*12;
  // x = D (2u-u²) for constant deceleration. Captures can end before rest.
  const stop=1-Math.sqrt(Math.max(0,1-turn.distance/maxD));
  const duration=reduced?180:(680+Math.sqrt(maxD)*33)*stop;
  function frame(now){
   if(token!==animation){resolve(false);return;}
   start??=now;const f=clamp((now-start)/Math.max(1,duration),0,1);
   const u=f*stop,d=f===1?turn.distance:maxD*(2*u-u*u);
   drawTrail(turn,d);drawBall(positionAt(turn,d));
   const passed=turn.events.filter(e=>e.d<=d+1e-7);
   const next=firstNext+passed.filter(e=>e.kind==='target').length;
   if(next!==shown){drawTargets(level,next);seq(next);shown=next;}
   if(passed.length!==seen){$('live').textContent=passed.length?eventText(passed.at(-1)):'白球行进中…';seen=passed.length;}
   if(f===1){resolve(true);return;}requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
 });
}
async function shoot(){
 if(inspection||busy||play.result!=='rest')return;
 const shot={angle,power},initial=play.next;round.shots.push(shot);play=replay(level,round.shots);best();save();
 const token=++animation;busy=true;locks();$('remaining').textContent=level.strokes-round.shots.length;
 if(await animateTurn(play.turns.at(-1),initial,token,shot)){busy=false;render();}
}
async function playback(){
 if(inspection){endInspection();render();}
 if(busy){animation++;busy=false;render('已结束播放。');return;}
 if(!round.shots.length)return;
 const token=++animation;busy=true;locks();$('board-result').hidden=true;
 let next=0;
 for(const [j,turn] of play.turns.entries()){
  $('remaining').textContent=level.strokes-j-1;
  if(!await animateTurn(turn,next,token,round.shots[j]))return;next=turn.next;
 }
 busy=false;render('回放结束，共 '+round.shots.length+' 杆。');
}
function reset(){round.shots=[];loadLevel(i,true);}
$('course-list').addEventListener('click',e=>{const b=e.target.closest('button');if(b)loadLevel(Number(b.dataset.index),true);});
// Chromium can suppress a synthesized click shortly after a table drag.
const shootButton=$('shoot');
let tapStart=null,lastTouch=-Infinity;
shootButton.onpointerdown=e=>{
 if(e.pointerType==='touch'&&e.isPrimary)tapStart={id:e.pointerId,x:e.clientX,y:e.clientY};
};
shootButton.onpointercancel=()=>{tapStart=null;};
shootButton.onpointerup=e=>{
 if(tapStart?.id!==e.pointerId)return;
 const moved=Math.hypot(e.clientX-tapStart.x,e.clientY-tapStart.y);tapStart=null;
 if(moved>10||!shootButton.contains(document.elementFromPoint(e.clientX,e.clientY)))return;
 lastTouch=performance.now();shoot();
};
shootButton.onclick=e=>{if(e.detail===0||performance.now()-lastTouch>700)shoot();};
$('reset').onclick=reset;$('result-action').onclick=()=>play.result==='won'&&i<levels.length-1?loadLevel(i+1,true):reset();
$('angle').oninput=e=>{angle=Number(e.target.value);updateAim();};$('power').oninput=e=>{power=Number(e.target.value);updateAim();};
const table=$('table');
function aimed(e){
 if(inspection||busy||play.result!=='rest')return;
 const pt=new DOMPoint(e.clientX,e.clientY).matrixTransform(table.getScreenCTM().inverse());
 const dx=pt.x-play.pos.x,dy=play.pos.y-pt.y;if(Math.hypot(dx,dy)<3)return;
 angle=(Math.round(Math.atan2(dy,dx)*180/Math.PI)+360)%360;updateAim();
}
table.onpointerdown=e=>{if(!e.isPrimary)return;table.focus({preventScroll:true});table.setPointerCapture(e.pointerId);aimed(e);};
table.onpointermove=e=>{if(table.hasPointerCapture(e.pointerId))aimed(e);};
table.onpointerup=e=>{if(table.hasPointerCapture(e.pointerId)){aimed(e);table.releasePointerCapture(e.pointerId);}};
table.onkeydown=e=>{
 if(inspection||busy||play.result!=='rest')return;
 const n=e.shiftKey?5:1;
 if(e.key===' '||e.key==='Enter')shoot();
 else if(e.key==='ArrowLeft')angle=(angle+n)%360;
 else if(e.key==='ArrowRight')angle=(angle-n+360)%360;
 else if(e.key==='ArrowUp')power=clamp(power+n,1,100);
 else if(e.key==='ArrowDown')power=clamp(power-n,1,100);
 else return;e.preventDefault();updateAim();
};
$('guide').onclick=()=>$('rules').showModal();$('replay').onclick=playback;
$('export').onclick=()=>{
 const file=new Blob([JSON.stringify({format:'cushion-run/1',level:i,shots:round.shots},null,2)],{type:'application/json'});
 const url=URL.createObjectURL(file),a=document.createElement('a');a.href=url;a.download='cushion-run-table-'+(i+1)+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
 $('file-status').textContent='已导出本局杆谱。';
};
$('import').onclick=()=>$('file').click();
$('file').onchange=async e=>{
 const file=e.target.files[0];if(!file)return;
 try{
  if(file.size>8192)throw Error('文件过大');
  const imported=decodeRun(JSON.parse(await file.text()));
  store.rounds[imported.i].shots=imported.shots;loadLevel(imported.i,true);best();save();render('杆谱已恢复。');$('file-status').textContent='已读入第 '+(i+1)+' 台的 '+round.shots.length+' 杆。';
 }catch(err){$('file-status').textContent='读入失败，请检查 JSON 杆谱。'+(err.message||'');}finally{e.target.value='';}
};
function endInspection(){
 inspection=null;
 $('inspector').hidden=true;$('inspector').parentElement.classList.remove('inspecting');
 $('contact-pin').replaceChildren();
}
function inspectAt(value){
 const idx=clamp(value,0,inspection.steps.length-1),s=inspection.steps[idx];
 inspection.index=idx;
 const turn=play.turns[s.shot],shot=round.shots[s.shot];
 drawTargets(level,s.next);drawContact(turn,s);
 $('trace-stroke').textContent='第 '+(s.shot+1)+' / '+round.shots.length+' 杆　'+shot.angle+'° · '+shot.power+'%';
 $('trace-ordinal').textContent=s.ordinal;$('trace-event').textContent=s.label;
 $('trace-counts').textContent='本杆碰库 '+s.rails+' 次　已命中 '+s.next+' / '+level.targets.length+' 靶';
 const range=$('trace-range');range.max=inspection.steps.length-1;range.value=idx;
 range.style.setProperty('--fill',(idx/Number(range.max)*100)+'%');
 range.setAttribute('aria-valuetext',s.ordinal+'，'+s.label);
 $('trace-index').textContent=(idx+1)+' / '+inspection.steps.length;
 $('trace-prev').disabled=idx===0;$('trace-next').disabled=idx===inspection.steps.length-1;
}
function beginInspection(){
 if(busy||!round.shots.length)return;
 inspection={steps:timeline(play),index:0};
 $('board-result').hidden=true;$('inspector').hidden=false;
 $('inspector').parentElement.classList.add('inspecting');inspectAt(0);
 $('trace-range').focus({preventScroll:true});
 $('shell').closest('.layout').scrollIntoView({block:'start',behavior:'instant'});
}
function leaveInspection(){
 endInspection();render('已返回原局。');
 $('inspect').focus({preventScroll:true});
}
$('inspect').onclick=beginInspection;$('inspect-log').onclick=beginInspection;
$('leave-inspect').onclick=leaveInspection;
$('trace-range').oninput=e=>inspectAt(Number(e.target.value));
$('trace-prev').onclick=()=>inspectAt(inspection.index-1);
$('trace-next').onclick=()=>inspectAt(inspection.index+1);
document.addEventListener('keydown',e=>{
 if(e.key==='Escape'&&inspection&&!$('rules').open){e.preventDefault();leaveInspection();}
});
surface();loadLevel(i);
