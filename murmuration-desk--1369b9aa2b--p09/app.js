'use strict';
const {levels,run,flight,count}=Flock;
const $=id=>document.getElementById(id);
const actionNames=['随风','高杆','中杆','低杆'], signs=['·','↑','◆','↓'], windNames=['上行风','平风','下行风'];
const saveKey='murmuration.play.v1';
function readSave(){
  const data=JSON.parse(localStorage.getItem(saveKey));
  if(!data || !Array.isArray(data.logs))return null;
  const logs=levels.map((level,i)=>{
    const path=data.logs[i];
    if(Array.isArray(path) && path.length<=level.winds.length){
      try{run(level,path);return path;}catch{}
    }
    return [];
  });
  const best=levels.map((level,i)=>{
    const score=data.best?.[i];
    return Number.isInteger(score) && score>=0 && score<=level.birds.length?score:0;
  });
  return {stage:Number.isInteger(data.stage) && levels[data.stage]?data.stage:0,logs,best};
}
let game={stage:0,logs:levels.map(()=>[]),best:levels.map(()=>0)};
let writable=true;
function readLatest(){
  if(writable){
    try{game=readSave() ?? game;}catch{}
  }
}
readLatest();
let stage=game.stage,chosen=0,inspection=null;

async function updateSave(edit,focusOutcome=false){
  function commit(){
    readLatest();
    edit(game);
    if(writable){
      try{localStorage.setItem(saveKey,JSON.stringify(game));}catch{writable=false;}
    }
  }
  // Tabs share one v1 record. Hold the lock only for its read/edit/write.
  try{
    if(globalThis.navigator?.locks)await navigator.locks.request(saveKey,commit);
    else commit();
  }catch(error){
    if(error.name!=='SecurityError')throw error;
    commit();
  }
  chosen=0;inspection=null;render();
  if(focusOutcome && $('flightTools').hidden)$('outcome').focus();
}
function toStage(i){
  updateSave(data=>{data.stage=i;stage=i;});
}
function draw(){
  const level=levels[stage], path=game.logs[stage];
  if(inspection){
    const route=inspection.useAlt?inspection.report.alternative.actions:path;
    const at=inspection.step, state=run(level,route.slice(0,at));
    const next=at<route.length?flight(level,state,route[at]):null;
    paintFlight($('sky'),stage,state,next);
    return;
  }
  const state=run(level,path);
  const predicted=state.turn<level.winds.length?flight(level,state,state.flags?chosen:0):null;
  paintFlight($('sky'),stage,state,predicted);
}
function gapText(direction,gaps){
  if(!gaps.length)return '';
  const lo=Math.min(...gaps),hi=Math.max(...gaps);
  return '，'+gaps.length+' 只偏'+direction+' '+lo+(hi===lo?'':'–'+hi)+' 格';
}
function gateText(g){
  return '第 '+g.at+' 拍，高度 '+g.min+'–'+g.max+'：'+g.landed+' 只归巢'+gapText('高',g.above)+gapText('低',g.below)+'。';
}
function decisionText(r){
  const alt=r.alternative;
  if(!alt)return '穷举单拍及两拍调整后，没有找到能提高归巢数的另一条合法路线。';
  const changes=alt.changed.map(d=>'第 '+d.turn+' 拍把“'+actionNames[d.from]+'”换成“'+actionNames[d.to]+'”').join('，');
  return changes+'，其余拍照原样飞，归巢数会从 '+r.score+' 变为 '+alt.score+'。';
}
function showFrame(){
  const ins=inspection,level=levels[stage],alt=ins.report.alternative;
  const actions=ins.useAlt?alt.actions:game.logs[stage], at=ins.step;
  const state=run(level,actions.slice(0,at)), label=ins.useAlt?'对照路线':'实际路线';
  const shot=at===0?'起飞前':'第 '+at+' 拍后';
  const upcoming=level.gates.find(g=>g.at>at);
  $('targetLine').textContent=upcoming?'下处栖带 · 第 '+upcoming.at+' 拍，高度 '+upcoming.min+'–'+upcoming.max:'所有栖带已飞过';
  $('frameLabel').hidden=false;$('frameLabel').textContent='回放 · '+label+' · '+shot;
  $('scrub').max=actions.length;$('scrub').value=at;
  $('scrubLabel').textContent='回放进度 · '+shot;
  $('actualTrack').setAttribute('aria-pressed',String(!ins.useAlt));
  $('altTrack').setAttribute('aria-pressed',String(ins.useAlt));
  $('altTrack').hidden=!alt;
  const last=at?'本拍'+actionNames[actions[at-1]]+'。':'';
  $('frameText').textContent=label+' · '+last+'累计 '+count(state)+' 只归巢，余旗 '+state.flags+' 面。'+(at<actions.length?'下一拍'+actionNames[actions[at]]+'。':'已到终点。');
  const states=ins.useAlt?Debrief.frames(level,actions):ins.report.history;
  $('gatesReport').replaceChildren(...level.gates.map(g=>{const li=document.createElement('li');li.textContent=gateText(Debrief.gateResult(g,states));return li;}));
  draw();
}
function endReview(level,actions){
  if(!inspection)inspection={report:Debrief.report(level,actions),useAlt:false,step:actions.length};
  $('decision').textContent=decisionText(inspection.report);
  showFrame();
}
function render(){
  const l=levels[stage],path=game.logs[stage],s=run(l,path),done=s.turn===l.winds.length,landed=count(s);
  if(!s.flags)chosen=0;
  const predicted=done?null:flight(l,s,chosen);
  $('siteEnglish').textContent=l.en;$('siteTime').textContent=l.place+' · '+l.time;$('name').textContent=l.name;$('story').textContent=l.arrival;
  $('turn').textContent=done?'航程结束':'第 '+(s.turn+1)+' / '+l.winds.length+' 拍';
  $('clock').textContent=done?'日落':windNames[l.winds[s.turn]+1];$('tally').textContent=landed+' / '+l.goal;$('stock').textContent=s.flags+' 面';
  const target=l.gates.find(g=>g.at>s.turn);
  $('targetLine').textContent=target?'下处栖带 · 第 '+target.at+' 拍，高度 '+target.min+'–'+target.max:'所有栖带已飞过';
  if(!done)inspection=null;
  $('review').hidden=!done;$('frameLabel').hidden=!done;
  $('flightTools').hidden=done;$('ending').hidden=!done;$('undo').disabled=!s.turn;$('reset').disabled=!s.turn;
  [...$('atlas').children].forEach((b,i)=>{b.setAttribute('aria-current',i===stage);b.textContent=(i+1)+'  '+levels[i].name+(game.best[i]>=levels[i].goal?' ✓':'');});
  [...$('actions').children].forEach((b,i)=>{b.disabled=(!s.flags && !!i)||done;b.setAttribute('aria-pressed',i===chosen);});
  if(predicted){const min=Math.min(...predicted.birds.filter(b=>!b.roost).map(b=>b.y)), max=Math.max(...predicted.birds.filter(b=>!b.roost).map(b=>b.y));$('prediction').textContent='预览 · '+actionNames[chosen]+'，本拍 '+(count(predicted)-landed)+' 只归巢。'+(isFinite(min)?'空中高度 '+min+'–'+max+'。':'全群已入栖。');}
  if(done){const won=landed>=l.goal;$('outcome').textContent=won?'本关归巢成功':'未达归巢目标';$('last').textContent=won?l.close:'有 '+(l.birds.length-landed)+' 只掠过了栖带。撤回一拍，或重飞这段航程。';$('next').textContent=won && stage<2?'前往'+levels[stage+1].name:won?'再飞一次':'重新领航';}
  $('windline').textContent='各拍风序（按飞行先后）　'+l.winds.map(v=>windNames[v+1]).join(' · ');
  $('gateinfo').textContent='高度 0 为最高，12 为最低。'+l.gates.map(g=>'第 '+g.at+' 拍，高度 '+g.min+'–'+g.max+' 入栖').join('；')+'。';
  $('positions').textContent='在飞各鸟高度　'+(s.birds.filter(b=>!b.roost).map(b=>b.y).join('、')||'全部入栖');
  $('timeline').replaceChildren();if(!path.length){const e=document.createElement('li');e.className='empty';e.textContent='尚未起飞。';$('timeline').append(e);}
  path.forEach((a,i)=>{const el=document.createElement('li');el.textContent=(i+1)+' · '+actionNames[a];$('timeline').append(el);});
  if(done)endReview(l,path);else draw();
}
levels.forEach((l,i)=>{const b=document.createElement('button');b.onclick=()=>toStage(i);$('atlas').append(b);});
actionNames.forEach((name,i)=>{const b=document.createElement('button'),ic=document.createElement('span');ic.textContent=signs[i];ic.setAttribute('aria-hidden','true');b.append(ic,name);b.onclick=()=>{chosen=i;render();};$('actions').append(b);});
$('advance').onclick=()=>{
  const i=stage,action=chosen;
  updateSave(data=>{
    const level=levels[i],path=data.logs[i],state=run(level,path);
    if(state.turn===level.winds.length || (action && !state.flags))return;
    const next=flight(level,state,action);
    path.push(action);
    if(next.turn===level.winds.length)data.best[i]=Math.max(data.best[i],count(next));
  },true);
};
$('undo').onclick=()=>{
  const i=stage;
  updateSave(data=>{data.logs[i].pop();});
};
$('reset').onclick=()=>{
  const i=stage;
  updateSave(data=>{data.logs[i]=[];});
};
$('next').onclick=()=>{if(count(run(levels[stage],game.logs[stage]))>=levels[stage].goal && stage<2)toStage(stage+1);else $('reset').click();};
$('replayLink').onclick=()=>{$('scrub').focus();$('review').scrollIntoView({block:'nearest'});};
$('scrub').oninput=()=>{inspection.step=Number($('scrub').value);showFrame();};
$('actualTrack').onclick=()=>{inspection.useAlt=false;showFrame();};
$('altTrack').onclick=()=>{inspection.useAlt=true;showFrame();};
$('rulesBtn').onclick=()=>{const open=$('rules').hidden;$('rules').hidden=!open;$('rulesBtn').setAttribute('aria-expanded',open);};
$('export').onclick=()=>{const l=levels[stage],path=game.logs[stage],s=run(l,path);const lines=['暮鸟领航 · 飞行手记',l.place+' / '+l.name+' / '+l.time,''];path.forEach((a,i)=>{const at=run(l,path.slice(0,i+1));lines.push((i+1)+'　'+actionNames[a]+'　'+windNames[l.winds[i]+1]+'　累计归巢 '+count(at));});lines.push('','归巢 '+count(s)+' / 目标 '+l.goal+'；余旗 '+s.flags+'。');if(path.length){const rep=Debrief.report(l,path);lines.push('',...rep.gates.map(gateText));if(path.length===l.winds.length)lines.push(decisionText(rep));}
const a=document.createElement('a');const url=URL.createObjectURL(new Blob([lines.join('\n')],{type:'text/plain;charset=utf-8'}));a.href=url;a.download='暮鸟领航-'+l.name+'.txt';a.click();setTimeout(()=>URL.revokeObjectURL(url),5000);};
new ResizeObserver(draw).observe($('sky'));render();
