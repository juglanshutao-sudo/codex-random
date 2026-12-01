'use strict';
const $ = id => document.getElementById(id);
const dirs = {U:[0,-1],D:[0,1],L:[-1,0],R:[1,0]};
const directionNames = {U:'Up',D:'Down',L:'Left',R:'Right'};
const keyDirs = {ArrowUp:'U',ArrowDown:'D',ArrowLeft:'L',ArrowRight:'R',w:'U',s:'D',a:'L',d:'R'};
const key = 'latch-garden-book-v1';
let stage = 0, history = [], route = '', best = Array(CHAMBERS.length).fill(null), state;
const board = $('board'), dialog = $('dialog');
const next = document.createElement('button');next.id='continue';next.textContent='Clear result →';next.hidden=true;next.onclick=showResult;$('undo').before(next);

function startOf(i) {
  const rows=CHAMBERS[i].rows,y=rows.findIndex(row=>row.includes('S'));
  return {x:rows[y].indexOf('S'),y,mask:0,face:1};
}
function family(tile) { return 'abc'.includes(tile)?'abc'.indexOf(tile):'ABC'.includes(tile)?'ABC'.indexOf(tile):'123'.indexOf(tile); }
function gateOpen(tile,mask) { return Boolean(mask & (1<<family(tile))) !== '123'.includes(tile); }
function tileAt(i,x,y) {return CHAMBERS[i].rows[y]?.[x] || '#';}
function step(i,from,dir) {
  const delta=dirs[dir];if(!delta) return null;
  const x=from.x+delta[0],y=from.y+delta[1],tile=tileAt(i,x,y);
  if(tile==='#'||('ABC123'.includes(tile)&&!gateOpen(tile,from.mask)))return null;
  const mask='abc'.includes(tile)?from.mask^(1<<family(tile)):from.mask;
  return {x,y,mask,face:delta[0]||from.face};
}
function reached(i,s) {return tileAt(i,s.x,s.y)==='E';}
function restoreRoute(i,path) {
  if(typeof path!=='string'||!/^[UDLR]*$/.test(path))return null;
  let s=startOf(i);const states=[];
  for(const d of path) {if(reached(i,s))return null;const n=step(i,s,d);if(!n)return null;states.push(s);s=n;}
  return {s,states};
}
function persist() {try{localStorage.setItem(key,JSON.stringify({stage,route,best}));}catch{/* Private or full storage still allows this session to play. */}}
function unlocked(i){return i===0||Boolean(best[i-1]);}
function load() {
  state=startOf(0);
  try {
    const data=JSON.parse(localStorage.getItem(key));if(!data)return;
    for(let i=0;i<best.length;i++) {
      const candidate=data.best?.[i], replay=restoreRoute(i,candidate);
      if(!unlocked(i)||!replay||!reached(i,replay.s))break;
      best[i]=candidate;
    }
    if(Number.isInteger(data.stage)&&data.stage>=0&&data.stage<best.length&&unlocked(data.stage)){
      stage=data.stage;state=startOf(stage);
      const progress=restoreRoute(stage,data.route);if(progress) {state=progress.s;history=progress.states;route=data.route;}
    }
  } catch {/* Ignore a malformed save. */}
}
function describe(tile,mask) {
  if(tile==='#')return 'garden edge';if(tile==='E')return 'moonflower';
  if('abc'.includes(tile))return GardenArt.palette[family(tile)].name+' plate';
  if('ABC123'.includes(tile))return GardenArt.palette[family(tile)].name+' gate, '+(gateOpen(tile,mask)?'open':'closed');
  return 'stone';
}
function pad(n){return String(n).padStart(2,'0');}
function updateBoard(message='') {
  const info=CHAMBERS[stage];GardenArt.render(board,stage,info.rows,state);
  $('steps').textContent=pad(route.length);$('undo').disabled=!history.length;$('restart').disabled=!history.length;
  next.hidden=!reached(stage,state);$('notice').textContent=message;
  const around=Object.entries(dirs).map(([d,[dx,dy]])=>`${directionNames[d]} ${describe(tileAt(stage,state.x+dx,state.y+dy),state.mask)}`).join('. ');
  $('accessible-state').textContent=`${info.name}. Step ${route.length}. Column ${state.x+1}, row ${state.y+1}. ${around}.`;
  board.setAttribute('aria-label',`${info.name} board. Use arrow keys or W A S D to move. Z to undo.`);
}
function stageInfo() {
  const info=CHAMBERS[stage], words=info.name.split(' ');
  $('chapter').textContent=`Chamber ${pad(stage+1)} / ${pad(CHAMBERS.length)}`;
  $('title').replaceChildren(document.createTextNode(words[0]+' '));const em=document.createElement('em');em.textContent=words.slice(1).join(' ');$('title').append(em);
  $('lesson').textContent=info.lesson;
  const mainFamily=Math.max(0,...Array.from(info.rows.join('')).filter(t=>'abc'.includes(t)).map(family));
  $('plate-label').textContent=GardenArt.palette[mainFamily].name+' plate';
  for(const c of document.querySelectorAll('[data-icon]')){GardenArt.icon(c,c.dataset.icon,mainFamily);c.setAttribute('aria-hidden','true');}
  renderPath();updateBoard();
}
function renderPath() {
  $('progress').textContent=`${best.filter(Boolean).length} of ${best.length} in bloom`;
  const buttons=CHAMBERS.map((ch,i)=>{const b=document.createElement('button');
    b.className='stop'+(i===stage?' current':best[i]?' done':'');b.disabled=!unlocked(i);if(i===stage)b.setAttribute('aria-current','step');
    const status=best[i]?`best ${best[i].length} steps`:b.disabled?'locked':'open';b.title=`${ch.name} · ${status}`;b.setAttribute('aria-label',`Chamber ${i+1}, ${ch.name}, ${status}`);
    const num=document.createElement('span');num.className='num';num.textContent=best[i]&&i!==stage?'✓':pad(i+1);
    const label=document.createElement('span');label.className='stop-name';label.textContent=ch.name;b.append(num,label);b.onclick=()=>choose(i);return b;});
  $('trail').replaceChildren(...buttons);
}
function choose(i,fresh=false) {
  if(!unlocked(i))return;closeDialog();
  if(i!==stage||fresh){stage=i;route='';history=[];state=startOf(i);persist();}
  stageInfo();board.focus({preventScroll:true});
}
function move(dir) {
  if(dialog.open||reached(stage,state))return;
  const after=step(stage,state,dir);
  if(!after){const [dx,dy]=dirs[dir],t=tileAt(stage,state.x+dx,state.y+dy);updateBoard(t==='#'?'Garden edge.':GardenArt.palette[family(t)].name+' gate is closed.');return;}
  history.push(state);route+=dir;state=after;const t=tileAt(stage,after.x,after.y);
  if(reached(stage,state)){
    if(!best[stage]||route.length<best[stage].length)best[stage]=route;
    persist();renderPath();updateBoard('Moonflower reached.');showResult();return;
  }
  persist();updateBoard('abc'.includes(t)?GardenArt.palette[family(t)].name+' gates flipped.':'');
}
function undo(){if(!history.length)return;state=history.pop();route=route.slice(0,-1);persist();updateBoard('Step undone.');}
function restart(){if(!history.length)return;choose(stage,true);updateBoard('Chamber restarted.');}
function closeDialog(){if(dialog.open)dialog.close();}
function openDialog(markup) {const content=$('dialog-content');content.innerHTML=markup;if(!dialog.open)dialog.showModal();$('dismiss').focus();}
function showResult() {
  const final=stage===CHAMBERS.length-1;
  openDialog(`<div class="smallcap">Chamber ${pad(stage+1)} cleared</div><h2 id="dialog-title">${final?'The garden blooms.':'In bloom.'}</h2><p>${final?'All six moonflowers are awake. Return to any chamber to try a shorter path.':CHAMBERS[stage].name+' is in bloom. The next chamber is open.'}</p><div class="clear-count"><span>This walk <strong>${route.length}</strong></span><span>Personal best <strong>${best[stage].length}</strong></span></div><div class="dialog-actions"><button id="forward" class="primary">${final?'Garden index':'Next chamber →'}</button><button id="again" class="secondary">Play again</button></div>`);
  $('forward').onclick=()=>final?showIndex():choose(stage+1,true);$('again').onclick=()=>choose(stage,true);
}
function showIndex() {
  openDialog(`<div class="smallcap">${best.filter(Boolean).length} of ${best.length} in bloom</div><h2 id="dialog-title">Garden index</h2><div id="index-list"></div>`);
  for(const [i,ch] of CHAMBERS.entries()){const b=document.createElement('button');b.className='index-row';b.disabled=!unlocked(i);
    b.innerHTML=`<span>${pad(i+1)} &nbsp; ${ch.name}</span><small>${best[i]?`Best ${best[i].length} · Replay`:b.disabled?'Locked':i===stage?'In progress':'Open'}</small>`;
    b.onclick=()=>choose(i,Boolean(best[i]));$('index-list').append(b);}
}
function showHelp(){
  openDialog(`<div class="smallcap">How to play</div><h2 id="dialog-title">Field guide</h2><p>Guide the lantern keeper to the pale moonflower. Move one stone at a time. You can pause to plan every step.</p><div class="guide-rows">${GardenArt.palette.map((p,i)=>`<div class="guide-row"><canvas data-guide="plate" data-family="${i}" width="32" height="32"></canvas><canvas data-guide="gate" data-family="${i}" width="32" height="32"></canvas><b>${p.name}</b> plate and thorn gate</div>`).join('')}</div><p>Stepping onto a plate flips every gate with its mark. The gates stay that way when you leave. Open gates have a clear middle. Return to a plate to switch them again.</p><p>Use arrows, WASD, the touch arrows, or tap a neighboring stone. Undo with Z and restart with R. Chamber progress and personal bests save in this browser.</p><div class="dialog-actions"><button class="primary" id="back-play">Return to garden</button></div>`);
  for(const c of document.querySelectorAll('[data-guide]')){GardenArt.icon(c,c.dataset.guide,Number(c.dataset.family));c.setAttribute('aria-hidden','true');}
  $('back-play').onclick=closeDialog;
}
function emblem(){const c=$('seal').getContext('2d');c.lineWidth=2;c.strokeStyle='#344d3e';c.fillStyle='#344d3e';
  for(const [x,y,tip] of [[18,37,5],[25,35,24],[33,34,40]]){
    c.beginPath();c.moveTo(28,49);c.quadraticCurveTo(x,40,tip+5,y-16);c.stroke();
    for(let j=0;j<3;j++){const t=j/4,xx=tip+6+(x-tip)*t,yy=y-14+j*5;c.beginPath();c.ellipse(xx-2,yy,3,1.5,.55,0,7);c.ellipse(xx+2,yy-2,3,1.5,-.65,0,7);c.fill();}
  }
  c.fillStyle='#a25b57';for(let i=0;i<5;i++){const a=i*Math.PI*2/5;c.beginPath();c.ellipse(28+4*Math.cos(a),14+4*Math.sin(a),3,2,a,0,7);c.fill();}c.fillStyle='#dab078';c.fillRect(27,13,3,3);
}
$('help').onclick=showHelp;$('index').onclick=showIndex;$('dismiss').onclick=closeDialog;
dialog.onclick=e=>{if(e.target===dialog)closeDialog();};
$('undo').onclick=undo;$('restart').onclick=restart;
for(const button of document.querySelectorAll('[data-dir]'))button.onclick=()=>move(button.dataset.dir);
board.addEventListener('click',e=>{board.focus({preventScroll:true});const p=GardenArt.cellAt(board,e.clientX,e.clientY);
  const d=Object.keys(dirs).find(k=>state.x+dirs[k][0]===p.x&&state.y+dirs[k][1]===p.y);if(d)move(d);else if(!reached(stage,state))updateBoard('Choose a neighboring stone.');});
window.addEventListener('keydown',e=>{
  if(dialog.open||e.defaultPrevented||e.altKey||e.ctrlKey||e.metaKey)return;
  const k=e.key.length===1?e.key.toLowerCase():e.key;
  if(keyDirs[k]){e.preventDefault();if(!e.repeat)move(keyDirs[k]);}
  else if(k==='z'||k==='r'){e.preventDefault();if(!e.repeat)(k==='z'?undo:restart)();}
});
load();emblem();stageInfo();if(reached(stage,state))showResult();
