'use strict';
const $ = id => document.getElementById(id);
const saveKey = 'orchard.graft-table.v3', legacyKey = 'orchard.graft-table.v1';
const freshSeed = () => crypto.getRandomValues(new Uint32Array(1))[0];
let state, face, rot, frame=null, notice='', storageWarning='', draft=0;
let baseline=null, stale=false, busy=false, incoming=null;
let shared=!!navigator.locks, db=null, channel=null, pendingCheck=false;
function memoryWarning() {storageWarning='此页仅在内存中继续，请使用棋谱交接保存。';}
function oldValue(key) {
  try {return localStorage.getItem(key);} catch {return null;}
}
function openJournal() {
  return new Promise((resolve,reject)=>{
    const request=indexedDB.open('graft-table-journal',1);
    request.onupgradeneeded=()=>request.result.createObjectStore('saves');
    request.onsuccess=()=>resolve(request.result);
    request.onerror=()=>reject(request.error);
    request.onblocked=()=>reject(new Error('棋谱库暂时无法打开'));
  });
}
// The previous release used a localStorage snapshot. Consult it only if the journal is empty.
function currentRaw() {
  return new Promise((resolve,reject)=>{
    const req=db.transaction('saves','readonly').objectStore('saves').get('current');
    req.onsuccess=()=>resolve(req.result ?? oldValue(saveKey));
    req.onerror=()=>reject(req.error);
  });
}
function restore(raw) {
  const input=raw ?? oldValue(legacyKey);
  const restored=input ? Graft.decode(input) : Graft.start(1601);
  state=restored;baseline=raw;stale=false;
  notice=input?'已从上次的行动记录恢复果园。':'';
}
function becomeLocal() {
  shared=false;stale=false;memoryWarning();
}
async function initialize() {
  document.querySelector('main').inert=true;
  let raw=oldValue(saveKey);
  if(shared) {
    try {
      db=await openJournal();
      db.onversionchange=()=>{db.close();becomeLocal();render();};
      raw=await currentRaw();
    } catch {becomeLocal();}
  } else memoryWarning();
  try {restore(raw);}
  catch {state=Graft.start(1601);baseline=raw;notice='未能读取上次的果园。';}
  try {
    channel=new BroadcastChannel(saveKey);
    channel.onmessage=externalUpdate;
  } catch { /* A storage event also signals successful writes. */ }
  firstChoice();render();
  document.querySelector('main').inert=false;
  document.documentElement.dataset.ready='true';
  if(shared) await externalUpdate();
}
async function externalUpdate() {
  if(!shared || !db || !state) return;
  if(busy) {pendingCheck=true;return;}
  const observed=baseline;
  try {
    const raw=await currentRaw();
    if(busy) {pendingCheck=true;return;}
    if(baseline===observed && raw!==baseline) {stale=true;render();}
  } catch {becomeLocal();render();}
}
window.addEventListener('storage', e=>{
  if(e.key===saveKey || e.key===null) externalUpdate();
});
// IndexedDB serializes overlapping readwrite transactions from all renderer processes.
// Compare and replace the authoritative revision in one transaction; publish only after commit.
function replaceCurrent(expected,value) {
  return new Promise((resolve,reject)=>{
    const tx=db.transaction('saves','readwrite');
    const store=tx.objectStore('saves');
    const req=store.get('current');
    let applied=false;
    req.onsuccess=()=>{
      if((req.result ?? oldValue(saveKey))!==expected) return;
      store.put(value,'current');applied=true;
    };
    tx.oncomplete=()=>resolve(applied);
    tx.onabort=()=>reject(tx.error || new Error('棋谱事务中止'));
  });
}
async function write(next,message) {
  if(stale || busy) return false;
  busy=true;
  let applied=false;
  try {
    if(shared) {
      await navigator.locks.request(saveKey,async ()=>{
        const value=JSON.stringify({...JSON.parse(Graft.encode(next)),revision:crypto.randomUUID()});
        applied=await replaceCurrent(baseline,value);
        if(!applied) {stale=true;return;}
        baseline=value;
        try {localStorage.setItem(saveKey,value);}
        catch {storageWarning='棋谱已存入本机数据库，可使用棋谱交接备份。';}
        channel?.postMessage('saved');
      });
    } else applied=true;
  } catch {becomeLocal();applied=true;}
  finally {busy=false;}
  if(applied) {
    state=next;notice=message;frame=null;draft=0;firstChoice();
  }
  render();
  if(pendingCheck) {pendingCheck=false;await externalUpdate();}
  return applied;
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
function describe(move,before) {
  if(move?.rest && before) {
    const gain=Math.min(5-before.sap,2);
    return gain?'养根，补入 '+gain+' 滴树液。':'养根一手，树液已满（+0）。';
  }
  return !move?'尚未接枝。':move.rest?'养根，补充树液。':
    Graft.faces[move.face].name+' 接在 '+Graft.coord(move.pos)+'，顺时针 '+move.rot*90+'°。';
}
function render() {
  const s = frame===null ? state : Graft.replay(state.seed,state.log.slice(0,frame));
  const st=Graft.stats(s), season=Math.min(3,Math.floor(s.turn/3));
  const canChoose=frame===null && s.turn<12 && s.turn%3===0 && !stale;
  const offers=Graft.offers(s.seed,season);
  const which=canChoose?draft:Graft.choiceAt(s,season),goal=offers[which];
  const finished=s.turn===12, viewing=frame!==null;
  $('conflict').hidden=!stale;
  $('new').disabled=$('restart').disabled=stale;
  $('rest').disabled=stale;
  $('restGain').textContent=s.sap===5?'已满 +0':('+'+Math.min(2,5-s.sap)+' 树液');
  $('term').textContent='季节委托 · '+(canChoose?'本季首手签约':s.turn%3===0 && !finished?'待签约':'已签约');
  $('offers').hidden=!canChoose;
  $('offers').innerHTML=canChoose?offers.map((g,i)=>'<button data-contract="'+i+'" aria-pressed="'+(which===i)+'">'+g.text+' <b>+'+g.points+'</b></button>').join(''):'';
  $('calendar').innerHTML=Graft.seasons.map((name,i)=>'<p><b>'+name+'季</b> · '+Graft.offers(s.seed,i).map(g=>g.text+'（+'+g.points+'）').join(' 或 ')+'</p>').join('');
  $('seed').textContent='园号 '+s.seed;
  $('season').innerHTML='<span class="seasonName">'+Graft.seasons[season]+'季</span><span class="seasonDots">'+Graft.seasons.map((_,i)=>'<i class="'+(i<=season?'on':'')+'"></i>').join('')+'</span><span>'+(viewing?'复盘 · 第 '+frame+' 手':finished?'收成已结':'第 '+(s.turn+1)+' / 12 手')+'</span>';
  $('sap').textContent=s.sap+' / 5'; $('score').textContent=st.total;
  $('picking').hidden=finished || viewing;
  let available=[];
  if(!finished && !viewing) {
    const f=Graft.faces[face];
    $('dice').innerHTML=Graft.pool(s).map(n=>'<button class="die" data-face="'+n+'" aria-label="骰 '+n+'，'+Graft.faces[n].name+'" aria-pressed="'+(face===n)+'">'+pips(n)+'<span>'+Graft.faces[n].name+'</span></button>').join('');
    available=stale?[]:Graft.placeable(s,face,rot);
    $('sample').innerHTML=branch(face,Graft.rotate(f.mask,rot));
    $('name').textContent=f.name;
    const mask=Graft.rotate(f.mask,rot);
    const ports=['北','东','南','西'].filter((_,d)=>mask & 1<<d).join('');
    $('cost').textContent='收 '+f.fruit+' 果 · 耗 '+f.sap+' 滴 · '+ports+'口';
    $('hint').textContent=stale?'载入最新棋谱后可继续接枝。':s.sap<f.sap?'树液不足，可换骰或养根。':available.length?(available.some(i=>s.board[i])?'点 + 接枝；橙圈可换枝。':(s.turn===0?'从中央砧木旁的 + 接第一枝。':'点园中 + 接枝（'+available.length+' 处）')):'此朝向无接点，可旋转或换骰。';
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
  if(finished) {
    const receipts=s.awards.map((points,i)=>{
      const contract=Graft.offers(s.seed,i)[Graft.choiceAt(s,i)];
      return '<li><b>'+Graft.seasons[i]+'</b> '+contract.text+' <span>'+(points?'+'+points+' 分':'未达成')+'</span></li>';
    });
    $('end').innerHTML='<strong>冬藏结算 · '+st.total+' 分</strong><ul>'+receipts.join('')+'</ul>';
  }
  $('review').disabled=state.turn===0 || viewing;
  $('reviewPanel').hidden=!viewing;
  if(viewing) {
    $('cursor').textContent=frame+' / '+state.turn;
    $('scrub').max=state.turn;$('scrub').value=frame;
    $('action').textContent=describe(s.log.at(-1),s.turn?Graft.replay(s.seed,s.log.slice(0,-1)):null);
  }
  $('status').textContent=(viewing?'正在回看第 '+frame+' 手。':notice || '从砧木出发，每季可接三手。')+' '+storageWarning;
}
async function commit(move) {
  if(frame!==null || state.turn>=12 || stale || busy) return false;
  if(state.turn%3===0 && draft) move={...move,contract:draft};
  const next=Graft.play(state,move);
  let message='第 '+next.turn+' 手 · '+describe(move,state);
  if(next.turn%3===0) message+=' '+Graft.seasons[next.turn/3-1]+'季委托'+(next.awards.at(-1)?'完成。':'已错过。');
  return write(next,message);
}
$('offers').onclick=e=>{
  const b=e.target.closest('button[data-contract]');
  if(!b)return;
  draft=Number(b.dataset.contract);render();$('offers').children[draft].focus({preventScroll:true});
};
$('sync').onclick=async ()=>{
  let raw;
  try {raw=await currentRaw();}
  catch {becomeLocal();render();return;}
  try {restore(raw);frame=null;draft=0;firstChoice();notice='已载入其他标签的最新棋谱。';}
  catch {notice='共享棋谱损坏。可先交接当前页的原局。';}
  render();
};
$('dice').onclick=e=>{
  const b=e.target.closest('button[data-face]');
  if(!b) return;
  face=Number(b.dataset.face);rot=0;render();$('dice').querySelector('[data-face="'+face+'"]').focus({preventScroll:true});
};
$('rotate').onclick=()=>{rot=(rot+1)%4;render();};
$('board').onclick=async e=>{
  const b=e.target.closest('button.legal');
  if(!b)return;
  const pos=Number(b.dataset.pos);
  if(state.board[pos] && !confirm('换下这枝会扣除原有 '+Graft.faces[state.board[pos].face].fruit+' 果，另耗 1 滴树液。继续？')) return;
  const applied=await commit({face,rot,pos});
  if(applied && state.turn<12) $('dice').querySelector('[aria-pressed="true"]').focus({preventScroll:true});
};
$('rest').onclick=()=>commit({rest:true});
$('review').onclick=()=>{frame=state.turn;render();$('scrub').focus();};
$('scrub').oninput=()=>{frame=Number($('scrub').value);render();};
$('resume').onclick=()=>{frame=null;render();$('review').focus();};
function reset(seed) {
  if(state.turn>0 && !confirm('这将替换当前果园及其复盘记录。继续？')) return;
  return write(Graft.start(seed),'新一局已经开始。');
}
$('restart').onclick=()=>reset(state.seed);
$('new').onclick=()=>reset(freshSeed());
$('transfer').onclick=()=>{
  incoming=null;$('accept').hidden=true;$('receipt').textContent='';
  $('record').value=Graft.encode(state);$('handoff').showModal();
};
$('selectRecord').onclick=()=>{$('record').focus();$('record').select();};
$('record').oninput=()=>{incoming=null;$('accept').hidden=true;$('receipt').textContent='';};
$('inspect').onclick=()=>{
  incoming=null;$('accept').hidden=true;
  try {
    incoming=Graft.decode($('record').value);
    $('receipt').textContent='园号 '+incoming.seed+' · '+incoming.turn+' / 12 手 · '+Graft.stats(incoming).total+' 分';
    if(stale) $('receipt').textContent+='。请先载入最新棋谱。';
    else $('accept').hidden=false;
  } catch {$('receipt').textContent='棋谱核验失败，当前果园仍可继续。';}
};
$('accept').onclick=async ()=>{
  if(!incoming || stale || busy) return;
  if(state.turn && !confirm('接续核验过的棋谱，将替换当前果园。继续？')) return;
  if(await write(incoming,'交接完成，已接续棋谱。')) $('handoff').close();
  else {$('receipt').textContent='另一标签已更新。请先载入最新棋谱。';$('accept').hidden=true;}
};
$('dismiss').onclick=()=>$('handoff').close();
$('rules').onclick=()=>$('manual').showModal();$('close').onclick=()=>$('manual').close();
initialize();
