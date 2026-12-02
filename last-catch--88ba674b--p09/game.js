(() => {
'use strict';
const E=Trapeze,$=id=>document.getElementById(id),rom=['I','II','III','IV'];
const KEY='the-last-catch.v1', number=t=>Math.floor(t/E.BEAT)+1, clone=x=>JSON.parse(JSON.stringify(x));
const fresh=()=>({version:1,act:0,phase:'ready',mode:matchMedia('(prefers-reduced-motion:reduce)').matches?'step':'live',
  tick:0,falls:0,windows:[],drops:[],history:[],programme:[],fixedFlyer:false,paused:false});
const bounded=(x,lo,hi)=>Number.isInteger(x)&&x>=lo&&x<=hi;
function tracks(x){
  return Array.isArray(x.windows)&&x.windows.length<=160&&x.windows.every(a=>Array.isArray(a)&&a.length===2&&bounded(a[0],0,1200)&&bounded(a[1],a[0],1200))
    &&Array.isArray(x.drops)&&x.drops.length<=80&&x.drops.every(t=>bounded(t,0,1200));
}
function validRun(x){return x&&bounded(x.act,0,3)&&tracks(x);}
function read(){
  try{
    const x=JSON.parse(localStorage.getItem(KEY));
    if(!validRun(x)||x.version!==1||!bounded(x.tick,0,E.acts[x.act].end)||!bounded(x.falls,0,3)
      ||!['ready','record','prepared','fly','miss','won','over','curtain'].includes(x.phase)
      ||!['live','slow','step'].includes(x.mode)||!Array.isArray(x.history)||!Array.isArray(x.programme)
      ||!x.history.every(validRun)||!x.programme.every(validRun))return fresh();
    if(['record','fly'].includes(x.phase))x.paused=true;
    return x;
  }catch{return fresh();}
}
let g=read(), s, review=null, dialogPaused=false, frac=0,lastFrame=0, saved=true;
const act=()=>E.acts[g.act];
function save(){try{localStorage.setItem(KEY,JSON.stringify(g));saved=true;}catch{saved=false;} }
function rebuild(){
  s=E.perform(act(),g.windows,g.drops,g.phase==='record'?0:g.tick);
}
function speak(message){$('announce').textContent=message;}
function displayRun(){return review?review.records[review.i]:g;}
function running(){return Boolean(review)||['record','fly'].includes(g.phase);}
function paused(){return review?review.paused:g.paused;}
function windowAt(t){return E.isOpen(g.windows,t);}
function action(id,title,fn,shortcut){
  const b=document.createElement('button');b.type='button';b.id=id;b.textContent=title;b.addEventListener('click',fn);
  if(shortcut){const k=document.createElement('kbd');k.textContent=shortcut;b.append(k);}
  $('actions').append(b);return b;
}
function arm(){
  const t=g.tick, last=g.windows.at(-1);
  if(last && t>=last[0] && t<last[1]) {
    last[1]=t; if(last[0]===t)g.windows.pop();
    speak('已收臂');
  } else {
    if(last && t-last[1]<E.REST){speak('收臂后需休息六分之一秒');return;}
    g.windows.push([t,Math.min(act().end,t+E.MAX_REACH)]);speak('已录下伸臂');
  }
  save();ui();
}
function release(){
  if(!s.launch && s.status==='running' && !g.fixedFlyer && !g.drops.includes(g.tick)) {
    g.drops.push(g.tick);speak('已放手');save();ui();
  }
}
function beginRecord(){
  g.phase='record';g.paused=false;g.tick=0;g.windows=[];g.drops=[];g.fixedFlyer=false;s=E.starter(act());frac=0;save();ui();
}
function finishRecord(){
  g.phase='prepared';g.tick=0;g.paused=false;s=E.starter(act());frac=0;save();ui();
}
function beginFly(){
  g.phase='fly';g.paused=false;g.tick=0;s=E.starter(act());frac=0;save();ui();
}
function makeRecord(){
  return {act:g.act,windows:clone(g.windows),drops:[...g.drops],status:s.status,end:s.tick,reason:s.reason};
}
function finishRun(){
  const item=makeRecord();g.history.push(item);g.history=g.history.slice(-24);
  if(s.status==='won'){
    g.programme[g.act]=item;g.phase=g.act===3?'curtain':'won';
    speak(g.phase==='curtain'?'四幕完成，谢幕':'接住了，本幕完成');
  }else{
    g.falls++;g.phase=g.falls>=3?'over':'miss';speak(s.reason+'，本次落网');
  }
  g.paused=false;g.fixedFlyer=false;save();ui();
}
function nextAct(){
  g.act++;g.phase='ready';g.tick=0;g.windows=[];g.drops=[];g.fixedFlyer=false;g.paused=false;s=E.starter(act());save();ui();
}
function resetShow(){
  const mode=g.mode,history=g.history;g=fresh();g.mode=mode;g.history=history;s=E.starter(act());save();ui();
}
function rewind(who){
  const failedLeg=act().legs[Math.min(s.leg,act().legs.length-1)];
  const before=s.launch?.tick??failedLeg.release;
  const mark=s.marks.at(-1)?.tick||0;
  const checkpoint=Math.max(mark, (Math.floor(before/E.BEAT)-1)*E.BEAT,0);
  if(who==='catcher'){
    g.windows=g.windows.filter(x=>x[0]<checkpoint).map(([a,b])=>[a,Math.min(b,checkpoint)]);
    g.phase='record';g.fixedFlyer=true;s=E.starter(act());
  }else{
    g.drops=g.drops.filter(x=>x<checkpoint);g.phase='fly';g.fixedFlyer=false;
    s=E.perform(act(),g.windows,g.drops,checkpoint);
  }
  g.tick=checkpoint;g.paused=false;frac=0;save();ui();
}
function replay(records){
  if(!records.length)return;
  closeDialog();
  review={records:clone(records),outcomes:[],i:0,s:E.starter(E.acts[records[0].act]),paused:false,finished:false};
  frac=0;ui();
}
function exitReplay(){review=null;frac=0;ui();}
function advanceReview(n){
  for(let k=0;k<n && !review.finished;k++){
    const it=displayRun(), a=E.acts[it.act];E.step(a,review.s,it.windows,it.drops);
    if(review.s.status!=='running'){
      review.outcomes.push(review.s.status);
      if(review.i+1===review.records.length){review.finished=true;review.paused=true;ui();}
      else {review.i++;review.s=E.starter(E.acts[displayRun().act]);ui();}
    }
  }
}
function advance(n){
  if(review){advanceReview(n);draw();return;}
  for(let k=0;k<n && running();k++){
    if(g.phase==='record'){
      g.tick++;if(g.tick>=act().end){finishRecord();break;}
    }else{
      E.step(act(),s,g.windows,g.drops);g.tick=s.tick;
      if(s.status!=='running'){finishRun();break;}
    }
  }
  if(running()){if(g.tick%30<n)save();liveControls();}
  draw();
}
function stepBeat(){
  const t=review?review.s.tick:g.tick;advance(E.BEAT-(t%E.BEAT));save();
}
function togglePause(){
  if(!running()||review?.finished)return;
  if(review)review.paused=!review.paused;
  else{g.paused=!g.paused;save();}
  frac=0;ui();
}
function dlg(title){
  dialogPaused=true;frac=0;$('dialogtitle').textContent=title;$('dialogbody').replaceChildren();
  if(!$('dialog').open)$('dialog').showModal();
}
function closeDialog(){if($('dialog').open)$('dialog').close();}
function p(t){const el=document.createElement('p');el.textContent=t;$('dialogbody').append(el);}
function db(t,f){const b=document.createElement('button');b.className='action';b.textContent=t;b.onclick=f;$('dialogbody').append(b);}
$('help').onclick=()=>{
  dlg('一人，分演两角');p('第一遍替接手者排练。按空格或「伸臂」记下开手时刻，再按一次可提前收臂。一次最多维持约 0.82 秒。');
  p('第二遍换演飞人。搭档照着录音摆动，你在合适的摆向放手。手腕要靠近、相对速度要够慢、搭档也要伸臂才会抓稳。金菱是放手提示，绿圆是搭档动作提示。');
  p('错过后可保留一个角色，只重排另一个。四幕合计三次落网即收场。');
  p('现场可按 P 暂停。选择逐拍模式后，每次按 → 或「下一拍」推进半秒，仍用同一套空间判定。');db('回到舞台',closeDialog);
};
$('timing').onclick=()=>{dlg('选择节奏');p('现场原速为每拍半秒。慢练会同时放慢两位演员，逐拍可停下来安排动作。');
  [['live','现场 ×1'],['slow','慢练 ×½'],['step','逐拍推进']].forEach(([key,label])=>db(label,()=>{g.mode=key;frac=0;save();closeDialog();ui();}));};
function exportTape(records){
  const data={format:'last-catch-performance/1',hz:E.HZ,records:records.map(({act,windows,drops})=>({act,windows,drops}))};
  const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
  const a=document.createElement('a');a.href=url;a.download='last-catch-performance.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function playableTape(it){
  if(!validRun(it))return false;
  const end=E.acts[it.act].end;
  return it.windows.every(([a,b],i)=>a<b && b<=end && b-a<=E.MAX_REACH && (!i || a-it.windows[i-1][1]>=E.REST))
    &&it.drops.every((t,i)=>t<end && (!i || t>it.drops[i-1]));
}
$('archive').onclick=()=>{dlg('演出记录');
  const file=document.createElement('input');file.type='file';file.accept='.json,application/json';file.hidden=true;file.id='tapeFile';$('dialogbody').append(file);
  const error=document.createElement('p');error.setAttribute('role','status');
  file.onchange=async()=>{
    try{
      if(!file.files.length)return;
      if(file.files[0].size>65536)throw Error();
      const data=JSON.parse(await file.files[0].text());
      if(data.format!=='last-catch-performance/1'||data.hz!==E.HZ||!Array.isArray(data.records)||data.records.length<1||data.records.length>24||!data.records.every(playableTape))throw Error();
      replay(data.records);
    }catch{error.textContent='无法回放。请选用本游戏导出的演出 JSON 文件。';file.value='';}
  };
  db('打开演出文件',()=>file.click());$('dialogbody').append(error);
  if(g.history.length)db(g.programme.length===4?'导出四幕':'导出最近一场',()=>exportTape(g.programme.length===4?g.programme:[g.history.at(-1)]));
  if(!g.history.length)p('首场演出结束后，这里会保存两位演员的动作。');
  if(g.programme.length===4)db('连播四幕',()=>replay(g.programme));
  g.history.slice().reverse().forEach(it=>db(rom[it.act]+' · '+E.acts[it.act].name+' / '+(it.status==='won'?'完成':'落网'),()=>replay([it])));
};
$('close').onclick=closeDialog;$('dialog').addEventListener('close',()=>{dialogPaused=false;frac=0;});
$('pause').onclick=togglePause;
function info(){
  const it=displayRun(),a=E.acts[it.act],c=E.cues(a);
  const ar=c.arms.map(number).join('、'),re=c.drops.map(number).join('、');
  if(review?.finished) return ['演出记录','回放完成','成功 '+review.outcomes.filter(x=>x==='won').length+' / '+review.records.length+' 幕。','回放结束'];
  if(review) return ['演出记录','重播两条动作轨','正在重演保存的伸臂和放手动作。','演出回放'];
  switch(g.phase){
    case 'ready':return ['第一遍 / 接手者','先为搭档录下伸臂','留意第 '+ar+' 拍的绿圆。录好后，换你演飞人。','排练候场'];
    case 'record':return ['第一遍 / 接手者',g.fixedFlyer?'重排搭档的动作':'录下搭档的伸臂','在第 '+ar+' 拍伸臂。再按一次可收臂，约一拍半后自动松开。','正在录制'];
    case 'prepared':return ['第二遍 / 飞人',g.fixedFlyer?'两条动作轨已就绪':'轮到你当飞人',g.fixedFlyer?'原来的放手时刻已保留。本次会自动重演。':'搭档会按录音行动。留意第 '+re+' 拍的金菱，按下放手。','就位待演'];
    case 'fly':return ['第二遍 / 飞人',g.fixedFlyer?'检验修改后的搭档动作':'摆向目标时放手',g.fixedFlyer?'两条轨道正在合演。':'在第 '+re+' 拍放手。金色虚线记录真实飞行轨迹。','正式演出'];
    case 'won':return ['本幕完成','接住了！',s.marks.map((m,i)=>(i+1)+' 次交接 · 第 '+number(m.tick)+' 拍').join('　'),'本幕完成'];
    case 'curtain':return ['四幕完成','鞠躬，谢幕。','你与录下的搭档完成了整场演出。可以连播四幕，或从序幕重新开演。','演出谢幕'];
    case 'over':case 'miss':{
      const nearest=s.nearest;
      const gap=nearest?'最近相差 '+nearest.distance.toFixed(1)+' 舞台像素'+(nearest.platform?'。':'，相对速度 '+nearest.speed.toFixed(0)+' 像素/秒。'):'本次没有有效的空中会合。';
      return [g.phase==='over'?'三次落网 / 落幕':'落网 / 本幕重试',s.reason||'本场落幕',gap+(g.phase==='miss'?' 可从失误前一拍重排。':' 可回看最后一次，或重新开演。'),g.phase==='over'?'演出落幕':'失手复盘'];}
  }
}
function liveControls(){
  const b=$('mainAction');if(!b)return;
  if(g.phase==='record'&&!review&&!paused()){
    const on=windowAt(g.tick),last=g.windows.at(-1);
    b.firstChild.textContent=on?'收臂':last&&g.tick-last[1]<E.REST?'收臂间歇':'伸臂';
    b.disabled=!!(!on&&last&&g.tick-last[1]<E.REST);
  }
  if(g.phase==='fly'&&!review&&!g.fixedFlyer&&!paused()){
    b.firstChild.textContent=s.launch?'飞行中':'放手';b.disabled=!!s.launch;
  }
}
function ui(){
  const it=displayRun(),a=E.acts[it.act],v=info();
  $('programme').replaceChildren();E.acts.forEach((m,i)=>{const d=document.createElement('div');d.className=i===it.act?'current':i<g.programme.length?'done':'';
    if(i===it.act)d.setAttribute('aria-current','step');const n=document.createElement('span');n.textContent=rom[i];d.append(n,document.createTextNode(m.name));$('programme').append(d);});
  $('actNo').textContent='ACT '+rom[it.act];$('actName').textContent=a.name;$('lives').textContent='◆'.repeat(3-g.falls)+'◇'.repeat(g.falls);$('lives').setAttribute('aria-label','剩余 '+(3-g.falls)+' 次');
  $('role').textContent=v[0];$('instruction').textContent=v[1];$('explain').textContent=v[2];$('phase').textContent=paused()&&running()&&!review?.finished?'暂停':v[3];
  const cu=E.cues(a);$('cueLine').textContent=a.note+'　◆ 第 '+cu.drops.map(number).join('、')+' 拍放手　● 第 '+cu.arms.map(number).join('、')+' 拍伸臂';
  $('ruler').replaceChildren();for(let i=0;i<a.end/E.BEAT;i++){const el=document.createElement('div');
    el.className='tick'+(cu.arms.includes(i*E.BEAT)?' arm':'')+(cu.drops.includes(i*E.BEAT)?' release':'');el.textContent=i+1;$('ruler').append(el);}
  for(const [start,end] of it.windows){const el=document.createElement('div');el.className='band';el.style.left=(start/a.end*100)+'%';el.style.width=(end-start)/a.end*100+'%';$('ruler').append(el);}
  const needle=document.createElement('div');needle.className='needle';needle.id='needle';$('ruler').append(needle);
  $('actions').replaceChildren();const add=(label,fn,shortcut)=>action('mainAction',label,fn,shortcut);
  if(review){if(review.finished)add('返回舞台',exitReplay);else{add(review.paused?'继续回放':'暂停回放',togglePause);action('exitReplay','退出回放',exitReplay);}}
  else if(g.paused&&running()){add('继续'+(g.phase==='record'?'排练':'演出'),togglePause,'P');}
  else if(g.phase==='ready')add('开始排练',beginRecord,'Space');
  else if(g.phase==='record'){add('伸臂',arm,'Space');action('seal','录制完成',finishRecord);}
  else if(g.phase==='prepared'){add(g.fixedFlyer?'合演两轨':'开始演出',beginFly,'Space');if(!g.fixedFlyer)action('retake','重新录制',beginRecord);}
  else if(g.phase==='fly'){if(!g.fixedFlyer)add('放手',release,'Space');}
  else if(g.phase==='won'){add('进入下一幕',nextAct);action('playback','回看本幕',()=>replay([g.history.at(-1)]));}
  else if(g.phase==='miss'){add('只重试飞人',()=>rewind('flyer'));action('recatch','只重排接手',()=>rewind('catcher'));action('playback','回看失手',()=>replay([g.history.at(-1)]));}
  else if(g.phase==='over'){add('重新开演',resetShow);action('playback','回看失手',()=>replay([g.history.at(-1)]));}
  else if(g.phase==='curtain'){add('连播四幕',()=>replay(g.programme));action('reset','重新开演',resetShow);}
  if(running()&&g.mode==='step'&&!paused())action('forward','下一拍',stepBeat,'→');
  $('timing').textContent='节奏 · '+({live:'现场 ×1',slow:'慢练 ×½',step:'逐拍'}[g.mode]);$('pause').hidden=!running()||review?.finished;$('pause').textContent=paused()?'继续':'暂停';
  $('saveinfo').textContent=saved?'本机自动存档':'暂存本页 · 存储不可用';liveControls();draw();
}
function draw(){
  const it=displayRun(),a=E.acts[it.act],state=review?review.s:s,t=review?state.tick:g.tick;
  const n=$('needle');if(n)n.style.left='calc('+Math.min(100,t/a.end*100)+'% - 1px)';
  $('clock').textContent='第 '+Math.min(a.end/E.BEAT,number(t))+' / '+a.end/E.BEAT+' 拍';
  const presentation=review?(review.finished && it.act===3 && state.status==='won'?'curtain':'replay'):g.phase;
  drawTrapeze(it.act,t,state,it.windows,state.status==='miss'?'miss':presentation);
}
document.addEventListener('keydown',ev=>{
  if(ev.repeat||$('dialog').open||ev.altKey||ev.ctrlKey||ev.metaKey)return;
  if(ev.code==='Space'){
    // A focused auxiliary button retains native keyboard activation.
    if(document.activeElement?.tagName==='BUTTON'&&document.activeElement.id!=='mainAction')return;
    ev.preventDefault();$('mainAction')?.click();
  } else if(ev.code==='KeyP'){ev.preventDefault();togglePause();}
  else if(ev.code==='ArrowRight'&&g.mode==='step'&&running()&&!paused()){ev.preventDefault();stepBeat();}
});
function frame(now){
  if(!lastFrame)lastFrame=now;
  if(running()&&!paused()&&!dialogPaused&&!document.hidden&&g.mode!=='step'){
    frac+=Math.min((now-lastFrame)/1000,.25)*E.HZ*(g.mode==='slow'?.5:1);
    const count=Math.floor(frac);if(count){frac-=count;advance(count);}
  }
  lastFrame=now;requestAnimationFrame(frame);
}
document.addEventListener('visibilitychange',()=>{if(document.hidden&&running()&&!paused())togglePause();lastFrame=0;});
window.addEventListener('pagehide',save);window.addEventListener('resize',draw);
rebuild();ui();requestAnimationFrame(frame);
})();
