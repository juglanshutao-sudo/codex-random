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
function savedBests(data) {
  const valid=Array(CHAMBERS.length).fill(null);
  for(let i=0;i<valid.length;i++){
    const candidate=data?.best?.[i],replay=restoreRoute(i,candidate);
    if(!replay||!reached(i,replay.s))break;
    valid[i]=candidate;
  }
  return valid;
}
function persist(navigate=false) {
  try{
    const raw=localStorage.getItem(key);let data;
    try{data=JSON.parse(raw);}catch{/* A new save can replace malformed JSON. */}
    const current=savedBests(data);
    const merged=best.map((route,i)=>!route?current[i]:current[i] && current[i].length<=route.length?current[i]:route);
    const refreshed=merged.some((route,i)=>route!==best[i]);
    best=merged;
    const keepOther=!navigate && Number.isInteger(data?.stage) && data.stage!==stage &&
      data.stage>=0 && data.stage<best.length && unlocked(data.stage) && restoreRoute(data.stage,data.route);
    localStorage.setItem(key,JSON.stringify({stage:keepOther?data.stage:stage,route:keepOther?data.route:route,best}));
    if(refreshed)renderPath();
  }catch{/* Private or full storage still allows this session to play. */}
}
function unlocked(i){return i===0||Boolean(best[i-1]);}
function load() {
  state=startOf(0);
  try {
    const data=JSON.parse(localStorage.getItem(key));if(!data)return;
    best=savedBests(data);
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
function gateFeedback(i,group,mask) {
  const opened=[], closed=[];
  CHAMBERS[i].rows.forEach((row,y)=>[...row].forEach((tile,x)=>{
    if(!'ABC123'.includes(tile)||family(tile)!==group)return;
    (gateOpen(tile,mask)?opened:closed).push(`column ${x+1}, row ${y+1}`);
  }));
  const name=GardenArt.palette[group].name;
  const counts=[[opened,'open'],[closed,'closed']].filter(([items])=>items.length);
  const summary=counts.map(([items,word])=>`${items.length} ${items.length===1?'gate':'gates'} ${word}`).join(', ');
  const locations=counts.map(([items,word])=>`${word} at ${items.join(' and ')}`).join('. ');
  return {summary:`${name} plate · ${summary}.`, locations:`${name} gates. ${locations}.`};
}
function pad(n){return String(n).padStart(2,'0');}
function updateBoard(message='',changedFamily=null) {
  const info=CHAMBERS[stage];GardenArt.render(board,stage,info.rows,state);
  $('steps').textContent=pad(route.length);$('undo').disabled=!history.length;$('restart').disabled=!history.length;
  next.hidden=!reached(stage,state);
  const here=tileAt(stage,state.x,state.y);
  const group='abc'.includes(here)?family(here):changedFamily;
  const feedback=group===null?null:gateFeedback(stage,group,state.mask);
  $('notice').textContent=message||(feedback?feedback.summary:'');
  const around=Object.entries(dirs).map(([d,[dx,dy]])=>`${directionNames[d]} ${describe(tileAt(stage,state.x+dx,state.y+dy),state.mask)}`).join('. ');
  $('accessible-state').textContent=`${info.name}. Step ${route.length}. Column ${state.x+1}, row ${state.y+1}. On ${describe(here,state.mask)}. ${feedback?feedback.locations+' ':''}${around}.`;
  board.setAttribute('aria-label',`${info.name} board. Use arrow keys or W A S D to move. Z to undo.`);
}
function stageInfo() {
  const info=CHAMBERS[stage], words=info.name.split(' ');
  $('chapter').textContent=`Chamber ${pad(stage+1)} / ${pad(CHAMBERS.length)}`;
  $('title').replaceChildren(document.createTextNode(words[0]+' '));const em=document.createElement('em');em.textContent=words.slice(1).join(' ');$('title').append(em);
  $('lesson').textContent=info.lesson;
  GardenArt.icon($('goal-icon'),'flower');
  const layout=info.rows.join('');
  const rows=GardenArt.palette.flatMap((group,i)=>{
    if(!layout.includes('abc'[i]))return [];
    const row=document.createElement('tr'), label=document.createElement('th');
    label.scope='row';label.textContent=group.name;row.append(label);
    for(const kind of ['plate','gate','open']){
      const cell=row.insertCell(), canvas=document.createElement('canvas');
      canvas.width=canvas.height=32;canvas.setAttribute('aria-hidden','true');
      cell.append(canvas);GardenArt.icon(canvas,kind,i);
    }
    return [row];
  });
  $('families').replaceChildren(...rows);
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
  if(i!==stage||fresh){stage=i;route='';history=[];state=startOf(i);persist(true);}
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
  persist();updateBoard();
}
function undo(){
  if(!history.length)return;
  const old=state;state=history.pop();route=route.slice(0,-1);persist();
  if(old.mask!==state.mask){
    const group=family(tileAt(stage,old.x,old.y));
    updateBoard('Undone. '+gateFeedback(stage,group,state.mask).summary,group);
  }else updateBoard('Step undone.');
}
function restart(){if(!history.length)return;choose(stage,true);updateBoard('Chamber restarted.');}
function closeDialog(){if(dialog.open)dialog.close();}
function openDialog(markup) {const content=$('dialog-content');content.innerHTML=markup;if(!dialog.open)dialog.showModal();$('dismiss').focus();}
function walkJournal(i,path) {
  const replay=restoreRoute(i,path);
  if(!replay||!reached(i,replay.s))return null;
  const states=[...replay.states,replay.s];
  const stops=[0];
  for(let j=1;j<states.length;j++){
    if(states[j].mask!==states[j-1].mask)stops.push(j);
  }
  stops.push(path.length);
  return {states,stops,flips:stops.length-2};
}
function openStudy(i,path,goBack) {
  const journal=walkJournal(i,path);
  if(!journal)return;
  const info=CHAMBERS[i];
  openDialog(`<div class="smallcap">Walk study · ${info.name}</div><h2 id="dialog-title">Route journal</h2>
    <canvas class="study-board" id="study-board" width="384" height="236" role="img" aria-label="Recorded chamber state"></canvas>
    <div class="study-summary"><label for="study-range">Step <b id="study-step"></b></label><span id="study-flips"></span></div>
    <input id="study-range" type="range" min="0" max="${path.length}" step="1" value="0" aria-label="Recorded step">
    <p id="study-event" role="status"></p><div class="study-controls"><button id="previous-stop" class="secondary">← Previous stop</button><button id="next-stop" class="secondary">Next stop →</button></div>
    <p class="study-note">Stops mark plate entries and the moonflower. Use the slider to inspect any step.</p><button id="leave-study" class="primary">Back</button>`);
  const range=$('study-range');
  function show(j){
    const snapshot=journal.states[j],tile=tileAt(i,snapshot.x,snapshot.y);
    const flips=journal.stops.slice(1,-1).filter(k=>k<=j).length;
    GardenArt.render($('study-board'),i,info.rows,snapshot);
    const position=`Column ${snapshot.x+1}, row ${snapshot.y+1}.`;
    let event=j===0?'Start of the walk.':j===path.length?'Moonflower reached.':`Moved ${directionNames[path[j-1]].toLowerCase()}.`;
    if('abc'.includes(tile))event=gateFeedback(i,family(tile),snapshot.mask).summary;
    $('study-event').textContent=event;$('study-board').setAttribute('aria-label',`${info.name}. ${position} ${event}`);
    $('study-step').textContent=`${j} / ${path.length}`;$('study-flips').textContent=`${flips} of ${journal.flips} flips`;
    range.value=j;range.setAttribute('aria-valuetext',`Step ${j} of ${path.length}. ${position} ${event}`);
    $('previous-stop').disabled=j===0;$('next-stop').disabled=j===path.length;
  }
  range.oninput=()=>show(Number(range.value));
  $('previous-stop').onclick=()=>show(journal.stops.filter(j=>j<Number(range.value)).at(-1));
  $('next-stop').onclick=()=>show(journal.stops.find(j=>j>Number(range.value)));
  $('leave-study').onclick=goBack;show(0);range.focus();
}
function studyMetrics(i,path) {
  const journal=walkJournal(i,path), info=CHAMBERS[i];
  return `<table class="metrics"><caption>Chamber minima</caption><thead><tr><th></th><th>This walk</th><th>Fewest possible</th></tr></thead><tbody><tr><th>Steps</th><td>${path.length}</td><td>${info.shortestWalk}</td></tr><tr><th>Plate flips</th><td>${journal.flips}</td><td>${info.fewestFlips}</td></tr></tbody></table>`;
}
function showResult() {
  const final=stage===CHAMBERS.length-1;
  openDialog(`<div class="smallcap">Chamber ${pad(stage+1)} cleared</div><h2 id="dialog-title">${final?'The garden blooms.':'In bloom.'}</h2><p>${final?'All six moonflowers are awake. Return to any chamber to try a shorter path.':CHAMBERS[stage].name+' is in bloom. The next chamber is open.'}</p><div class="clear-count"><span>This walk <strong>${route.length}</strong></span><span>Personal best <strong>${best[stage].length}</strong></span></div>${studyMetrics(stage,route)}<div class="dialog-actions"><button id="forward" class="primary">${final?'Garden index':'Next chamber →'}</button><button id="again" class="secondary">Play again</button><button id="study" class="secondary">Study walk</button></div>`);
  $('study').onclick=()=>openStudy(stage,route,showResult);
  $('forward').onclick=()=>final?showIndex():choose(stage+1,true);$('again').onclick=()=>choose(stage,true);
}
function showIndex() {
  openDialog(`<div class="smallcap">${best.filter(Boolean).length} of ${best.length} in bloom</div><h2 id="dialog-title">Garden index</h2><div id="index-list"></div>`);
  for(const [i,ch] of CHAMBERS.entries()){const b=document.createElement('button');b.className='index-row';b.disabled=!unlocked(i);
    b.innerHTML=`<span>${pad(i+1)} &nbsp; ${ch.name}</span><small>${best[i]?`Best ${best[i].length} · Replay`:b.disabled?'Locked':i===stage?'In progress':'Open'}</small>`;
    b.onclick=()=>choose(i,Boolean(best[i]));
    const line=document.createElement('div');line.className='index-line';line.append(b);
    if(best[i]){
      const study=document.createElement('button');study.className='study-link';study.textContent='Study';
      study.setAttribute('aria-label','Study best walk for '+ch.name);study.onclick=()=>openStudy(i,best[i],showIndex);line.append(study);
    }
    $('index-list').append(line);}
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
