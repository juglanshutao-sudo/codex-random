import {bite,coord,levels,replay,size,valid} from './engine.mjs';
const $=id=>document.getElementById(id);
const icon=name=>'<svg aria-hidden="true"><use href="#'+name+'"/></svg>';
const storeKey='bitter-rectangle.1';
import {ask,useLocal} from './worker-client.mjs';
import {explore} from './proof-view.mjs';
const badgeKey=i=>'bitter-rectangle.badge.'+i;
function mergeWins(state){
  try{
    for(let i=0;i<levels.length;i++){
      if(state.wins.includes(i))localStorage.setItem(badgeKey(i),'1');
      else if(localStorage.getItem(badgeKey(i))==='1')state.wins.push(i);
    }
  }catch{/* In-memory badges remain available in private storage contexts. */}
  return state;
}
const startState=()=>({level:0,rows:[...levels[0].rows],moves:[],wins:[]});
function restore(){
  try{
    const s=JSON.parse(localStorage.getItem(storeKey));
    if(!s||!valid(s.rows)||!Array.isArray(s.wins)||!s.wins.every(i=>Number.isInteger(i)&&levels[i]))return startState();
    if(s.level===null){if(s.rows.some(x=>x!==s.rows[0])||size(s.rows)<2)return startState();}
    else if(!Number.isInteger(s.level)||!levels[s.level]||String(levels[s.level].rows)!==String(s.rows))return startState();
    replay(s.rows,s.moves);
    return s;
  }catch{return startState();}
}
let s=mergeWins(restore()), frames=replay(s.rows,s.moves), cursor=null, hint=null, pending=false, problem='', revision=0;
let focusCell=[0,1],aiTicket=0,failedAction=null;
const current=()=>frames.at(-1);
const ended=()=>size(current())<=1;
const human=()=>s.moves.length%2===0;
const won=()=>ended()&&(current().length?!human():human());
const save=()=>{try{localStorage.setItem(storeKey,JSON.stringify(mergeWins(s)));}catch{/* Play remains available while storage is full or disabled. */}};
function newGame(level,rows){
  s={level,rows:[...rows],moves:[],wins:s.wins};frames=[s.rows];cursor=null;resetFeedback();closeDialog();save();render();
}
function resetFeedback(){revision++;aiTicket++;pending=false;hint=null;problem='';failedAction=null;}
function addMove(m,keyboard=false){
  const prev=current(),next=bite(prev,m);s.moves.push(m);frames.push(next);resetFeedback();
  if(ended()&&won()&&s.level!==null&&!s.wins.includes(s.level))s.wins.push(s.level);
  save();render();
  if(keyboard)focusBoard();
  if(!ended()&&!human())computerTurn();
}
async function computerTurn(){
  const ticket=++aiTicket;
  try{
    const [choice]=await Promise.all([ask('move',current()),new Promise(resolve=>setTimeout(resolve,340))]);
    if(ticket!==aiTicket||ended()||human())return;
    // Replay is read-only. The live game may finish its pending computer move in the background.
    addMove(choice.move,document.activeElement?.classList.contains('piece')&&cursor===null);
  }catch{if(ticket===aiTicket){failedAction='move';problem='The solver stopped before the chocolatier could reply. Your bite is saved.';render();}}
}
function playCell(r,c,keyboard=false){
  if(cursor!==null||ended()||!human())return;
  if(r===0&&c===0){
    showDialog('POISONED CORNER','Bite the poison?','<p>Taking A1 loses the match immediately.</p><div class="row-actions"><button class="dialog-button" id="cancel">Keep playing</button><button class="primary dialog-button" id="poison">Take A1</button></div>');
    $('cancel').onclick=closeDialog;$('poison').onclick=()=>{closeDialog();addMove([0,0],keyboard);};return;
  }
  addMove([r,c],keyboard);
}
function setPreview(r,c){
  const allow=cursor===null&&human()&&!ended();
  for(const el of $('grid').querySelectorAll('.piece')){
    const y=+el.dataset.r,x=+el.dataset.c;
    el.classList.toggle('preview',allow&&r!==null&&(r>0||c>0)&&y>=r&&x>=c);
    el.classList.toggle('aim',allow&&r===y&&c===x);
  }
}
function board(rows){
  const W=s.rows[0],H=s.rows.length;
  $('grid').style.setProperty('--cols',W);
  const cells=['<span></span>'];
  for(let c=0;c<W;c++)cells.push('<span class="axis col" aria-hidden="true">'+String.fromCharCode(65+c)+'</span>');
  let fallback=focusCell;
  if(!rows[fallback[0]]||rows[fallback[0]]<=fallback[1])fallback=rows[0]>1?[0,1]:rows.length>1?[1,0]:[0,0];
  focusCell=fallback;
  for(let r=0;r<H;r++){
    cells.push('<span class="axis row" aria-hidden="true">'+(r+1)+'</span>');
    for(let c=0;c<W;c++){
      if((rows[r]||0)<=c){cells.push('<span class="hole" aria-hidden="true"></span>');continue;}
      const m=[r,c],p=r===0&&c===0, label=coord(m)+(p?', poisoned corner':', bite '+(size(rows)-size(bite(rows,m)))+' squares');
      const suggested=hint?.move&&String(hint.move)===String(m);
      cells.push('<button aria-label="'+label+'" aria-disabled="'+(cursor!==null||ended()||!human())+'" tabindex="'+(String(focusCell)===String(m)?0:-1)+'" class="piece'+(p?' poison':'')+(suggested?' suggest':'')+'" data-r="'+r+'" data-c="'+c+'">'+icon(p?'skull':'pod')+'</button>');
    }
  }
  $('grid').innerHTML=cells.join('');
}
function focusBoard(){$('grid').querySelector('[tabindex="0"]')?.focus({preventScroll:true});}
function makeRecord(){
  const el=$('history');
  if(!s.moves.length){el.textContent='Your first bite will appear here.';return;}
  const list=document.createElement('ol');list.className='log';
  s.moves.forEach((m,i)=>{
    const li=document.createElement('li');if(cursor===i+1)li.className='current';
    li.innerHTML='<b>'+String(i+1).padStart(2,'0')+'</b> '+(i%2?'Chocolatier':'You')+' · '+coord(m)+' <small>(−'+(size(frames[i])-size(frames[i+1]))+')</small>';
    list.append(li);
  });
  el.replaceChildren(list);
}
function render(){
  const viewed=cursor===null?current():frames[cursor],step=cursor??s.moves.length;
  const isReplay=cursor!==null;
  $('campaign').setAttribute('aria-current',String(s.level!==null));
  $('free').setAttribute('aria-current',String(s.level===null));
  $('mode-label').textContent=s.level===null?'FREE PLAY':'CAMPAIGN  /  BAR '+levels[s.level].tag+' OF 06';
  $('batch-title').textContent=s.level===null?'Custom Bar':levels[s.level].name;
  $('board-size').textContent=s.rows[0]+' columns × '+s.rows.length+' rows';
  $('slip-label').textContent=isReplay?'REPLAY':ended()?'FINAL SLIP':'TURN SLIP';
  $('turn-no').textContent=isReplay?'BITE '+step+' / '+s.moves.length:ended()?'MATCH COMPLETE':'TURN '+String(step+1).padStart(2,'0');
  $('safe-count').textContent=Math.max(0,size(viewed)-1);$('bite-count').textContent=step;
  let title,note;
  if(isReplay){
    title=step?'Bite '+String(step).padStart(2,'0'):'Opening bar';
    note=step?(step%2?'You took ':'The chocolatier took ')+coord(s.moves[step-1])+'.':'Step through the recorded match.';
  } else if(ended()){
    title=won()?'You won.':'Chocolatier wins.';
    note=current().length?(won()?'Only the poisoned square is left for the chocolatier.':'Only the poisoned square is left for you.'):'You chose the poisoned corner.';
  } else if(human()){
    title='Your bite.';note=step?'The chocolatier took '+coord(s.moves.at(-1))+'. Choose your next square.':'Choose any safe square on the bar.';
  } else {title='Their bite.';note='The chocolatier is choosing a square.';}
  $('turn-title').textContent=title;$('turn-note').textContent=problem||note;
  $('solver-recovery').hidden=!failedAction||isReplay;
  const hb=$('hint'),rb=$('restart');
  if(isReplay){hb.innerHTML='← Previous';rb.innerHTML='Next →';hb.disabled=step===0;rb.disabled=step===s.moves.length;}
  else if(ended()){hb.innerHTML=s.level!==null&&s.level<levels.length-1&&won()?'Next bar →':'Play again';hb.disabled=false;rb.innerHTML='View replay';rb.disabled=false;}
  else{hb.innerHTML=icon('spark')+(pending?'Reading position…':'Ask for a hint');hb.disabled=!human()||pending;rb.innerHTML=icon('rewind')+'Start over';rb.disabled=!s.moves.length;}
  $('replay').textContent=isReplay?'Return to match':'View replay →';$('replay').disabled=!s.moves.length;
  board(viewed);makeRecord();renderHint();
}
function renderHint(){
  const box=$('hint-box');
  box.hidden=!hint||cursor!==null;
  if(box.hidden){box.replaceChildren();return;}
  const {win,move,replies,plies}=hint;
  const headline=win?'Winning bite · '+coord(move):'No forced win';
  const note=win?'This bite leaves a losing position for the chocolatier.':'Every safe bite gives the chocolatier a winning reply. '+coord(move)+' delays defeat longest.';
  const rowsList=replies.map(([a,b])=>'<li>'+a+' → '+(b??'poison only')+'</li>').join('');
  box.innerHTML='<strong>'+headline+'</strong><p>'+note+'</p><details><summary>Inspect proof</summary><p>'+plies+' safe bites to the forced finish with fastest wins and longest resistance.</p><p>'+(win?'After '+coord(move)+', each opponent bite and your answer':'Each of your bites and the winning reply')+'</p>'+(rowsList?'<ul class="reply-list">'+rowsList+'</ul>':'<p>Only poison remains.</p>')+'<div class="proof-actions"><button class="outline" id="explore">Explore branches</button><button class="text-btn" id="certificate">Download strategy tree</button></div></details>';
  $('certificate').onclick=()=>openProof(false);
  $('explore').onclick=()=>openProof(true);
}
async function openProof(interactive){
  const token=revision,rows=current();
  try{
    const proof=await ask('certificate',rows);if(token!==revision||cursor!==null)return;
    if(interactive){explore(proof,showDialog);return;}
    const url=URL.createObjectURL(new Blob([JSON.stringify(proof,null,2)],{type:'application/json'}));
    const a=document.createElement('a');a.download='bitter-strategy-'+rows.join('-')+'.json';a.href=url;a.click();setTimeout(()=>URL.revokeObjectURL(url),3000);
  }catch{if(token===revision&&cursor===null){failedAction=interactive?'explore':'certificate';problem='The solver could not generate this proof.';render();}}
}
async function showHint(){
  const token=revision;pending=true;problem='';failedAction=null;render();
  try{const data=await ask('hint',current());if(token!==revision||cursor!==null)return;hint=data;}
  catch{if(token===revision){failedAction='hint';problem='The solver could not read this position. Retry or use the local solver.';}}
  finally{if(token===revision){pending=false;render();}}
}
function showDialog(kicker,title,html){
  $('dialog-kicker').textContent=kicker;$('dialog-title').textContent=title;$('dialog-body').innerHTML=html;
  if(!$('dialog').open)$('dialog').showModal();
}
function closeDialog(){if($('dialog').open)$('dialog').close();}
function campaign(){
  mergeWins(s);
  showDialog('CAMPAIGN','Select a bar','<p>Six opening positions. Win a match to mark the bar complete.</p><div class="level-list">'+levels.map((l,i)=>'<button class="level-option" data-level="'+i+'"><small>'+l.tag+'</small><span>'+l.name+'</span><small>'+l.rows[0]+' × '+l.rows.length+'</small><b>'+(s.wins.includes(i)?'✓':s.level===i?'In play':'')+'</b></button>').join('')+'</div>');
  $('dialog-body').querySelectorAll('[data-level]').forEach(el=>el.onclick=()=>{const id=+el.dataset.level;if(id===s.level){closeDialog();return;}newGame(id,levels[id].rows);});
}
function freePlay(){
  function options(n,selected){return Array.from({length:n},(_,i)=>'<option '+(selected===i+1?'selected':'')+'>'+(i+1)+'</option>').join('');}
  showDialog('FREE PLAY','Choose your bar','<p>Build a rectangular opening and play the chocolatier with exact hints.</p><div class="field"><label for="cols">Columns</label><select id="cols">'+options(8,s.level===null?s.rows[0]:5)+'</select></div><div class="field"><label for="rows">Rows</label><select id="rows">'+options(6,s.level===null?s.rows.length:3)+'</select></div><p id="size-warn" role="status"></p><button class="primary dialog-button" id="start-free">Start match →</button>');
  const check=()=>{const invalid=+$('cols').value*+$('rows').value<2;$('start-free').disabled=invalid;$('size-warn').textContent=invalid?'Include at least one safe square.':'';};
  $('cols').onchange=$('rows').onchange=check;check();
  $('start-free').onclick=()=>newGame(null,Array(+$('rows').value).fill(+$('cols').value));
}
$('campaign').onclick=campaign;$('free').onclick=freePlay;$('change').onclick=()=>s.level===null?freePlay():campaign();
$('rules').onclick=()=>showDialog('RULES','How to play','<ol class="rules-list"><li>You move first. Pick any chocolate square. It disappears along with every remaining square below <em>and</em> to its right, including its row and column.</li><li>The chocolatier chooses from the remaining bar. When only A1 is left, the next player is forced to eat poison and loses.</li><li>Ask for a hint to see a proven move. Inspect its proof to explore the replies.</li></ol><p><b>Keyboard</b> · Tab to the board, use arrow keys to explore, then Enter or Space to bite.</p>');
$('close').onclick=closeDialog;
$('hint').onclick=()=>{if(cursor!==null){cursor--;render();}else if(ended()){if(s.level!==null&&s.level<levels.length-1&&won())newGame(s.level+1,levels[s.level+1].rows);else newGame(s.level,s.rows);}else showHint();};
function toggleReplay(){cursor=cursor===null?0:null;revision++;hint=null;pending=false;render();}
$('restart').onclick=()=>{
  if(cursor!==null){cursor++;render();return;}if(ended()){toggleReplay();return;}
  showDialog('RESTART','Start this bar over?','<p>The current move record will be replaced. Completed bars stay marked.</p><div class="row-actions"><button id="keep" class="dialog-button">Keep playing</button><button class="primary dialog-button" id="confirm">Start over</button></div>');
  $('keep').onclick=closeDialog;$('confirm').onclick=()=>newGame(s.level,s.rows);
};
$('replay').onclick=toggleReplay;
const grid=$('grid');
grid.onclick=e=>{const el=e.target.closest('.piece');if(el)playCell(+el.dataset.r,+el.dataset.c,e.detail===0);};
grid.onpointerover=e=>{const el=e.target.closest('.piece');if(el&&e.pointerType!=='touch')setPreview(+el.dataset.r,+el.dataset.c);};
grid.onpointerleave=()=>setPreview(null,null);
grid.onfocusin=e=>{const el=e.target.closest('.piece');if(el){focusCell=[+el.dataset.r,+el.dataset.c];if(el.matches(':focus-visible'))setPreview(...focusCell);}};
grid.onfocusout=()=>setPreview(null,null);
grid.onkeydown=e=>{
  const d={ArrowLeft:[0,-1],ArrowRight:[0,1],ArrowUp:[-1,0],ArrowDown:[1,0]}[e.key];if(!d)return;e.preventDefault();
  const [r,c]=focusCell,rows=cursor===null?current():frames[cursor];
  const nr=Math.min(Math.max(0,r+d[0]),rows.length-1);
  if(nr<0)return;const nc=Math.min(Math.max(0,c+d[1]),rows[nr]-1);
  const dest=grid.querySelector('[data-r="'+nr+'"][data-c="'+nc+'"]');
  if(dest){grid.querySelector('[tabindex="0"]')?.setAttribute('tabindex','-1');dest.tabIndex=0;dest.focus();}
};
function recover(local){
  const action=failedAction;if(!action)return;
  if(local)useLocal();
  failedAction=null;problem='';render();
  if(action==='move')computerTurn();
  else if(action==='certificate'||action==='explore')openProof(action==='explore');
  else showHint();
}
$('retry-solver').onclick=()=>recover(false);
$('local-solver').onclick=()=>recover(true);
render();if(!human()&&!ended())computerTurn();
