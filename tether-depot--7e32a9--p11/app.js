'use strict';
const $ = id => document.getElementById(id);
const canvas = $('plan');
const ctx = canvas.getContext('2d');
const rooms = Tether.scenarios;
const key = 'tether-depot-progress-v1';
let cleared = new Set();
try {
  const stored = JSON.parse(localStorage.getItem(key) || '[]');
  if (Array.isArray(stored)) cleared = new Set(stored.filter(i => Number.isInteger(i) && i >= 0 && i < rooms.length));
} catch {}
let index = 0;
let stage = rooms[0];
let history = [Tether.initial(stage)];
let moves = '';

function draw() {
  const state = history.at(-1);
  const size = Math.min(650/stage.width, 525/stage.height);
  const x0 = (720-stage.width*size)/2;
  const y0 = (600-stage.height*size)/2;
  const xy = i => [x0+(i%stage.width)*size,y0+Math.floor(i/stage.width)*size];
  const center = i => xy(i).map(n=>n+size/2);
  ctx.fillStyle='#0c110f';
  ctx.fillRect(0,0,720,600);
  for(let i=0;i<stage.width*stage.height;i++) {
    const [x,y] = xy(i);
    const wall = stage.walls.has(i);
    ctx.fillStyle=wall?'#3d4941':'#202c25';
    ctx.fillRect(x,y,size-2,size-2);
    if (wall) {
      ctx.fillStyle='#5a685b';
      ctx.fillRect(x+4,y+4,size-10,3);
    }
    if(stage.goals.has(i)) {
      ctx.strokeStyle='#8dc9ad';
      ctx.lineWidth=3;
      ctx.strokeRect(x+size*.2,y+size*.2,size*.6,size*.6);
      ctx.beginPath();ctx.moveTo(x+size*.2,y+size*.8);ctx.lineTo(x+size*.8,y+size*.2);ctx.stroke();
    }
  }
  ctx.lineJoin='round';ctx.lineCap='round';ctx.strokeStyle='#f3c468';ctx.lineWidth=8;
  ctx.beginPath();
  for(const [i,tile] of state.rope.entries()) {
    const [x,y] = center(tile);
    if(i)ctx.lineTo(x,y);else ctx.moveTo(x,y);
  }
  ctx.stroke();
  function disc(tile, radius, color) {
    ctx.fillStyle=color;ctx.beginPath();ctx.arc(...center(tile),size*radius,0,2*Math.PI);ctx.fill();
  }
  disc(stage.anchor,.16,'#f3c468');
  for(const crate of state.crates) {
    const [x,y] = xy(crate);
    ctx.fillStyle=stage.goals.has(crate)?'#79aa86':'#a36a44';
    ctx.fillRect(x+size*.22,y+size*.22,size*.56,size*.56);
    ctx.strokeStyle='#161c17';ctx.lineWidth=2;
    ctx.strokeRect(x+size*.26,y+size*.26,size*.48,size*.48);
    ctx.beginPath();ctx.moveTo(x+size*.26,y+size*.26);ctx.lineTo(x+size*.74,y+size*.74);ctx.stroke();
  }
  disc(state.player,.21,'#edecda');
  disc(state.player,.083,'#242e25');
  canvas.setAttribute('aria-label',stage.name+', '+state.crates.filter(i=>stage.goals.has(i)).length+' of '+state.crates.length+' crates loaded');
}

function render(message) {
  const state=history.at(-1);
  $('room').textContent=stage.name;
  $('moves').textContent=moves.length+' moves';
  $('progress').textContent=cleared.size+' / '+rooms.length+' cleared';
  const ropeSize=(state.rope.length-1)+' / '+stage.budget+' rope lengths';
  $('rope-size').textContent=ropeSize;
  $('board-rope-size').textContent=ropeSize;
  $('meter').replaceChildren(...Array.from({length:stage.budget},(_,i)=>{
    const mark=document.createElement('i');mark.classList.toggle('fill',i<state.rope.length-1);return mark;
  }));
  $('status').textContent=message || (state.won?'All crates loaded.':'Push each crate onto a loading mark.');
  $('undo').disabled=!moves;
  $('hint').disabled=state.won;
  $('next').hidden=!state.won || index===rooms.length-1;
  document.querySelectorAll('#rooms button').forEach((button,i)=>{
    button.setAttribute('aria-current',String(i===index));
    button.textContent=rooms[i].name+(cleared.has(i)?' ✓':'');
  });
  draw();
}

function finish(state) {
  if(!state.won)return;
  cleared.add(index);
  try { localStorage.setItem(key,JSON.stringify([...cleared])); } catch {}
}

function go(dir) {
  if (moves.length === Tether.MOVE_LIMIT) {
    render('Run limit reached. Share this replay, undo, or reset.');
    return;
  }
  const result=Tether.advance(stage,history.at(-1),dir);
  if(result.reason) {
    render({tether:'The cable is taut. Retrace or tighten its path.',crate:'The crate has no room to move.',wall:'The passage is blocked.',closed:'All crates loaded.'}[result.reason]);
    return;
  }
  history.push(result.state);
  moves+=dir;
  finish(result.state);
  render();
}

function select(i) {
  index=i; stage=rooms[i]; history=[Tether.initial(stage)]; moves='';
  $('replay').value='';
  render();
}
rooms.forEach((room,i)=>{
  const button=document.createElement('button');
  button.onclick=()=>select(i);
  $('rooms').append(button);
});
document.querySelectorAll('[data-dir]').forEach(button=>button.onclick=()=>go(button.dataset.dir));
$('undo').onclick=()=>{history.pop();moves=moves.slice(0,-1);render('Undid the last move.');};
$('reset').onclick=()=>select(index);
$('hint').onclick=()=>{
  try {
    const path=Tether.solve(stage,history.at(-1));
    render(path?'Try '+{U:'up',R:'right',D:'down',L:'left'}[path[0]]+' next.':'This position is blocked. Undo or reset.');
  } catch { render('Hint search reached its limit. Try undoing a few moves.'); }
};
$('next').onclick=()=>select(index+1);
$('copy').onclick=()=>{$('replay').value=Tether.encodeReplay(index,moves);};
$('load').onclick=()=>{
  try {
    const decoded=Tether.decodeReplay($('replay').value,index);
    const nextStage=rooms[decoded.index];
    const nextHistory=Tether.trace(nextStage,decoded.moves);
    index=decoded.index;
    stage=nextStage;
    history=nextHistory;
    moves=decoded.moves;
    const state=history.at(-1);
    finish(state);
    render(state.won?'Replay loaded. All crates delivered.':'Replay loaded.');
  } catch(error) { render(error.message); }
};
addEventListener('keydown',event=>{
  if(event.altKey||event.ctrlKey||event.metaKey||event.shiftKey||event.target.closest?.('textarea,input'))return;
  const direction={ArrowUp:'U',ArrowRight:'R',ArrowDown:'D',ArrowLeft:'L',w:'U',d:'R',s:'D',a:'L'}[event.key];
  if(direction){event.preventDefault();go(direction);}
});
render();
