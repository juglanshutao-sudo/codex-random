'use strict';
const $ = id => document.getElementById(id);
const saveKey = 'orchard.graft-table.v1';
const freshSeed = () => crypto.getRandomValues(new Uint32Array(1))[0];
let state, face, rot, frame=null, notice='', storageWarning='';
try {
  const raw = localStorage.getItem(saveKey);
  if(raw) {
    const saved=JSON.parse(raw);
    state=Graft.replay(saved.seed,saved.log);
    notice='已从上次的行动记录恢复果园。';
  }
} catch { notice='未能读取上次的果园。'; }
if(!state) state=Graft.start(1601);
function save() {
  try {localStorage.setItem(saveKey,JSON.stringify({seed:state.seed,log:state.log}));storageWarning='';}
  catch {storageWarning='当前浏览器无法保存进度。';}
}
function firstChoice() {
  face=Graft.pool(state)[0];rot=0;
  for(const f of Graft.pool(state)) {
    for(let r=0;r<4;r++) {
      if(Graft.placeable(state,f,r).length) {face=f;rot=r;return;}
    }
  }
}
function branch(face,mask) {
  let drawing='';
  for(let d=0;d<4;d++) {
    if(!(mask & 1<<d)) continue;
    drawing+='<g transform="rotate('+d*90+' 50 50)"><path d="M50 52Q46 40 51 27Q52 17 50 0" fill="none" stroke="#66523b" stroke-width="5"/><path d="M50 37Q42 34 38 27Q48 26 50 37M51 20Q57 9 63 11Q62 18 51 20" fill="#72825a" stroke="#465c45" stroke-width="1"/></g>';
  }
  if(face===0) {
    drawing+='<circle cx="50" cy="50" r="12" fill="#b29969" stroke="#5f543b" stroke-width="2"/><circle cx="50" cy="50" r="8" fill="none" stroke="#796142"/><circle cx="49" cy="49" r="4" fill="none" stroke="#796142"/>';
  } else if(face===1 || face===6) {
    drawing+='<path d="M46 52q-3-12-16-9q3 10 16 9" fill="#547348"/><path d="M47 51q5-10 14-11" fill="none" stroke="#645237" stroke-width="3"/><circle cx="49" cy="56" r="11" fill="#bd694c" stroke="#754b35" stroke-width="2"/><path d="M44 51q1-2 4-2" stroke="#f4cf9b" fill="none" stroke-width="2"/>';
    if(face===6) drawing+='<circle cx="61" cy="60" r="7" fill="#cf9656" stroke="#795a37" stroke-width="2"/>';
  } else {
    drawing+='<circle cx="50" cy="50" r="5" fill="#8e754e"/><path d="M50 52q-5 10-15 9q5-10 15-9" fill="#657d4a" stroke="#49663f"/>';
  }
  return '<svg viewBox="0 0 100 100" aria-hidden="true">'+drawing+'</svg>';
}
const pipPattern=['','4','08','048','0268','02468','023568'];
function pips(number) {
  return '<span class="pips" aria-hidden="true">'+Array.from({length:9},(_,i)=>'<i class="'+(pipPattern[number].includes(i)?'on':'')+'"></i>').join('')+'</span>';
}
function describe(move) {
  return !move?'尚未接枝。':move.rest?'养根，补充树液。':
    Graft.faces[move.face].name+' 接在 '+Graft.coord(move.pos)+'，顺时针 '+move.rot*90+'°。';
}
function render() {
  const s = frame===null ? state : Graft.replay(state.seed,state.log.slice(0,frame));
  const st=Graft.stats(s), season=Math.min(3,Math.floor(s.turn/3)), goal=Graft.goals[season];
  const finished=s.turn===12, viewing=frame!==null;
  $('seed').textContent='园号 '+s.seed;
  $('season').innerHTML='<span class="seasonName">'+Graft.seasons[season]+'季</span><span class="seasonDots">'+Graft.seasons.map((_,i)=>'<i class="'+(i<=season?'on':'')+'"></i>').join('')+'</span><span>'+(viewing?'复盘 · 第 '+frame+' 手':finished?'收成已结':'第 '+(s.turn+1)+' / 12 手')+'</span>';
  $('sap').textContent=s.sap+' / 5'; $('score').textContent=st.total;
  $('picking').hidden=finished || viewing;
  let available=[];
  if(!finished && !viewing) {
    const f=Graft.faces[face];
    $('dice').innerHTML=Graft.pool(s).map(n=>'<button class="die" data-face="'+n+'" aria-label="骰 '+n+'，'+Graft.faces[n].name+'" aria-pressed="'+(face===n)+'">'+pips(n)+'<span>'+Graft.faces[n].name+'</span></button>').join('');
    available=Graft.placeable(s,face,rot);
    $('sample').innerHTML=branch(face,Graft.rotate(f.mask,rot));
    $('name').textContent=f.name;
    $('cost').textContent='收 '+f.fruit+' 果 · 耗 '+f.sap+' 滴树液';
    $('hint').textContent=s.sap<f.sap?'树液不足，可换骰或养根。':available.length?(available.some(i=>s.board[i])?'点 + 接枝；橙圈可换枝。':'点园中 + 接枝（'+available.length+' 处）'):'此朝向无接点，可旋转或换骰。';
    $('rotate').setAttribute('aria-label','顺时针旋转 90 度，当前 '+rot*90+' 度');
  }
  $('board').innerHTML=s.board.map((tile,i)=>{
    const legal=available.includes(i),site=s.sites.includes(i);
    const name=tile?(tile.face?Graft.faces[tile.face].name:'砧木'):(legal?'可接枝':'空地');
    return '<button class="cell '+((tile?'occupied ':'')+(legal?'legal ':'')+(tile && legal?'renew':''))+'" data-pos="'+i+'" '+(legal?'':'disabled')+' aria-label="'+Graft.coord(i)+' '+name+(site?' 果圃':'')+(tile && legal?' 可换枝':'')+'">'+(site?'<span class="mark"></span>':'')+(tile?branch(tile.face,tile.mask)+(legal?'<span class="swap">换</span>':''):legal?'<span class="landing">+</span>':'')+'</button>';
  }).join('');
  $('goal').textContent=Graft.seasons[season]+' · '+goal.text; $('bonus').textContent='+'+goal.points+' 分';
  $('progress').style.width=Math.min(100,100*st[goal.key]/goal.quota)+'%';
  $('target').textContent=st[goal.key]+' / '+goal.quota+' '+goal.unit+' · '+(finished?(s.awards[3]?'已兑现':'已错过'):'第 '+((season+1)*3)+' 手结束时结算');
  const lines=[['果实',st.fruit],['果圃 · '+st.sites+' 座',st.sites*4],['回路 · '+st.cycles+' 环',st.cycles*3],['委托 · '+s.awards.filter(Boolean).length+' 季',st.contracts]];
  $('breakdown').innerHTML=lines.map(([a,b])=>'<div class="points"><dt>'+a+'</dt><dd>'+b+'</dd></div>').join('');
  $('end').hidden=!finished || viewing;
  if(finished) $('end').innerHTML='<strong>冬藏结算 · '+st.total+' 分</strong><p>'+s.awards.map((a,i)=>Graft.seasons[i]+' '+(a?'+'+a:'未达成')).join(' ／ ')+'</p>';
  $('review').disabled=state.turn===0 || viewing;
  $('reviewPanel').hidden=!viewing;
  if(viewing) {
    $('cursor').textContent=frame+' / '+state.turn;
    $('scrub').max=state.turn;$('scrub').value=frame;
    $('action').textContent=describe(s.log.at(-1));
  }
  $('status').textContent=(viewing?'正在回看第 '+frame+' 手。':notice || '从砧木出发，每季可接三手。')+' '+storageWarning;
}
function commit(move) {
  if(frame!==null || state.turn>=12) return;
  state=Graft.play(state,move);
  notice='第 '+state.turn+' 手 · '+describe(move);
  if(state.turn%3===0) notice+=' '+Graft.seasons[state.turn/3-1]+'季委托'+(state.awards.at(-1)?'完成。':'已错过。');
  firstChoice();save();render();
}
$('dice').onclick=e=>{
  const b=e.target.closest('button[data-face]');
  if(!b) return;
  face=Number(b.dataset.face);rot=0;render();$('dice').querySelector('[data-face="'+face+'"]').focus({preventScroll:true});
};
$('rotate').onclick=()=>{rot=(rot+1)%4;render();};
$('board').onclick=e=>{
  const b=e.target.closest('button.legal');
  if(!b)return;
  const pos=Number(b.dataset.pos);
  if(state.board[pos] && !confirm('换下这枝会扣除原有 '+Graft.faces[state.board[pos].face].fruit+' 果，另耗 1 滴树液。继续？')) return;
  commit({face,rot,pos});
  if(state.turn<12) $('dice').querySelector('[aria-pressed="true"]').focus({preventScroll:true});
};
$('rest').onclick=()=>commit({rest:true});
$('review').onclick=()=>{frame=state.turn;render();$('scrub').focus();};
$('scrub').oninput=()=>{frame=Number($('scrub').value);render();};
$('resume').onclick=()=>{frame=null;render();$('review').focus();};
function reset(seed) {
  if(state.turn>0 && !confirm('这将替换当前果园及其复盘记录。继续？')) return;
  state=Graft.start(seed);frame=null;notice='新一局已经开始。';firstChoice();save();render();
}
$('restart').onclick=()=>reset(state.seed);
$('new').onclick=()=>reset(freshSeed());
$('manual').querySelector('#calendar').innerHTML=Graft.goals.map((g,i)=>Graft.seasons[i]+'季 · '+g.text+'（+'+g.points+'）').join('<br>');
$('rules').onclick=()=>$('manual').showModal();$('close').onclick=()=>$('manual').close();
firstChoice();render();
