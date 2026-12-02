import {analyze,apply,bit,board,coord,solution,weight} from './engine.mjs';
import {freshGame,freshRun,restore} from './state.mjs';

const $=id=>document.getElementById(id);
const key='nightcharts-lantern-parity-v1';
const dialog=document.querySelector('dialog');
const chapters=['Trace the cross of five lights above the ridge.','Hold both spires in light with a dark valley between them.','Trace the crown across the northern sky.','Recover the constellation drawn from this seed.'];
const lantern='<svg viewBox="0 0 52 69" aria-hidden="true"><g stroke-linejoin="round" stroke-linecap="round"><path class="fitting" stroke-width="1.6" d="M22 9V5a4 4 0 0 1 8 0v4m-13 3 4-3h10l4 3 5 5H12z"/><path class="lampbody" stroke-width="1.6" d="M14 20h24l5 16-7 19H16L9 36z"/><path class="lampcore" d="M26 24c3 9 8 13 5 19-1 3-4 5-5 5-5-2-7-6-6-10 0-5 5-9 6-14z"/><path class="fitting" stroke-width="1" d="M16 20q-4 16 2 34m18-34q4 16-2 34M12 17h28M15 57h22l-4 4H19zM24 62h4l-2 5z"/></g></svg>';
let game=freshGame(), saved=null, storageOK=true, warning='';
try{saved=localStorage.getItem(key);if(saved)game=restore(saved);}catch{warning='Could not read the saved charts. A fresh atlas is open.';}
let b,run,lights,focus=0,hinted=-1,note='';
function sync(){
  b=board(game.id,game.seed);run=game.runs[game.id];
  lights=b.initial^apply(b.columns,run.pattern);
}
function save(){
  try{const next=JSON.stringify(game);localStorage.setItem(key,next);saved=next;storageOK=true;warning='';}
  catch{storageOK=false;warning='Storage is unavailable. Progress is held in this tab.';}
}
function readExternal(){
  try{
    const raw=localStorage.getItem(key);
    if(raw!==saved){game=raw?restore(raw):freshGame();saved=raw;hinted=-1;focus=0;note='Updated from another tab.';if(dialog.open)dialog.close();render();return true;}
  }catch{}
  return false;
}
window.addEventListener('storage',e=>{if(e.key===key||e.key===null)readExternal();});
function span(text){const e=document.createElement('span');e.textContent=text;return e;}
function render(){
  sync();
  const done=lights===b.target;
  const same=b.n*b.n-weight(lights^b.target);
  $('chapter').textContent=b.id===3?'Seeded chart · '+game.seed:'Chapter '+String(b.id+1).padStart(2,'0')+' / 03';
  $('name').textContent=b.title;$('description').textContent=chapters[b.id];
  $('skycaption').textContent=b.title;$('size').textContent=b.n+' × '+b.n;
  $('moves').textContent=run.moves;$('match').textContent=same+' / '+b.n*b.n;
  $('reset').disabled=run.moves===0&&hinted<0;
  $('rehearse').hidden=hinted<0||done;
  $('hint').hidden=done;$('next').hidden=!done;
  $('next').innerHTML=b.id<2?'Next chart <span>→</span>':'Open chart atlas <span>→</span>';
  $('advice').textContent=done?'Chart complete in '+run.moves+' moves. Best on this chart: '+run.best+'.':note||'Compare each lantern with its place on the chart.';
  $('save-status').textContent=warning||(storageOK&&saved?'Progress saved on this device.':'');
  const grid=$('grid');grid.style.setProperty('--n',b.n);grid.dataset.n=b.n;
  const active=document.activeElement?.dataset.cell;
  const cells=b.columns.map((_,i)=>{
    const lit=bit(lights,i), goal=bit(b.target,i), c=document.createElement('button');
    c.type='button';c.className='cell'+(lit?' on':'')+(hinted===i?' hinted':'');
    c.dataset.cell=i;c.setAttribute('aria-label',coord(b.n,i)+', '+(lit?'light':'dark')+', target '+(goal?'light':'dark'));
    c.setAttribute('aria-pressed',String(Boolean(lit)));c.setAttribute('aria-disabled',String(done));
    c.tabIndex=i===focus?0:-1;c.innerHTML=lantern;return c;
  });
  grid.replaceChildren(...cells);
  if(active!==undefined)cells[focus].focus({preventScroll:true});
  $('letters').replaceChildren(...Array.from({length:b.n},(_,i)=>span(String.fromCharCode(65+i))));
  $('numbers').replaceChildren(...Array.from({length:b.n},(_,i)=>span(String(i+1))));
  const target=$('target');target.style.setProperty('--n',b.n);
  const litnames=[];
  target.replaceChildren(...cells.map((_,i)=>{const lit=bit(b.target,i),s=span(lit?'✦':'○');if(lit){s.className='lit';litnames.push(coord(b.n,i));}return s;}));
  target.setAttribute('aria-label','Target lit positions: '+litnames.join(', ')+'. All other lanterns dark.');
}
$('grid').onclick=e=>{
  const c=e.target.closest('[data-cell]');if(!c||readExternal()||lights===b.target)return;
  const i=Number(c.dataset.cell);focus=i;run.pattern^=1<<i;run.moves++;hinted=-1;
  lights^=b.columns[i];note='Pressed '+coord(b.n,i)+'. '+weight(b.columns[i])+' lanterns flipped.';
  if(lights===b.target)run.best=Math.min(run.best??Infinity,run.moves);
  save();render();if(lights===b.target)$('next').focus({preventScroll:true});
};
$('grid').onkeydown=e=>{
  const c=e.target.closest('[data-cell]');if(!c)return;
  const i=Number(c.dataset.cell),x=i%b.n,y=Math.floor(i/b.n);
  const next={ArrowLeft:y*b.n+Math.max(0,x-1),ArrowRight:y*b.n+Math.min(b.n-1,x+1),ArrowUp:Math.max(0,y-1)*b.n+x,ArrowDown:Math.min(b.n-1,y+1)*b.n+x}[e.key];
  if(next===undefined)return;e.preventDefault();focus=next;c.tabIndex=-1;const dest=$('grid').children[next];dest.tabIndex=0;dest.focus();
};
$('hint').onclick=()=>{
  if(readExternal()||lights===b.target)return;
  const witness=solution(b.columns,lights^b.target);
  hinted=Math.log2(witness&-witness);
  focus=hinted;run.hints++;note='Press '+coord(b.n,hinted)+' next. A shortest route from here takes '+weight(witness)+' move'+(weight(witness)===1?'':'s')+'.';
  save();render();$('grid').children[hinted].focus({preventScroll:true});
};
function selectChart(id){game.id=id;focus=0;note='';hinted=-1;save();if(dialog.open)dialog.close();render();$('grid').children[0].focus({preventScroll:true});}
function openDialog(html){$('dialog-content').innerHTML=html;dialog.showModal();}
dialog.querySelector('.x').onclick=()=>dialog.close();
$('reset').onclick=()=>{
  openDialog('<h2 id="dialog-title">Reset this chart?</h2><p class="dialogcopy">Return all lanterns to their starting positions. Your best result stays in the atlas.</p><button class="primary" id="confirm-reset">Reset chart</button>');
  $('confirm-reset').onclick=()=>{if(readExternal())return;const best=run.best;game.runs[game.id]={...freshRun(),best};selectChart(game.id);};
};
function atlas(){
  if(readExternal())return;
  openDialog('<h2 id="dialog-title">Chart atlas</h2><div class="charts" id="list"></div><form id="seeds"><label for="seed">Open sky · seed (0–999999)</label><input type="number" id="seed" min="0" max="999999" required step="1"><button class="primary">Play seeded chart <span>→</span></button></form>');
  for(let id=0;id<3;id++){
    const b=board(id),r=game.runs[id],button=document.createElement('button');button.dataset.id=id;
    button.innerHTML='<span>'+String(id+1).padStart(2,'0')+' &ensp;'+b.title+'</span><small>'+(r.best!==null?'Best '+r.best:r.moves?r.moves+' moves':'Unplayed')+'</small>';
    button.onclick=()=>{if(!readExternal())selectChart(id);};$('list').append(button);
  }
  $('seed').value=game.seed;
  $('seeds').onsubmit=e=>{e.preventDefault();if(readExternal())return;const seed=$('seed').valueAsNumber;if(seed!==game.seed){game.seed=seed;game.runs[3]=freshRun();}selectChart(3);};
}
// Rehearsal runs on a snapshot. Visiting a frame or inspecting a lamp only
// changes this dialog; the player's pending moves and best score stay intact.
$('rehearse').onclick=()=>{
  if(readExternal()||hinted<0||lights===b.target)return;
  const report=analyze(b.columns,lights^b.target);
  const route=b.columns.map((_,i)=>i).filter(i=>bit(report.mask,i));
  const frames=[lights];
  for(const press of route)frames.push(frames.at(-1)^b.columns[press]);
  const ways=report.variations;
  openDialog('<h2 id="dialog-title">Route rehearsal</h2><p class="rehearsal-intro" id="route-count"></p><div class="rehearsal-stage"><div class="sectionlabel" id="frame-title"></div><div id="trial-grid" role="group" aria-label="Inspect a lantern"></div></div><div class="step-nav"><button id="back-step">Previous</button><span id="frame-count" aria-live="polite"></span><button id="forward-step">Next step</button></div><p class="inspect-label">Select a lantern to trace its changes.</p><p id="parity" role="status"></p><button class="primary" id="exit-trial">Return to puzzle</button>');
  const length=route.length+(route.length===1?' move':' moves');
  $('route-count').textContent=ways===1?'One press set solves this position. Walk through its '+length+'.':ways+' different press sets solve this position. This shortest set uses '+length+'.';
  let frame=0,selected=route[0];
  const mini=$('trial-grid');mini.style.setProperty('--n',b.n);
  const tiles=b.columns.map((_,i)=>{
    const button=document.createElement('button');
    button.onclick=()=>{selected=i;drawFrame();};
    mini.append(button);return button;
  });
  function drawFrame(){
    const state=frames[frame],pressed=route[frame-1];
    $('frame-title').textContent=frame===0?'Starting position':'After pressing '+coord(b.n,pressed);
    $('frame-count').textContent=frame+' / '+route.length+' moves';
    $('back-step').disabled=frame===0;$('forward-step').disabled=frame===route.length;
    tiles.forEach((button,i)=>{
      const lit=bit(state,i),name=coord(b.n,i);
      button.className=(lit?'lit ':'')+(selected===i?'inspected':'');
      button.innerHTML='<b aria-hidden="true">'+(lit?'✦':'○')+'</b><span>'+name+'</span>';
      button.setAttribute('aria-label',name+', '+(lit?'light':'dark')+', trace changes');
      button.setAttribute('aria-pressed',String(i===selected));
    });
    const hits=route.filter(i=>bit(b.columns[i],selected));
    const where=coord(b.n,selected),goal=bit(b.target,selected)?'light':'dark';
    const switches=hits.map(i=>coord(b.n,i)).join(', ');
    const count=hits.length;
    let text;
    if(count===0)text=where+' stays '+goal+' throughout. No switch in this route touches it.';
    else{
      const parity=count%2?'odd':'even';
      text=switches+(count===1?' flips ':' flip ')+where+' '+(count===1?'once':count+' times')+'. An '+parity+' count '+(count%2?'reverses':'preserves')+' its starting state, so it ends '+goal+'.';
    }
    $('parity').textContent=text;
  }
  $('back-step').onclick=()=>{if(frame>0)frame--;drawFrame();};
  $('forward-step').onclick=()=>{if(frame<route.length)frame++;drawFrame();};
  $('exit-trial').onclick=()=>{dialog.close();$('grid').children[hinted].focus();};
  drawFrame();
};
$('atlas').onclick=atlas;
$('next').onclick=()=>{if(readExternal())return;if(game.id<2)selectChart(game.id+1);else atlas();};
render();
