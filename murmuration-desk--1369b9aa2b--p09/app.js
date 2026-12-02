'use strict';
const {levels,run,flight,count}=Flock;
const $=id=>document.getElementById(id);
const actionNames=['随风','高杆','中杆','低杆'], signs=['·','↑','◆','↓'], windNames=['上行风','平风','下行风'];
const saveKey='murmuration.play.v1';
let stage=0,chosen=0,logs=levels.map(()=>[]),best=levels.map(()=>0);
function restore(){try{const data=JSON.parse(localStorage.getItem(saveKey));if(!data||!Array.isArray(data.logs))return;
  levels.forEach((l,i)=>{const steps=data.logs[i];if(!Array.isArray(steps)||steps.length>l.winds.length)return;run(l,steps);logs[i]=steps;});
  if(Number.isInteger(data.stage)&&levels[data.stage])stage=data.stage;
  if(Array.isArray(data.best))best=levels.map((l,i)=>Number.isInteger(data.best[i]) && data.best[i]>=0 && data.best[i]<=l.birds.length?data.best[i]:0);
}catch{}}
function save(){try{localStorage.setItem(saveKey,JSON.stringify({stage,logs,best}));}catch{}}
function toStage(i){stage=i;chosen=0;save();render();}
function draw(){const l=levels[stage],s=run(l,logs[stage]),n=s.turn<l.winds.length?flight(l,s,s.flags?chosen:0):null;paintFlight($('sky'),stage,s,n);}
function render(){
  const l=levels[stage],path=logs[stage],s=run(l,path),done=s.turn===l.winds.length,landed=count(s);
  if(!s.flags)chosen=0;
  const predicted=done?null:flight(l,s,chosen);
  $('siteEnglish').textContent=l.en;$('siteTime').textContent=l.place+' · '+l.time;$('name').textContent=l.name;$('story').textContent=l.arrival;
  $('turn').textContent=done?'航程结束':'第 '+(s.turn+1)+' / '+l.winds.length+' 拍';
  $('clock').textContent=done?'日落':windNames[l.winds[s.turn]+1];$('tally').textContent=landed+' / '+l.goal;$('stock').textContent=s.flags+' 面';
  $('flightTools').hidden=done;$('ending').hidden=!done;$('undo').disabled=!s.turn;$('reset').disabled=!s.turn;
  [...$('atlas').children].forEach((b,i)=>{b.setAttribute('aria-current',i===stage);b.textContent=(i+1)+'  '+levels[i].name+(best[i]>=levels[i].goal?' ✓':'');});
  [...$('actions').children].forEach((b,i)=>{b.disabled=(!s.flags && !!i)||done;b.setAttribute('aria-pressed',i===chosen);});
  if(predicted){const min=Math.min(...predicted.birds.filter(b=>!b.roost).map(b=>b.y)), max=Math.max(...predicted.birds.filter(b=>!b.roost).map(b=>b.y));$('prediction').textContent='预览 · '+actionNames[chosen]+'，本拍 '+(count(predicted)-landed)+' 只归巢。'+(isFinite(min)?'空中高度 '+min+'–'+max+'。':'全群已入栖。');}
  if(done){const won=landed>=l.goal;$('outcome').textContent=won?'本关归巢成功':'未达归巢目标';$('last').textContent=won?l.close:'有 '+(l.birds.length-landed)+' 只掠过了栖带。撤回一拍，或重飞这段航程。';$('next').textContent=won && stage<2?'前往'+levels[stage+1].name:won?'再飞一次':'重新领航';}
  $('windline').textContent='各拍风序（按飞行先后）　'+l.winds.map(v=>windNames[v+1]).join(' · ');
  $('gateinfo').textContent='高度 0 为最高，12 为最低。'+l.gates.map(g=>'第 '+g.at+' 拍，高度 '+g.min+'–'+g.max+' 入栖').join('；')+'。';
  $('positions').textContent='在飞各鸟高度　'+(s.birds.filter(b=>!b.roost).map(b=>b.y).join('、')||'全部入栖');
  $('timeline').replaceChildren();if(!path.length){const e=document.createElement('li');e.className='empty';e.textContent='尚未起飞。';$('timeline').append(e);}
  path.forEach((a,i)=>{const el=document.createElement('li');el.textContent=(i+1)+' · '+actionNames[a];$('timeline').append(el);});
  draw();
}
restore();
levels.forEach((l,i)=>{const b=document.createElement('button');b.onclick=()=>toStage(i);$('atlas').append(b);});
actionNames.forEach((name,i)=>{const b=document.createElement('button'),ic=document.createElement('span');ic.textContent=signs[i];ic.setAttribute('aria-hidden','true');b.append(ic,name);b.onclick=()=>{chosen=i;render();};$('actions').append(b);});
$('advance').onclick=()=>{logs[stage].push(chosen);const s=run(levels[stage],logs[stage]);if(s.turn===levels[stage].winds.length)best[stage]=Math.max(best[stage],count(s));chosen=0;save();render();if($('flightTools').hidden)$('next').focus();};
$('undo').onclick=()=>{logs[stage].pop();chosen=0;save();render();};
$('reset').onclick=()=>{logs[stage]=[];chosen=0;save();render();};
$('next').onclick=()=>{if(count(run(levels[stage],logs[stage]))>=levels[stage].goal && stage<2)toStage(stage+1);else $('reset').click();};
$('rulesBtn').onclick=()=>{const open=$('rules').hidden;$('rules').hidden=!open;$('rulesBtn').setAttribute('aria-expanded',open);};
$('export').onclick=()=>{const l=levels[stage],path=logs[stage],s=run(l,path);const lines=['暮鸟领航 · 飞行手记',l.place+' / '+l.name+' / '+l.time,''];path.forEach((a,i)=>{const at=run(l,path.slice(0,i+1));lines.push((i+1)+'　'+actionNames[a]+'　'+windNames[l.winds[i]+1]+'　累计归巢 '+count(at));});lines.push('','归巢 '+count(s)+' / 目标 '+l.goal+'；余旗 '+s.flags+'。');const a=document.createElement('a');const url=URL.createObjectURL(new Blob([lines.join('\n')],{type:'text/plain;charset=utf-8'}));a.href=url;a.download='暮鸟领航-'+l.name+'.txt';a.click();setTimeout(()=>URL.revokeObjectURL(url),5000);};
new ResizeObserver(draw).observe($('sky'));render();
