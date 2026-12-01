import {directions, fruit, replay, solve, tilt, won} from './engine.mjs';
import {levels} from './levels.mjs';
import {icon, symbols} from './icons.mjs';

const $ = id => document.getElementById(id);
const storeKey = 'tilt-orchard-campaign-v1';
const washes = ['#ecd2ac','#e7dbae','#dfcfe0'];
const rims = ['#884b37','#796033','#745476'];
const blank = () => ({version:1, selected:0, attempts:levels.map(()=>''), best:levels.map(()=>null)});
function readSave() {
  const data=blank();
  try {
    const raw=JSON.parse(localStorage.getItem(storeKey));
    if(raw?.version!==1) return data;
    if(Number.isInteger(raw.selected) && levels[raw.selected]) data.selected=raw.selected;
    levels.forEach((level,i)=>{
      const attempt=raw.attempts?.[i], best=raw.best?.[i];
      if(replay(level,attempt,level.budget)) data.attempts[i]=attempt;
      const result=replay(level,best,level.budget);
      if(result && won(result.at(-1))) data.best[i]=best;
    });
  } catch { /* Old or unavailable storage starts a new session. */ }
  return data;
}
const data=readSave();
let saveFailed=false;
function persist() {
  try {localStorage.setItem(storeKey,JSON.stringify(data));saveFailed=false;} catch {saveFailed=true;}
}
let level, states, viewer=null, note=null;
const coord=(pos,b=level)=>String.fromCharCode(65+pos%b.width)+(Math.floor(pos/b.width)+1);
const active=()=>states.at(-1);
const route=()=>data.attempts[data.selected];
const pad=n=>String(n).padStart(2,'0');
const action=(label,handler,cls='light',disabled=false)=>{
  const btn=document.createElement('button');btn.textContent=label;btn.className=cls;btn.disabled=disabled;
  btn.addEventListener('click',handler);$('actions').append(btn);return btn;
};
function selectPlot(n) {
  viewer=null;note=null;data.selected=n;level=levels[n];
  states=replay(level,route(),level.budget);persist();
  $('plot-number').textContent='Plot '+pad(n+1)+' / '+pad(levels.length);
  $('plot-title').textContent=level.name;$('par').textContent=level.par;
  const board=$('board');board.style.setProperty('--w',level.width);board.style.setProperty('--h',level.height);
  board.replaceChildren();
  const floor=document.createElement('div');floor.className='floor';floor.setAttribute('aria-hidden','true');
  for(let pos=0;pos<level.cells.length;pos++){
    const cell=document.createElement('div');cell.className='cell'+((Math.floor(pos/level.width)+pos%level.width)%2?' alt':'');
    if(level.cells[pos]==='#') {cell.classList.add('hedge');cell.innerHTML=icon('hedge');}
    const id=level.goals.indexOf(pos);
    if(id>=0){
      cell.classList.add('goal');cell.dataset.fruit=id;
      cell.style.setProperty('--wash',washes[id]);cell.style.setProperty('--rim',rims[id]);
      cell.innerHTML=icon('basket','basket')+icon(fruit[id].toLowerCase(),'mini')+'<span class="check"></span>';
    }
    floor.append(cell);
  }
  const pieces=document.createElement('div');pieces.className='pieces';pieces.setAttribute('aria-hidden','true');
  for(const id of level.start.keys()){
    const p=document.createElement('div');p.className='piece';p.dataset.fruit=id;p.innerHTML=icon(fruit[id].toLowerCase());pieces.append(p);
  }
  board.append(floor,pieces);
  render();
}
const translation=pos=>'translate('+(100*(pos%level.width))+'%, '+(100*Math.floor(pos/level.width))+'%)';
function positionBoard(positions, motion) {
  const pieces=$('board').querySelectorAll('.piece');
  pieces.forEach((node,id)=>{
    node.getAnimations().forEach(anim=>anim.cancel());
    const pos=positions[id], end=pos>=0?pos:level.goals[id];
    const transform=translation(end);
    node.style.transform=transform;node.style.opacity=pos<0?'0':'1';
    if(motion && motion.from[id]>=0 && motion.from[id]!==pos && !matchMedia('(prefers-reduced-motion: reduce)').matches){
      const start=translation(motion.from[id]);
      const frames=pos>=0?[{transform:start,opacity:1},{transform,opacity:1}]:
        [{transform:start,opacity:1},{transform,opacity:1,offset:.83},{transform,opacity:0}];
      node.animate(frames,{duration:pos>=0?230:290,easing:'ease-out'});
    }
  });
  $('board').querySelectorAll('.goal').forEach(cell=>{
    const done=positions[Number(cell.dataset.fruit)]<0;
    cell.classList.toggle('done',done);cell.querySelector('.check').textContent=done?'✓':'';
  });
  const hedges=Array.from(level.cells,(c,i)=>c==='#'?coord(i):null).filter(Boolean).join(', ');
  $('board').setAttribute('aria-label',level.name+', '+level.width+' columns, '+level.height+' rows. '+positions.map((p,i)=>fruit[i]+(p<0?' harvested':' at '+coord(p)+', basket '+coord(level.goals[i]))).join('. '));
  $('board-details').textContent='Columns begin at A on the left. Row 1 is at the top. Hedges at '+hedges+'. Use arrow keys or the tilt buttons.';
}
function message(title,body){
  const heading=document.createElement('strong');heading.textContent=title;
  const p=document.createElement('p');p.textContent=body+ (saveFailed?' Browser storage is unavailable. This session can still be played.':'');
  $('feedback').replaceChildren(heading,p);
}
function render(motion=null) {
  const positions=viewer?viewer.states[viewer.index]:active();
  const used=viewer?viewer.index:route().length, remaining=level.budget-used;
  const total=positions.length, collected=positions.filter(p=>p<0).length;
  positionBoard(positions,motion);
  $('left').textContent=remaining;$('count').innerHTML=collected+'<small> / '+total+'</small>';
  $('harvest-list').innerHTML=positions.map((p,i)=>'<span class="fruit-key'+(p<0?' done':'')+'">'+icon(fruit[i].toLowerCase())+fruit[i]+(p<0?' ✓':'')+'</span>').join('');
  document.querySelectorAll('[data-dir]').forEach(b=>b.disabled=!!viewer || won(positions) || !remaining);
  $('undo').disabled=!!viewer || !used;$('replay').disabled=!!viewer || !used;
  $('restart').disabled=!!viewer || !used;$('hint').disabled=!!viewer || won(positions) || !remaining;
  $('actions').replaceChildren();
  if(viewer) {
    const dir=viewer.route[viewer.index-1];
    message('Route replay · '+viewer.index+' / '+viewer.route.length,dir?'Tilt '+directions[dir].name+' '+directions[dir].arrow:'Starting positions');
    action('Previous',()=>stepReplay(-1),'light',!viewer.index);
    action('Next tilt',()=>stepReplay(1),'light',viewer.index>=viewer.route.length);
    action('Return to play',closeReplay,'action');
  } else if(won(positions)){
    const finished=data.best.filter(Boolean).length===levels.length;
    message(finished?'Season complete':'Plot harvested',used+' tilts used · par '+level.par+'. '+(finished?'All eight plots are in the ledger.':used===level.par?'You found a shortest route.':'Your route is saved in the atlas.'));
    const next=levels.findIndex((_,i)=>i>data.selected && !data.best[i]);
    action(finished?'Open plot atlas':'Next plot',finished?atlas:()=>selectPlot(next===-1?levels.findIndex((_,i)=>!data.best[i]):next),'action');
    action('Replay harvest',()=>openReplay(route()));
  } else if(!remaining){
    message('Out of tilts','Undo the last tilt to try a different route, or restart this plot.');action('Undo last tilt',undo,'action');
  } else if(note){message(note[0],note[1]);}
  else if(used){message('Tilt '+used+' · '+directions[route().at(-1)].name,remaining+' tilts left. '+collected+' of '+total+' fruit harvested.');}
  else {message('Field note',level.note);}
}
function move(dir) {
  if(viewer || won(active()) || route().length>=level.budget) return;
  const from=active(), out=tilt(level,from,dir);
  if(!out.changed){note=['Blocked tilt','Nothing can move '+directions[dir].name+'. Your tilt budget stays at '+(level.budget-route().length)+'.'];render();return;}
  note=null;states.push(out.next);data.attempts[data.selected]+=dir;
  if(won(out.next) && (data.best[data.selected]===null || route().length<data.best[data.selected].length)) data.best[data.selected]=route();
  persist();render({from});
}
function undo() {
  if(viewer || !route().length) return;
  data.attempts[data.selected]=route().slice(0,-1);states.pop();note=['Tilt undone','The previous positions and tilt budget are restored.'];persist();render();
}
function restart(){
  if(viewer || !route().length) return;
  data.attempts[data.selected]='';selectPlot(data.selected);
}
function hint() {
  if(viewer || won(active()) || route().length>=level.budget) return;
  const solution=solve(level,active(),level.budget-route().length).path;
  note=solution?['Try tilting '+directions[solution[0]].name+' '+directions[solution[0]].arrow,
    'A harvest is possible in '+solution.length+' more '+(solution.length===1?'tilt.':'tilts.')]:
    ['Retrace a tilt','This position has no route within the remaining budget. Undo or restart to find another line.'];
  render();
}
function openReplay(record) {
  if(typeof record!=='string' || !record.length) return;
  viewer={route:record,index:0,states:replay(level,record,level.budget)};
  render();
}
function stepReplay(amount){
  if(!viewer) return;
  const from=viewer.states[viewer.index];viewer.index=Math.max(0,Math.min(viewer.route.length,viewer.index+amount));render(amount>0?{from}:null);
}
function closeReplay(){viewer=null;render();}
const dialog=$('dialog');
function openDialog(title,content){$('dialog-title').textContent=title;$('dialog-body').innerHTML=content;dialog.showModal();}
function atlas(){
  openDialog('Plot atlas','<p class="dialog-text">'+data.best.filter(Boolean).length+' of 8 harvested · Choose a plot to play or revisit.</p><div class="atlas-list"></div>');
  levels.forEach((b,i)=>{
    const btn=document.createElement('button');
    btn.innerHTML='<b>'+pad(i+1)+'</b><span>'+b.name+'</span><small>'+(data.best[i]?'✓ Best '+data.best[i].length:data.attempts[i]?'In progress':'Par '+b.par)+'</small>';
    btn.onclick=()=>{dialog.close();selectPlot(i);};$('dialog-body').querySelector('.atlas-list').append(btn);
  });
}
function rules(){
  openDialog('Field guide','<ol class="rule-list"><li>Tilt once to send every loose fruit pip sliding in the same direction. The edge, a hedge, or another stopped pip will hold it in place.</li><li>A pip drops into its own basket as soon as it crosses the cell. Pips glide across other baskets. Harvested pips leave the board.</li><li>Gather all the pips before the tilt budget runs out. A blocked tilt costs nothing. Par is the shortest possible route.</li></ol><p class="dialog-text">Use the arrow keys, WASD, the direction pad, or swipe the board. Press <kbd>Z</kbd> to undo, <kbd>R</kbd> to restart, or <kbd>H</kbd> for a hint. Replay walks through your route one tilt at a time.</p><p class="dialog-text">The plot atlas remembers your progress and best harvest in this browser.</p>');
}
$('symbols').innerHTML=symbols;$('brand-mark').innerHTML=icon('mark');$('atlas').innerHTML=icon('grid')+'Plot atlas';$('rules').innerHTML=icon('book')+'Field guide';
$('atlas').onclick=atlas;$('rules').onclick=rules;$('close').onclick=()=>dialog.close();
$('hint').onclick=hint;$('undo').onclick=undo;$('restart').onclick=restart;$('replay').onclick=()=>openReplay(route());
document.querySelectorAll('[data-dir]').forEach(btn=>{
  // Chromium can suppress the compatibility click on the first tap after a
  // board swipe. Complete touch tilts on release; keep native click for
  // keyboard activation, assistive technology and mouse input.
  let touchWasHandled=false;
  btn.addEventListener('pointerdown',()=>{touchWasHandled=false;});
  btn.addEventListener('pointerup',e=>{
    if(e.pointerType!=='touch' || !e.isPrimary) return;
    const rect=btn.getBoundingClientRect();
    if(e.clientX<rect.left || e.clientX>rect.right || e.clientY<rect.top || e.clientY>rect.bottom) return;
    touchWasHandled=true;move(btn.dataset.dir);
  });
  btn.onclick=e=>{if(!touchWasHandled || e.detail===0) move(btn.dataset.dir);touchWasHandled=false;};
});
const bindings={ArrowUp:'U',ArrowRight:'R',ArrowDown:'D',ArrowLeft:'L',w:'U',d:'R',s:'D',a:'L'};
document.addEventListener('keydown',e=>{
  if(dialog.open || e.ctrlKey || e.metaKey || e.altKey || e.isComposing) return;
  const key=e.key.length===1?e.key.toLowerCase():e.key;
  if(viewer){
    if(['Escape','ArrowLeft','ArrowRight'].includes(key)){e.preventDefault();if(key==='Escape')closeReplay();else stepReplay(key==='ArrowLeft'?-1:1);}
    return;
  }
  if(bindings[key]) {e.preventDefault();if(!e.repeat) move(bindings[key]);}
  else if(!e.repeat){if(key==='z')undo();if(key==='r')restart();if(key==='h')hint();}
});
let gesture=null;
$('board').addEventListener('pointerdown',e=>{
  if(!e.isPrimary || e.button!==0) return;
  gesture={id:e.pointerId,x:e.clientX,y:e.clientY};$('board').setPointerCapture(e.pointerId);
});
$('board').addEventListener('pointercancel',()=>{gesture=null;});
$('board').addEventListener('pointerup',e=>{
  if(!gesture || gesture.id!==e.pointerId) return;
  const dx=e.clientX-gesture.x,dy=e.clientY-gesture.y;gesture=null;
  if(Math.max(Math.abs(dx),Math.abs(dy))<18) return;
  move(Math.abs(dx)>Math.abs(dy)?dx>0?'R':'L':dy>0?'D':'U');
});
selectPlot(data.selected);
