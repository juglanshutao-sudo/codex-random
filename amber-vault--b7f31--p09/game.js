(function () {
'use strict';
const engine=VaultEngine, art=VaultArt, rooms=VaultChambers.map(engine.build);
const $=id=>document.getElementById(id), board=$('board'), dialog=$('dialog');
const cabinet=VaultStorage.create(rooms,engine);
let idx=cabinet.selected(), room=rooms[idx], tape=cabinet.refresh(idx).run;
let states=cabinet.playback(room,tape), message='', advice=null;
const state=()=>states.at(-1), pad=n=>String(n).padStart(2,'0');
cabinet.select(idx);
function select(i) {
  if(!rooms[i])return;
  idx=i;room=rooms[i];tape=cabinet.refresh(i).run;states=cabinet.playback(room,tape);
  cabinet.select(i);message='';advice=null;if(dialog.open)dialog.close();render();
}
function move(d) {
  if(dialog.open)return;
  const old=state(),next=engine.step(room,old,d);
  if(next===old){if(old.status==='active'){message='Blocked · no step spent';render();}return;}
  advice=null;states.push(next);tape+=d;cabinet.writeRun(idx,tape,next.status==='won');
  message=next.used.length>old.used.length?'Sample sealed.':next.turn%room.period===0?'Bloom advanced one cell.':'';
  render();
}
function rewind(count=1) {
  if(count<1||count>=states.length)return;
  states.length-=count;tape=tape.slice(0,-count);cabinet.writeRun(idx,tape,false);
  message=count===1?'Step undone.':count+' steps undone.';advice=null;render();
}
function undo(){rewind();}
function restart() {
  states=[engine.initial(room)];tape='';cabinet.writeRun(idx,tape,false);
  message='Chamber restarted.';advice=null;render();
}
function toggleHint() {
  if(state().status==='won')return;
  advice=advice?null:engine.advise(room,states);render();
}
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
    if(advice && !advice.rewind && engine.neighbor(room,now.keeper,advice.direction)===i){
      c.save();c.strokeStyle='#fff2b1';c.lineWidth=Math.max(2,s*.045);
      const inset=s*.08,leg=s*.16;
      for(const [a,b] of [[0,0],[1,0],[0,1],[1,1]]){
        const xx=x+(a?s-inset:inset),yy=y+(b?s-inset:inset);
        c.beginPath();c.moveTo(xx+leg*(a?-1:1),yy);c.lineTo(xx,yy);
        c.lineTo(xx,yy+leg*(b?-1:1));c.stroke();
      }
      c.restore();
    }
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
  $('record').textContent=!cabinet.available?'Session only':cabinet.memory[idx].best?'Best '+cabinet.memory[idx].best.length+' steps':'Turn '+pad(now.turn);
  $('undo').disabled=states.length<2;
  $('hint').disabled=now.status==='won';
  $('hint').setAttribute('aria-expanded',String(Boolean(advice)));
  $('advice').hidden=!advice;
  if(advice){
    const words={U:'up',R:'right',D:'down',L:'left'};
    const n=advice.rewind;
    $('hintText').textContent=n?'No winning route from here. Rewind to the last recoverable turn.':
      'Move '+words[advice.direction]+'. Shortest route: '+advice.remaining+(advice.remaining===1?' more step.':' more steps.');
    $('rewind').hidden=!n;
    if(n)$('rewind').textContent='Rewind '+n+(n===1?' step':' steps');
  }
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
    t.textContent=pad(i+1)+'  '+r.name;const best=cabinet.refresh(i).best;v.textContent=best?'Best '+best.length+' steps':i===idx?'Current':'Open';b.append(t,v);b.onclick=()=>select(i);$('dialogBody').append(b);
  });
}
function guide() {
  openModal('Field guide','Handling amber');
  const instructions=[
    ['Move and push','Use arrow keys, WASD, the direction buttons, or tap a neighbouring cell. Push one amber sample at a time onto an empty brass seal.'],
    ['Watch the pulse','Each legal move spends one step. On the pulse, crystal spreads one square up, down, left and right. The dashed tiles mark the next wave. Walls and seals stop it.'],
    ['Recovery','Lose a keeper or loose sample to the bloom, or exhaust the budget, and the run ends. Depositing the last sample ends the turn safely.'],
    ['Route hints','Press H to reveal one move of a shortest safe route from this exact turn. Gold corners show the destination. A trapped run can rewind to its most recent winnable turn.'],
    ['Records','Z undoes a step, including a losing move. R restarts the current chamber. Runs and best scores are saved in this browser. Reopen any chamber in the archive.']
  ];
  instructions.forEach(([title,body])=>{const h=document.createElement('h3'),p=document.createElement('p');h.textContent=title;p.textContent=body;$('dialogBody').append(h,p);});
}
for(let i=0;i<rooms.length;i++){const b=document.createElement('button');b.textContent=pad(i+1);b.setAttribute('aria-label','Open '+rooms[i].name);b.onclick=()=>select(i);$('index').append(b);}
$('chambers').onclick=chambers;$('guide').onclick=guide;$('close').onclick=()=>dialog.close();
$('hint').onclick=toggleHint;$('rewind').onclick=()=>{if(advice?.rewind)rewind(advice.rewind);};
$('undo').onclick=undo;$('restart').onclick=restart;
$('follow').onclick=()=>state().status!=='won'?undo():idx<rooms.length-1?select(idx+1):chambers();
document.querySelectorAll('[data-d]').forEach(b=>b.onclick=()=>move(b.dataset.d));
const keys={ArrowUp:'U',ArrowRight:'R',ArrowDown:'D',ArrowLeft:'L',w:'U',d:'R',s:'D',a:'L'};
window.addEventListener('keydown',e=>{
  if(dialog.open || e.altKey || e.ctrlKey || e.metaKey)return;
  const k=e.key.length===1?e.key.toLowerCase():e.key;
  if(keys[k]){e.preventDefault();if(!e.repeat)move(keys[k]);}
  else if(k==='h'){e.preventDefault();if(!e.repeat)toggleHint();}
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
window.addEventListener('storage',e=>{
  if(e.key?.startsWith(cabinet.prefix+'best.'+idx+'.')){cabinet.refresh(idx);render();}
});
render();artRefresh();window.addEventListener('resize',artRefresh);
})();
