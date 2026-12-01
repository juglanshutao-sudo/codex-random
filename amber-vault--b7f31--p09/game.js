(function () {
'use strict';
const engine=VaultEngine, art=VaultArt, rooms=VaultChambers.map(engine.build);
const $=id=>document.getElementById(id), board=$('board'), dialog=$('dialog');
const key='amber-vault.cabinet.v1';
const blank=()=>({selected:0,runs:rooms.map(()=>''),bests:rooms.map(()=>null)});
function playback(room,tape) {
  const states=[engine.initial(room)];
  if(typeof tape==='string' && tape.length<=room.limit) {
    for (const d of tape) {
      const previous=states.at(-1),next=engine.step(room,previous,d);
      if(next===previous)break;
      states.push(next);
    }
  }
  return states;
}
function load() {
  const fresh=blank();
  try {
    const saved=JSON.parse(localStorage.getItem(key));
    if(!saved || !Array.isArray(saved.runs) || !Array.isArray(saved.bests))return fresh;
    fresh.selected=Number.isInteger(saved.selected)&&rooms[saved.selected]?saved.selected:0;
    rooms.forEach((r,i)=>{
      const tape=saved.runs[i], states=playback(r,tape);
      if(typeof tape==='string'&&states.length===tape.length+1)fresh.runs[i]=tape;
      const best=saved.bests[i];
      if(typeof best==='string' && playback(r,best).at(-1).status==='won' && playback(r,best).length===best.length+1)fresh.bests[i]=best;
    });
  }catch{}
  return fresh;
}
let save=load(), idx=save.selected, room=rooms[idx], states=playback(room,save.runs[idx]), message='',diskOK=true;
const state=()=>states.at(-1), pad=n=>String(n).padStart(2,'0');
function persist() {try{localStorage.setItem(key,JSON.stringify(save));diskOK=true;}catch{diskOK=false;}}
function select(i) {
  if(!rooms[i])return;
  idx=i;room=rooms[i];save.selected=i;states=playback(room,save.runs[i]);message='';persist();if(dialog.open)dialog.close();render();
}
function move(d) {
  if(dialog.open)return;
  const old=state(),next=engine.step(room,old,d);
  if(next===old){if(old.status==='active'){message='Blocked · no step spent';render();}return;}
  states.push(next);save.runs[idx]+=d;
  if(next.status==='won' && (!save.bests[idx] || next.turn<save.bests[idx].length))save.bests[idx]=save.runs[idx];
  message=next.used.length>old.used.length?'Sample sealed.':next.turn%room.period===0?'Bloom advanced one cell.':'';
  persist();render();
}
function undo() {
  if(states.length<=1)return;
  states.pop();save.runs[idx]=save.runs[idx].slice(0,-1);message='Step undone.';persist();render();
}
function restart() {states=[engine.initial(room)];save.runs[idx]='';message='Chamber restarted.';persist();render();}
function draw() {
  const w=board.getBoundingClientRect().width;
  if(!w)return;
  const h=w*room.height/room.width;
  board.style.height=h+'px';const c=art.fit(board,w,h), s=w/room.width, now=state();
  const pulse=(Math.floor(now.turn/room.period)+1)*room.period;
  c.fillStyle='#212c25';c.fillRect(0,0,w,h);
  room.tiles.forEach((tile,i)=>{
    const x=(i%room.width)*s, y=Math.floor(i/room.width)*s;
    const grown=room.arrival[i]<=now.turn,warn=room.arrival[i]===pulse;
    art.floor(c,x,y,s,i*37+idx, warn,grown,tile==='#');
    if(room.docks.includes(i))art.seal(c,x,y,s,now.used.includes(i));
    if(grown)art.crystal(c,x,y,s);
    if(now.amber.includes(i))art.gem(c,x+s*.09,y+s*.11,s*.80,18+i);
    if(now.keeper===i)art.keeper(c,x,y,s);
  });
  board.setAttribute('aria-label','Chamber grid. Keeper at column '+(now.keeper%room.width+1)+', row '+(Math.floor(now.keeper/room.width)+1)+'. Use arrow keys to move.');
}
function render() {
  const now=state(), total=room.amber.length,remain=room.period-now.turn%room.period;
  $('chapter').textContent='Chamber '+pad(idx+1)+' / '+pad(rooms.length);
  $('name').textContent=room.name;$('note').textContent=room.note;
  $('coordinates').textContent=room.width+' × '+room.height+' GRID';
  $('sealed').textContent=now.used.length+' / '+total;$('steps').textContent=now.turn>=room.limit?'0':String(room.limit-now.turn);
  $('countdown').textContent=remain+(remain===1?' step':' steps');
  $('ticks').replaceChildren(...Array.from({length:room.period},(_,i)=>{
    const tick=document.createElement('i');if(i<remain)tick.className='on';return tick;
  }));
  const endings={'won':'All samples secured.','timeout':'Step budget exhausted.','keeper-lost':'The keeper was caught by the bloom.','amber-lost':'The bloom fractured an amber sample.'};
  $('status').textContent=endings[now.status]||message||'Arrow keys or buttons to move.';
  $('record').textContent=!diskOK?'Session only':save.bests[idx]?'Best '+save.bests[idx].length+' steps':'Turn '+pad(now.turn);
  $('undo').disabled=states.length<2;
  document.querySelectorAll('[data-d]').forEach(b=>b.disabled=now.status!=='active');
  [...$('index').children].forEach((b,i)=>b.setAttribute('aria-current',String(i===idx)));
  $('result').hidden=now.status==='active';
  if(now.status!=='active'){
    $('resultTitle').textContent=now.status==='won'?'Chamber secured.':'Recovery required.';
    $('resultDesc').textContent=now.status==='won'?'Sealed '+total+' of '+total+' in '+now.turn+' steps.':endings[now.status]+' Undo the last step or restart.';
    $('follow').textContent=now.status!=='won'?'Undo last step':idx<rooms.length-1?'Next chamber →':'View chamber records';
  }
  draw();
}
function openModal(type,title) {$('dialogType').textContent=type;$('dialogTitle').textContent=title;$('dialogBody').replaceChildren();dialog.showModal();}
function chambers() {
  openModal('Chamber archive','Choose a chamber');
  rooms.forEach((r,i)=>{
    const b=document.createElement('button');b.className='row';const t=document.createElement('strong'),v=document.createElement('small');
    t.textContent=pad(i+1)+'  '+r.name;v.textContent=save.bests[i]?'Best '+save.bests[i].length+' steps':i===idx?'Current':'Open';b.append(t,v);b.onclick=()=>select(i);$('dialogBody').append(b);
  });
}
function guide() {
  openModal('Field guide','Handling amber');
  const instructions=[
    ['Move and push','Use arrow keys, WASD, the direction buttons, or tap a neighbouring cell. Push one amber sample at a time onto an empty brass seal.'],
    ['Watch the pulse','Each legal move spends one step. On the pulse, crystal spreads one square up, down, left and right. The dashed tiles mark the next wave. Walls and seals stop it.'],
    ['Recovery','Lose a keeper or loose sample to the bloom, or exhaust the budget, and the run ends. Depositing the last sample ends the turn safely.'],
    ['Records','Z undoes a step, including a losing move. R restarts the current chamber. Runs and best scores are saved in this browser. Reopen any chamber in the archive.']
  ];
  instructions.forEach(([title,body])=>{const h=document.createElement('h3'),p=document.createElement('p');h.textContent=title;p.textContent=body;$('dialogBody').append(h,p);});
}
for(let i=0;i<rooms.length;i++){const b=document.createElement('button');b.textContent=pad(i+1);b.setAttribute('aria-label','Open '+rooms[i].name);b.onclick=()=>select(i);$('index').append(b);}
$('chambers').onclick=chambers;$('guide').onclick=guide;$('close').onclick=()=>dialog.close();
$('undo').onclick=undo;$('restart').onclick=restart;
$('follow').onclick=()=>state().status!=='won'?undo():idx<rooms.length-1?select(idx+1):chambers();
document.querySelectorAll('[data-d]').forEach(b=>b.onclick=()=>move(b.dataset.d));
const keys={ArrowUp:'U',ArrowRight:'R',ArrowDown:'D',ArrowLeft:'L',w:'U',d:'R',s:'D',a:'L'};
window.addEventListener('keydown',e=>{
  if(dialog.open || e.altKey || e.ctrlKey || e.metaKey)return;
  const k=e.key.length===1?e.key.toLowerCase():e.key;
  if(keys[k]){e.preventDefault();if(!e.repeat)move(keys[k]);}
  else if(k==='z'){e.preventDefault();if(!e.repeat)undo();}
  else if(k==='r'){e.preventDefault();if(!e.repeat)restart();}
});
board.addEventListener('click',e=>{
  const bounds=board.getBoundingClientRect(),x=Math.floor((e.clientX-bounds.left)/bounds.width*room.width),y=Math.floor((e.clientY-bounds.top)/bounds.height*room.height);
  const target=y*room.width+x;
  for(const d of Object.keys(engine.directions))if(engine.neighbor(room,state().keeper,d)===target){move(d);break;}
});
function artRefresh(){
  draw();art.plate($('plate'));
  document.querySelectorAll('[data-icon]').forEach(c=>{const size=c.clientWidth,ctx=art.fit(c,size,size);art[c.dataset.icon](ctx,0,0,size);});
}
render();artRefresh();window.addEventListener('resize',artRefresh);
})();
