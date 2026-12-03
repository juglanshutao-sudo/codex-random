import {BALLS,TAGS,coord,live,reach,gate,play,describe,landings,replay} from './engine.mjs';
import {drawCourt,pointed} from './court.mjs';
import {reviewTurns,otherChoices,evaluateLeave} from './training.mjs';
const levels=await (await fetch('./levels.json')).json();
const $=id=>document.getElementById(id);
const key='pioneer-lawn.v1';
let turns=[];
let current=0, journals=levels.map(()=>[]),states,frameIndex=0,role='blue',draft={},notice='';
try{
  const saved=JSON.parse(localStorage.getItem(key));
  if(saved){
    if(saved.format!==1||!Number.isInteger(saved.current)||!levels[saved.current]||!Array.isArray(saved.journals)||saved.journals.length!==levels.length)throw Error('存档格式错误');
    saved.journals.forEach((a,i)=>replay(levels[i],a)); current=saved.current;journals=saved.journals;
  }
}catch{notice='本地存档无法读取，已打开干净的练习局。';}
function save(){try{localStorage.setItem(key,JSON.stringify({format:1,current,journals}));}catch{notice='浏览器未能保存本次进度。';}}
function state(){return states.at(-1);}
function act(a,keyboard=false){
  try{play(state(),a);journals[current].push(a);notice='';draft={};role='blue';save();render();if(keyboard){const title=$('action-heading');title.tabIndex=-1;title.focus();}}
  catch(err){$('message').textContent=err.message;}
}
function selectCourse(i){current=i;draft={};role='blue';notice='';save();render();}
const bead=i=>'<span class="bead b'+i+'">'+TAGS[i]+'</span>';
function shotPanel(s){
  const side=gate(s), ready=side==='forward',reverse=side==='reverse';
  let content='<h2 id="action-heading">'+(ready?'穿过当前球门':'选择一颗活球')+'</h2><p class="subtitle">'+(ready?'蓝球已在入口。过门后，其他三球全部恢复为活球。':'两步内的活球可以碰。碰球后，再分送蓝球和被借球。')+'</p>';
  for(let i=1;i<4;i++){
    const can=reach(s,i);
    content+='<button class="ballrow" data-ball="'+i+'" '+(can?'':'disabled')+'>'+bead(i)+'<span>'+BALLS[i]+'<em>'+coord(s.balls[i])+'</em></span><small>'+(can?'可碰 →':live(s,i)?'活 · 距离远':'死 · 已借')+'</small></button>';
  }
  if(ready||reverse)content+='<button id="gate" class="'+(ready?'primary ':'')+'wide">'+(ready?'过第 '+(s.score+1)+' 门 →':'逆穿本门 · 将交棒')+'</button>';
  if(side==='blocked')content+='<p class="subtitle">出口被球占住，需要先移开。</p>';
  return content;
}
function croquetPanel(s){
  let html='<h2 id="action-heading">分送两颗球</h2><p class="subtitle">点草场虚线圈或下拉框选落点。蓝球走 1 格，'+BALLS[s.target]+'走 1 或 3 格，方向限横纵。</p>';
  for(const [name,i] of [['blue',0],['other',s.target]]){
    const options=landings(s,name,name==='blue'?draft.other:draft.blue);
    html+='<label class="choose"><span>'+bead(i)+BALLS[i]+'落点</span><select id="dest-'+name+'"><option value="">请选择</option>'+options.map(p=>'<option value="'+p+'" '+(p===draft[name]?'selected':'')+'>'+coord(p)+'</option>').join('')+'</select></label>';
  }
  html+='<p class="subtitle fieldprompt">场上正在选'+BALLS[role==='blue'?0:s.target]+'落点</p><button id="split" class="primary wide" '+(draft.blue==null||draft.other==null?'disabled':'')+'>击出贴球杆 →</button>';
  return html;
}
function resultPanel(s){
  const won=s.phase==='won';
  const next=levels.findIndex((l,i)=>i!==current&&replay(l,journals[i]).at(-1).phase!=='won');
  let result='<h2 id="action-heading">'+(won?next<0?'巡回赛全通':'本场通关':'本回合断连')+'</h2><p class="turnresult">'+(won?'蓝球连续过了 '+s.score+' 道门，共用 '+s.strokes+' 杆。':'首个断连原因 · '+s.reason)+'</p>';
  if(won&&next>=0)result+='<button class="primary wide" data-course="'+next+'">前往'+levels[next].name+' →</button>';
  if(reviewTurns(states,journals[current]).length) result+='<button id="result-study" class="wide">复盘接应球</button>';
  if(!won)result+='<p class="subtitle">撤销一杆可回到断连前，重新选择路线。</p>';
  return result;
}
function renderControls(){
  const s=state();
  $('phase-label').textContent=({shot:s.strokes?'续击 × 1':'开球 × 1',croquet:'必须贴球',won:'通关',lost:'交棒'})[s.phase];
  $('controls').innerHTML=s.phase==='shot'?shotPanel(s):s.phase==='croquet'?croquetPanel(s):resultPanel(s);
  $('controls').querySelectorAll('[data-ball]').forEach(el=>el.onclick=e=>act({kind:'hit',ball:Number(el.dataset.ball)},e.detail===0));
  $('controls').querySelector('[data-course]')?.addEventListener('click',e=>selectCourse(+e.currentTarget.dataset.course));
  if($('result-study'))$('result-study').onclick=openStudy;
  if($('gate'))$('gate').onclick=e=>act({kind:'gate'},e.detail===0);
  if($('split'))$('split').onclick=e=>act({kind:'split',...draft},e.detail===0);
  for(const name of ['blue','other']){
    const el=$('dest-'+name);if(!el)continue;
    el.onfocus=()=>{role=name;draw();document.querySelector('.fieldprompt').textContent='场上正在选'+BALLS[role==='blue'?0:s.target]+'落点';};
    el.onchange=()=>{const selected=el.value===''?null:Number(el.value);setLanding(name,selected);$('dest-'+name)?.focus({preventScroll:true});};
  }
}
function setLanding(name,value){
  draft[name]=value;role=name==='blue'&&value!=null?'other':name;
  notice='';$('message').textContent='';renderControls();draw();
}
function draw(){
  const actions=journals[current],last=actions.length?{action:actions.at(-1),old:states.at(-2)}:null;
  drawCourt($('lawn'),state(),{last,draft,role});
}
function ballStatus(s,i){
  if(i===0) return s.phase==='croquet'?'主球 · 贴球中':'主球';
  if(s.phase==='croquet'&&s.target===i) return '活球 · 待贴';
  if(!live(s,i)) return '死球 · 已借';
  return s.phase==='shot'&&reach(s,i)?'活球 · 可碰':'活球';
}
function lawnNote(level,s){
  const blue=coord(s.balls[0]);
  if(s.phase==='won') return '蓝球停在 '+blue+'，以 '+s.strokes+' 杆连过全部 '+s.score+' 门。球谱保留了每次分送的落点。';
  if(s.phase==='lost') return '回合停在 '+blue+'，已过 '+s.score+' 门。'+s.reason;
  if(s.strokes===0) return level.note;
  const [entry,exit]=s.hoops[s.score].map(coord);
  const door='第 '+(s.score+1)+' 门 '+entry+' → '+exit+'。';
  if(s.phase==='croquet') return door+'蓝球在 '+blue+' 贴住'+BALLS[s.target]+'，从这里分送两球。';
  if(gate(s)==='forward') return door+'蓝球已在入口，出口空闲。';
  if(gate(s)==='blocked') return door+'蓝球已在入口，出口有球占位。';
  const available=[1,2,3].filter(i=>reach(s,i)).map(i=>BALLS[i]+' '+coord(s.balls[i]));
  return door+'蓝球在 '+blue+'，两步内可借'+available.join('、')+'。';
}
function render(){
  const level=levels[current], actions=journals[current];states=replay(level,actions);const s=state();
  $('courses').innerHTML=levels.map((l,i)=>'<button data-i="'+i+'" class="'+(i===current?'current':'')+'" aria-current="'+(i===current?'true':'false')+'"><b>0'+(i+1)+'</b>'+l.name+(replay(l,journals[i]).at(-1).phase==='won'?' ✓':'')+'</button>').join('');
  $('courses').querySelectorAll('button').forEach(el=>el.onclick=()=>selectCourse(+el.dataset.i));
  $('score').innerHTML=String(s.score).padStart(2,'0')+' <em>/ '+level.hoops.length+'</em>';
  $('strokes').textContent=String(s.strokes).padStart(2,'0');
  $('route').innerHTML=level.hoops.map(([a,b],i)=>'<div class="route '+(s.score===i?'now':'')+'"><b>'+String(i+1).padStart(2,'0')+'</b><span>'+a+' → '+b+'</span><small>'+(i<s.score?'已过':i===s.score?'当前':'随后')+'</small></div>').join('');
  $('course-name').textContent=level.name;
  $('gate-target').textContent=s.score===s.hoops.length?'全场完成':('第 '+(s.score+1)+' / '+s.hoops.length+' 门　'+level.hoops[s.score].join(' → '));
  $('ball-list').innerHTML=s.balls.map((p,i)=>'<li>'+bead(i)+'<div><b>'+BALLS[i]+' '+coord(p)+'</b><small>'+ballStatus(s,i)+'</small></div></li>').join('');
  $('note').textContent=lawnNote(level,s);
  renderControls();draw();
  turns=reviewTurns(states,actions);$('study').hidden=turns.length===0;
  $('undo').disabled=!actions.length;$('end').disabled=!['shot','croquet'].includes(s.phase);
  $('reset').disabled=!actions.length;$('review').disabled=!actions.length;
  $('history').innerHTML=actions.length?actions.map((a,i)=>'<div class="historyline"><i>'+String(i+1).padStart(2,'0')+'</i><span>'+describe(a,states[i])+'</span><small>'+states[i+1].score+' 门 / '+(states[i+1].phase==='croquet'?'待贴球':'续击 '+states[i+1].credit)+'</small></div>').reverse().slice(0,3).join(''):'<p class="empty">开球后，此处记录每杆的分送、过门与续击。</p>';
  $('message').textContent=notice;
}
$('undo').onclick=()=>{journals[current].pop();draft={};role='blue';notice='已撤销上一动作。';save();render();};
$('end').onclick=e=>act({kind:'end'},e.detail===0);
$('reset').onclick=()=>{if(confirm('重新开始本场？本场球谱将清空。')){journals[current]=[];selectCourse(current);}};
$('lawn').onclick=e=>{
  const p=pointed($('lawn'),e),s=state();if(p==null)return;
  if(s.phase==='shot'){
    const i=s.balls.findIndex((v,i)=>i>0&&v===p&&reach(s,i));
    if(i>0)act({kind:'hit',ball:i});
    else $('message').textContent='可点虚线圈中的活球，或使用本杆行动。';
  }
  if(s.phase==='croquet'){
    if(landings(s,role,role==='blue'?draft.other:draft.blue).includes(p)) setLanding(role,p);
    else $('message').textContent='请选择虚线圈中的空闲落点。';
  }
};
function showFrame(){
  const s=states[frameIndex];
  $('frame').innerHTML='<p class="framesummary"><b>'+frameIndex+' / '+(states.length-1)+'</b>　'+(frameIndex?describe(journals[current][frameIndex-1],states[frameIndex-1]):'开局球位')+'</p><canvas id="film-lawn" width="1560" height="960" aria-label="本杆的球位"></canvas><p class="framesummary">已过 '+s.score+' 门 · '+(s.phase==='croquet'?'必须贴球':s.strokes===0?'开球 1 次':'续击 '+s.credit+' 次')+(s.reason?' · '+s.reason:'')+'</p><div class="framelist">'+s.balls.map((p,i)=>'<span>'+bead(i)+coord(p)+(i?' '+(s.phase==='croquet'&&i===s.target?'待贴':live(s,i)?'活':'死'):' 主球')+'</span>').join('')+'</div>';
  drawCourt($('film-lawn'),s);$('prev').disabled=!frameIndex;$('next').disabled=frameIndex===states.length-1;
}
$('review').onclick=()=>{frameIndex=0;showFrame();$('film').showModal();};
$('prev').onclick=()=>{frameIndex--;showFrame();};$('next').onclick=()=>{frameIndex++;showFrame();};
function outcome(turn,other,label){
  const item=evaluateLeave(turn,other);
  const target=BALLS[turn.before.target], borrowed=item.balls.filter(b=>b.available);
  const result=!item.ran?'出口被占，原谱的过门杆无法打出。':item.phase==='lost'?'过门后断连，两步内没有可借活球。':borrowed.length?'过门后可借'+borrowed.map(b=>b.ball+' '+b.position).join('、')+'。':'过门后可直接打下一道门。';
  const rows=item.balls.map((b,i)=>'<li>'+bead(i+1)+'<span>'+b.ball+' '+b.position+'</span><b>'+b.steps+' 步</b><small>'+(b.available?'可借':b.live?'活':'死')+'</small></li>').join('');
  return '<article class="study-case"><h3>'+label+' · '+target+' '+coord(other)+'</h3><p>'+result+'</p><div class="measure"><span>从蓝球 '+item.blue+' 量距</span><ul>'+rows+'</ul></div></article>';
}
function selectStudyTurn(){
  const turn=turns[Number($('study-turn').value)];
  $('study-actual').innerHTML=outcome(turn,turn.actual.other,'实战');
  const target=BALLS[turn.before.target];
  $('study-other').innerHTML='<option value="">选择'+target+'落点</option>'+otherChoices(turn).map(p=>'<option value="'+p+'">'+coord(p)+'</option>').join('');
  $('study-trial').textContent='';
}
function openStudy(){
  $('study-turn').innerHTML=turns.map((t,i)=>'<option value="'+i+'">第 '+t.hoop+' 门 · 第 '+t.number+' 杆 · 蓝球 '+coord(t.actual.blue)+'</option>').join('');
  $('study-turn').value=String(turns.length-1);
  selectStudyTurn();$('study-dialog').showModal();
}
$('study').onclick=openStudy;
$('study-turn').onchange=selectStudyTurn;
$('study-other').onchange=()=>{
  const value=$('study-other').value;
  $('study-trial').innerHTML=value===''?'':outcome(turns[Number($('study-turn').value)],Number(value),'试算');
};
$('rules').onclick=()=>$('manual').showModal();
document.querySelectorAll('[data-close]').forEach(el=>el.onclick=()=>el.closest('dialog').close());
render();
