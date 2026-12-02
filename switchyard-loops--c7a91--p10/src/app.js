import {nearest,trace,portName,tileName} from './engine.js';
import {openTraceLog} from './inspector.js';
import {charts,openChart,restore} from './charts.js';
import {drawBoard,icon} from './drawing.js';
const $=id=>document.getElementById(id), dialog=$('dialog'), prefix='channel-works:loops:v1:';
let level,mask,moves,hints,selected,shownHint=null,replay=null,feedback='',saved=true;
document.querySelectorAll('[data-icon]').forEach(e=>e.replaceWith(fragment(icon(e.dataset.icon))));
function fragment(html){const t=document.createElement('template');t.innerHTML=html;return t.content;}
function read(key){try{return JSON.parse(localStorage.getItem(prefix+key));}catch{return null;}}
function put(key,value){try{localStorage.setItem(prefix+key,JSON.stringify(value));}catch{saved=false;}}
const saveKey=()=>level.index+'/'+level.seed;
function persist(){put(saveKey(),{version:1,index:level.index,seed:level.seed,history:moves,hints});put('last',{index:level.index,seed:level.seed});}
function load(index,seed,updateURL=true){
  level=openChart(index,seed); const old=restore(level,read(saveKey()));
  mask=old?.mask??level.start;moves=old?.history??[];hints=old?.hints??0;selected=level.selected;
  replay=null;shownHint=null;feedback='';persist();
  if(updateURL){const u=new URL(location.href);u.searchParams.set('chart',index+1);u.searchParams.set('seed',seed);history.replaceState(null,'',u);}
  render();
}
const number=n=>String(n).padStart(2,'0');
const complete=()=>level.answers.includes(mask);
const displayMask=()=>replay===null?mask:moves.slice(0,replay).reduce((v,t)=>v^(1<<t),level.start);
function message(s){feedback=s;$('notice').textContent=(saved?'':'Session storage is unavailable. ')+s;}
function render(){
  const state=trace(level.b,displayMask()),won=complete(),replaying=replay!==null;
  const {current,goal}=drawBoard($('board'),level,state,selected,shownHint,won||replaying);
  const matches=level.pairs.filter(([a,b])=>state.pairs.some(([c,d])=>a===c&&b===d)).length;
  $('chart-id').textContent='Chart '+number(level.index+1)+' / '+number(charts.length);
  $('chart-title').textContent=level.name;
  $('scale').textContent=level.n+' × '+level.n+'  /  '+(level.n**2-level.fixed.length)+' switches';
  $('moves').textContent=(replaying?'Replay '+replay+' / '+moves.length:moves.length+' '+(moves.length===1?'move':'moves'));
  $('par').textContent='Par '+level.par;
  $('pair-count').textContent=matches+' / '+level.pairs.length+' linked';
  $('pairs').innerHTML=level.pairs.map(([a,b])=>{
    const ok=state.pairs.some(([c,d])=>a===c&&b===d), picked=selected===a||selected===b;
    return '<button class="pair '+(ok?'linked':'pending')+(picked?' selected':'')+'" data-pair="'+a+'" aria-label="Trace required '+portName(a)+' to '+portName(b)+', '+(ok?'linked':'open')+'" aria-pressed="'+picked+'"><span>'+portName(a)+'</span><span class="dash">—</span><span>'+portName(b)+'</span><span class="indicator" aria-hidden="true">'+(ok?'✓':'○')+'</span></button>';
  }).join('');
  $('rings').textContent=state.loops.length+' / '+level.rings;
  $('loop-note').textContent=level.rings===0?'Clear every isolated loop.':'Keep exactly '+level.rings+' isolated '+(level.rings===1?'loop.':'loops.');
  $('rings').parentElement.classList.toggle('good',state.loops.length===level.rings);
  const other=selected===current.start?current.end:current.start;
  $('trace-text').innerHTML='<b>Tracing '+portName(selected)+' → '+portName(other)+'</b> · '+(other===goal?'Required pair linked':'Target '+portName(selected)+' → '+portName(goal));
  const a=$('hint'),b=$('undo');
  if(replaying){a.innerHTML='Next move '+icon('next');b.innerHTML=icon('undo')+'Back';a.disabled=replay>=moves.length;b.disabled=replay<=0;}
  else if(won){a.innerHTML=icon('check')+'Chart complete';b.textContent='Replay';a.disabled=b.disabled=false;}
  else {a.innerHTML=icon('bulb')+'Get a hint';b.innerHTML=icon('undo')+'Undo';a.disabled=false;b.disabled=!moves.length;}
  $('restart').innerHTML=icon('reset')+(replaying?'Exit replay':'Restart');
  message(feedback);
}
function show(html){
  $('dialog-body').innerHTML=html;
  $('dialog-body').querySelector('h2').id='dialog-title';
  if(!dialog.open)dialog.showModal();
}
function dismiss(){if(dialog.open)dialog.close();}
$('dismiss').onclick=dismiss;
dialog.onclick=e=>{const r=dialog.getBoundingClientRect();if(e.target===dialog && (e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom))dismiss();};
function success(){
  show('<h2>Chart cleared.</h2><p>All '+level.pairs.length+' port pairs are linked. The harbor has '+level.rings+' closed '+(level.rings===1?'loop':'loops')+'.</p><div class="replay-stat">'+moves.length+' moves · par '+level.par+' · '+hints+' hints</div><div class="dialog-actions"><button class="dialog-cta" id="next-chart">'+(level.index<charts.length-1?'Next chart':'Chart index')+'</button><button id="replay-now">Replay moves</button></div>');
  $('next-chart').onclick=()=>{if(level.index<charts.length-1){dismiss();load(level.index+1,0);}else catalog();};
  $('replay-now').onclick=startReplay;
}
function startReplay(){dismiss();replay=0;shownHint=null;feedback='Follow your recorded switches one move at a time.';render();}
function flip(tile){
  if(level.fixed.includes(tile)){message('This tile is fixed. Flip one without a lock.');return;}
  if(complete()||replay!==null)return;
  mask^=1<<tile;moves.push(tile);shownHint=null;feedback='';persist();render();
  if(complete()){success();}else $('board').querySelector('[data-tile="'+tile+'"]').focus({preventScroll:true});
}
function pick(port){selected=port;render();}
$('board').onclick=e=>{
  const t=e.target.closest('[data-tile]'),p=e.target.closest('[data-port]');
  if(t)flip(Number(t.dataset.tile));
  if(p){pick(Number(p.dataset.port));$('board').querySelector('[data-port="'+p.dataset.port+'"]').focus({preventScroll:true});}
};
$('board').onkeydown=e=>{
  const t=e.target.closest('[data-tile],[data-port]');if(!t)return;
  if(e.key===' '||e.key==='Enter'){e.preventDefault();t.dispatchEvent(new MouseEvent('click',{bubbles:true}));return;}
  const delta={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
  if(delta&&t.hasAttribute('data-tile')){e.preventDefault();const i=Number(t.dataset.tile),n=level.n;
    let x=i%n+delta[0],y=Math.floor(i/n)+delta[1];
    while(x>=0&&x<n&&y>=0&&y<n){const next=y*n+x;if(!level.fixed.includes(next)){$('board').querySelector('[data-tile="'+next+'"]').focus();break;}x+=delta[0];y+=delta[1];}
  }
};
$('pairs').onclick=e=>{const b=e.target.closest('[data-pair]');if(!b)return;pick(Number(b.dataset.pair));$('pairs').querySelector('[data-pair="'+b.dataset.pair+'"]').focus({preventScroll:true});};
$('hint').onclick=()=>{
  if(replay!==null){if(replay<moves.length)replay++;feedback='Move '+replay+' flipped tile '+tileName(moves[replay-1],level.n)+'.';render();return;}
  if(complete()){success();return;}
  const next=nearest(mask,level.answers);if(next.tile!==shownHint)hints++;
  shownHint=next.tile;feedback='Flip '+tileName(next.tile,level.n)+' (highlighted). '+next.distance+' '+(next.distance===1?'move':'moves')+' to a solution.';persist();render();
};
$('undo').onclick=()=>{
  if(replay!==null){replay=Math.max(0,replay-1);feedback=replay?'Showing move '+replay+'.':'Showing the starting chart.';render();return;}
  if(complete()){startReplay();return;}
  if(moves.length){mask^=1<<moves.pop();shownHint=null;feedback='Last flip undone.';persist();render();}
};
$('restart').onclick=()=>{
  if(replay!==null){replay=null;feedback='Replay closed.';render();return;}
  show('<h2>Restart this chart?</h2><p>Your moves and hints for this variation will reset.</p><div class="dialog-actions"><button class="dialog-cta" id="do-restart">Restart chart</button><button id="cancel">Keep playing</button></div>');
  $('cancel').onclick=dismiss;$('do-restart').onclick=()=>{mask=level.start;moves=[];hints=0;selected=level.selected;shownHint=null;feedback='Chart restarted.';persist();dismiss();render();};
};
function catalog(){
  show('<h2>Chart index</h2>'+charts.map((c,i)=>'<button class="catalog-row" data-chart="'+i+'" aria-current="'+(level.index===i)+'"><span class="chart-no">'+number(i+1)+'</span><strong>'+c.name+'</strong><small>'+c.n+' × '+c.n+' · PAR '+c.par+'</small></button>').join('')+'<p>Open a chart to continue its original puzzle, or shuffle this chart’s starting layout.</p><button class="dialog-cta" id="variation">New variation</button>');
  $('dialog-body').querySelectorAll('[data-chart]').forEach(e=>e.onclick=()=>{dismiss();load(Number(e.dataset.chart),0);});
  $('variation').onclick=()=>{const id=level.index,seed=crypto.getRandomValues(new Uint32Array(1))[0]||1;dismiss();load(id,seed);message('New starting layout. Share this chart to replay it.');};
}
$('catalog').onclick=catalog;
$('inspect').onclick=()=>openTraceLog($('dialog-body'),show,level,trace(level.b,displayMask()),selected);
$('manual').onclick=()=>show('<h2>How to play</h2><ol><li><b>Flip a tile.</b> Each square holds two bends. Click or tap to switch both bends. A lock marks a fixed tile.</li><li><b>Trace the ports.</b> Choose a letter or a required pair. The bright track shows its current connection. A dashed port marks the intended destination. Open Trace log below the diagram to follow every bend in either direction or inspect a closed loop.</li><li><b>Count the loops.</b> A copper path that never reaches a port is a closed loop. Match its target count and every pair to clear the chart.</li></ol><p>Par is the minimum number of flips from the starting layout. Hints find a shortest route from your current position.</p><p><b>Keyboard</b> · Tab to a tile or port. Enter or Space activates it. Arrow keys move between unlocked tiles. Escape closes this sheet.</p>');
$('share').onclick=()=>{
  const url=new URL(location.href);url.search='';url.hash='';url.searchParams.set('chart',level.index+1);url.searchParams.set('seed',level.seed);
  show('<h2>Share this chart</h2><p>This link opens the same starting layout and routing orders. Your moves stay in this browser.</p><input class="share-url" id="share-url" aria-label="Shareable chart link" readonly><div class="dialog-actions"><button id="copy" class="dialog-cta">Copy link</button></div><p id="copy-status" role="status"></p>');
  const field=$('share-url');field.value=url.href;
  $('copy').onclick=async()=>{field.select();try{await navigator.clipboard.writeText(field.value);$('copy-status').textContent='Chart link copied.';}catch{$('copy-status').textContent='Link selected. Use your device’s copy command.';}};
};
const q=new URLSearchParams(location.search),last=read('last');
const fromLink=q.has('chart')||q.has('seed');
const index=fromLink?(q.get('chart')===null?0:Number(q.get('chart'))-1):last?.index??0;
const seed=fromLink?Number(q.get('seed')??0):last?.seed??0;
try{if(fromLink && ((q.has('chart')&&!/^\d+$/.test(q.get('chart'))) || (q.has('seed')&&!/^\d+$/.test(q.get('seed')))))throw new RangeError();load(index,seed,false);}
catch{load(0,0);message('Unknown chart address. Opened the first chart.');}
