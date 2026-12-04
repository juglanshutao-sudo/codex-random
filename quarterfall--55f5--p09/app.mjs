import {showStudy} from './study-ui.mjs';
import {initial,advance,side,landing,legal,choose,replay,encode,decode,directions,arrows} from './engine.mjs';
const $=id=>document.getElementById(id);
const names=['Draw','Ember','Ochre'], colors=['','red','gold'];
const prefs=matchMedia('(prefers-reduced-motion: reduce)');
const delay=ms=>new Promise(resolve=>setTimeout(resolve,prefs.matches?5:ms));
const liveKey='quarterfall.match.v1', shelfKey='quarterfall.shelf.v1';
const newGame=(moves=[],level='club',human=1,mode='cpu')=>({moves,level,human,mode});
let storageFailed=false;
let focusRequest=null;
const edges=['top','right','bottom','left'];
function read(key,fallback){try{return JSON.parse(localStorage.getItem(key))??fallback;}catch{return fallback;}}
function write(key,data){try{localStorage.setItem(key,JSON.stringify(data));}catch{storageFailed=true;}}
function normalized(data){
  if(!data||!Array.isArray(data.moves)||!['club','casual','expert'].includes(data.level)||![1,2].includes(data.human)||!['cpu','local'].includes(data.mode)) return null;
  try{return newGame(decode(encode(data.moves)),data.level,data.human,data.mode);}catch{return null;}
}
let match=normalized(read(liveKey,null))??newGame(), live=replay(match.moves), viewing=null, task=0, busy=false, selected=null;
function freshShelf(fallback=[]){
  const saved=read(shelfKey,null);
  return Array.isArray(saved)?saved.map(normalized).filter(Boolean).slice(0,12):fallback;
}
let archive=freshShelf();
const viewed=()=>viewing?replay(viewing.game.moves.slice(0,viewing.cursor)):live;
const currentGame=()=>viewing?.game??match;
const isHuman=(state,game)=>game.mode==='local'||side(state.count+1)===game.human;
function position(el,i){el.style.setProperty('--x',i%6);el.style.setProperty('--y',Math.floor(i/6));}
function box(el,g,l){const vertical=g%2===0;Object.assign(el.style,{left:vertical?l*100/6+'%':'0',top:vertical?'0':l*100/6+'%',width:vertical?100/6+'%':'100%',height:vertical?'100%':100/6+'%'});}
for(let i=0;i<36;i++){const well=document.createElement('i');well.className='well';position(well,i);$('wells').append(well);}
function stones(board,outcome,entry){
  const layer=$('pieces'), winning=new Set(outcome?.lines.flat()??[]);
  for(const el of [...layer.children]) if(!board.includes(+el.dataset.token)) el.remove();
  board.forEach((id,i)=>{
    if(!id)return;
    let el=layer.querySelector('[data-token="'+id+'"]');
    if(!el){el=document.createElement('div');el.className='piece';el.dataset.token=id;el.innerHTML='<i class="disc '+colors[side(id)]+'"></i>';layer.append(el);
      if(entry&&id===entry.id){position(el,i);el.style.setProperty('--x',[i%6,6,i%6,-1][entry.g]);el.style.setProperty('--y',[-1,Math.floor(i/6),6,Math.floor(i/6)][entry.g]);el.getBoundingClientRect();}
    }
    position(el,i);el.classList.toggle('won',winning.has(i));
  });
}
function dial(g){
  const ticks=Array.from({length:48},(_,i)=>'<path d="M80 '+(i%4===0?13:16)+'v'+(i%4===0?7:3)+'" transform="rotate('+i*7.5+' 80 80)" stroke="#839886" stroke-width="'+(i%4===0?1.6:1)+'"/>').join('');
  return '<svg viewBox="0 0 160 160" aria-hidden="true"><circle cx="80" cy="80" r="76" fill="#f3f4e6" stroke="#9fae99"/><circle cx="80" cy="80" r="69.5" fill="none" stroke="#afbcaa"/>'+ticks+'<g fill="#6b806f" text-anchor="middle" font-size="8" font-family="monospace"><text x="80" y="34">N</text><text x="129" y="83">E</text><text x="80" y="132">S</text><text x="31" y="83">W</text></g><g transform="rotate('+g*90+' 80 80)"><path d="M111 82a31 31 0 0 1-29 29" stroke="#acbbaa" fill="none" stroke-dasharray="3 3"/><path d="M79 79H44m0 0 9-5m-9 5 9 5" stroke="#59806c" fill="none" stroke-width="3" stroke-linecap="round"/><path d="M80 119 69 78l11-27 11 27z" fill="#325a49"/><path d="m80 119-11-41 11 9 11-9z" fill="#dd7759"/><circle cx="80" cy="80" r="6" fill="#f4e8c5" stroke="#466452" stroke-width="2"/></g></svg>';
}
function outline(state){
  $('guide').replaceChildren();
  document.querySelectorAll('.railmark').forEach((e,i)=>e.classList.toggle('active',i===selected));
  if(viewing||busy||state.outcome||selected===null||!isHuman(state,match))return;
  const at=landing(state.board,state.gravity,selected);if(at===undefined)return;
  const stripe=document.createElement('i');stripe.className='stripe';box(stripe,state.gravity,selected);
  const ghost=document.createElement('i');ghost.className='ghost';position(ghost,at);$('guide').append(stripe,ghost);
}
function lanes(state){
  $('lanes').replaceChildren();$('rail').replaceChildren();
  if(state.outcome||viewing){outline(state);return;}
  const g=state.gravity,vertical=g%2===0;
  for(let l=0;l<6;l++){
    let button=document.createElement('button');button.className='lane';button.dataset.lane=l;button.setAttribute('aria-label','Drop in lane '+(l+1)+' toward '+directions[g].toLowerCase());
    const full=landing(state.board,g,l)===undefined;
    button.disabled=full||busy||!isHuman(state,match);box(button,g,l);
    const aim=()=>{selected=l;outline(state);};
    button.onmouseenter=aim;button.onfocus=aim;button.onclick=e=>place(l,e.detail===0);$('lanes').append(button);
    const tick=document.createElement('span');tick.className='railmark'+(full?' blocked':'');tick.dataset.gravity=g;tick.innerHTML='<b>'+(l+1)+'</b><svg viewBox="0 0 12 12"><path d="M6 1v9m-4-4 4 4 4-4" transform="rotate('+(g*90)+' 6 6)" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>';
    const v=(8.4+(l+.5)*83.2/6)+'%';
    Object.assign(tick.style,{left:vertical?v:(g===1?'96%':'4%'),top:vertical?(g===0?'4.4%':'95%'):v,transform:'translate(-50%,-50%)'});
    $('rail').append(tick);
  }
  outline(state);
}
function resultText(state){
  if(!state.outcome)return '';
  return state.outcome.winner?names[state.outcome.winner]+' wins': 'Draw';
}
function history(moves){
  const el=$('history');el.replaceChildren();
  if(!moves.length){el.innerHTML='<p class="empty">Your first drop starts the record.</p>';return;}
  for(let i=moves.length-1;i>=Math.max(0,moves.length-4);i--){
    const s=replay(moves.slice(0,i+1)),g=i%4,who=side(i+1),row=document.createElement('div');
    row.className='recordrow';row.innerHTML='<span class="mono">'+String(i+1).padStart(2,'0')+'</span><i class="sample '+colors[who]+'"></i><span>'+names[who]+' · lane '+(moves[i]+1)+'</span><span class="path" aria-label="Gravity '+directions[g]+(s.gravity!==g?' turns '+directions[s.gravity]:'')+'">'+arrows[g]+(s.gravity!==g?' ↷ '+arrows[s.gravity]:'')+'</span>';
    el.append(row);
  }
}
function display(state=viewed(),phase=null){
  const game=currentGame(),over=state.outcome,g=state.gravity,p=side(state.count+1),moves=(viewing?game.moves.slice(0,viewing.cursor):game.moves);
  $('frame').setAttribute('aria-label','Gravity '+directions[g]);$('turn').textContent='TURN '+String(state.count+(over?0:1)).padStart(2,'0');
  $('matchLabel').textContent=viewing?'Replay':over?'Match complete':'Live match';
  $('now').textContent=arrows[g]+' '+directions[g];$('next').textContent=over?'—':arrows[(g+1)%4]+' '+directions[(g+1)%4];$('dial').innerHTML=dial(g);
  $('emberRole').textContent=game.mode==='local'?'P1':game.human===1?'You':'CPU';$('ochreRole').textContent=game.mode==='local'?'P2':game.human===2?'You':'CPU';
  $('indicator').style.background=over?'#477453':p===1?'#b7533c':'#92701f';
  $('role').textContent=over?'FINAL POSITION':viewing?'REPLAY POSITION':phase?'IN MOTION':game.mode==='local'?names[p].toUpperCase()+' TO PLAY':isHuman(state,game)?'YOUR TURN':'COMPUTER TURN';
  $('headline').textContent=over?resultText(state):phase|| (viewing?'Move '+viewing.cursor:!isHuman(state,game)?'Choosing a lane…':'Choose a lane');
  $('entryCue').textContent=over?'':(viewing?'':arrows[g]+' Enter from '+edges[g]);
  $('instruction').textContent=over?({double:'Both colors aligned after the turn.',full:'The board is full without a line.',four:'Four in a row on the '+(over.phase==='drop'?'drop.':'gravity turn.')}[over.reason]):viewing?'Step through the record below.':phase?'Watch the discs settle.':!isHuman(state,game)?'The computer plays '+names[p]+'.':'Enter from the '+edges[g]+' edge. Drop '+names[p]+' toward '+directions[g].toLowerCase()+'.';
  stones(state.board,over);lanes(state);history(moves);$('review').disabled=!moves.length||busy||!!viewing;
  $('study').disabled=busy;
  $('transport').hidden=!viewing;
  if(viewing){
    $('cursor').max=game.moves.length;$('cursor').value=viewing.cursor;$('scrubLabel').textContent='Move '+viewing.cursor+' / '+game.moves.length;
    $('prev').disabled=!viewing.cursor;$('forward').disabled=viewing.cursor===game.moves.length;$('challenge').disabled=!!over;
  }
  $('coordinates').textContent='Columns 1–6, rows top to bottom.\n'+Array.from({length:6},(_,r)=>state.board.slice(r*6,r*6+6).map(id=>id?(side(id)===1?'E':'O'):'·').join(' ')).join('\n')+'\nE = Ember, O = Ochre.';
}
function save(){
  write(liveKey,match);
  if(live.outcome){
    const code=encode(match.moves);
    archive=[structuredClone(match),...freshShelf(archive).filter(g=>encode(g.moves)!==code)].slice(0,12);write(shelfKey,archive);
  }
}
async function play(lane){
  const version=task, previous=live, next=advance(previous,lane);
  busy=true;selected=null;
  const intermediate={...previous,board:next.dropped};
  display(previous,'Disc dropping');stones(next.dropped,null,{id:next.count,g:previous.gravity});
  await delay(320);if(version!==task)return;
  if(next.outcome?.phase!=='drop'){
    display({...intermediate,gravity:next.gravity,board:next.board},'Gravity turning');await delay(320);
    if(version!==task)return;
  }
  match.moves.push(lane);live=next;busy=false;save();display();restoreBoardFocus();await cpu();
}
async function cpu(){
  if(viewing||live.outcome||isHuman(live,match)||busy)return;
  const version=task;busy=true;display();
  await delay(400);
  if(version!==task)return;
  await play(choose(live,match.level));
}
function restoreBoardFocus(){
  if(!focusRequest || (!live.outcome && !isHuman(live,match)))return;
  const request=focusRequest;focusRequest=null;
  if($('dialog').open || (document.activeElement!==document.body && document.activeElement!==request.origin))return;
  const button=live.outcome?$('review'):($('lanes').querySelector('[data-lane="'+request.lane+'"]:enabled')??$('lanes').querySelector('button:enabled'));
  button?.focus({preventScroll:true});
}
function place(lane,keyboard=false){
  if(busy||viewing||live.outcome||!isHuman(live,match)||!legal(live).includes(lane))return;
  focusRequest=keyboard?{lane,origin:document.activeElement}:null;
  void play(lane);
}
$('frame').addEventListener('click',event=>{
  if(event.target.closest('button'))return;
  const bounds=$('surface').getBoundingClientRect(), {clientX:x,clientY:y}=event,g=live.gravity;
  if([y<bounds.top,x>bounds.right,y>bounds.bottom,x<bounds.left][g]){
    const lane=Math.floor(6*(g%2?(y-bounds.top)/bounds.height:(x-bounds.left)/bounds.width));place(lane);
  }
});
addEventListener('keydown',event=>{
  if(event.defaultPrevented||event.repeat||event.altKey||event.metaKey||event.ctrlKey||$('dialog').open||document.activeElement.closest('input, select, textarea, [contenteditable=true]'))return;
  if(/^[1-6]$/.test(event.key)){event.preventDefault();place(+event.key-1,true);}
});
function modal(title,content){$('dialog').classList.remove('study-dialog');$('dialogTitle').textContent=title;$('dialogBody').innerHTML=content;if(!$('dialog').open)$('dialog').showModal();}
$('close').onclick=()=>$('dialog').close();
$('rules').onclick=()=>modal('How to play','<ol><li>Choose a numbered lane on the arrowed edge, tap the board, or press 1–6. The disc falls in the current direction.</li><li>Four of one color horizontally, vertically, or diagonally wins immediately on the drop.</li><li>Otherwise gravity turns clockwise, and all discs slide in order. Check both colors: one line wins, even for the opponent. If both form lines, the match is a draw.</li><li>A full board without a line is a draw. Full lanes cannot receive a disc.</li></ol><p>The dial shows the current and next direction. The replay shelf stores your last 12 completed matches on this browser.</p>');
$('setup').onclick=()=>{
  modal('New match','<form id="newForm"><label for="mode">Play against</label><select id="mode"><option value="cpu">Computer</option><option value="local">Another person on this device</option></select><div class="formrow" id="computerSettings"><label for="level">Computer level</label><select id="level"><option value="casual">Casual · one move</option><option value="club">Club · two moves</option><option value="expert">Expert · four moves</option></select><label for="human">Your color</label><select id="human"><option value="1">Ember · first</option><option value="2">Ochre · second</option></select></div><p>Starting a match replaces the live position. Completed games stay on the replay shelf.</p><button class="primary">Start match</button></form>');
  $('level').value=match.level;$('mode').value=match.mode;$('human').value=match.human;
  const toggle=()=>$('computerSettings').style.display=$('mode').value==='cpu'?'grid':'none';$('mode').onchange=toggle;toggle();
  $('newForm').onsubmit=e=>{e.preventDefault();start(newGame([], $('level').value,+$('human').value,$('mode').value));$('dialog').close();};
};
function start(game){
  task++;focusRequest=null;busy=false;viewing=null;selected=null;match=game;live=replay(game.moves);save();display();void cpu();
}
function review(game,cursor){
  task++;focusRequest=null;busy=false;selected=null;viewing={game:structuredClone(game),cursor};display();
  $('transport').scrollIntoView({block:'nearest',behavior:prefs.matches?'instant':'smooth'});
}
$('review').onclick=()=>review(match,match.moves.length);
function seek(i){viewing.cursor=i;display();}
$('cursor').oninput=e=>seek(+e.target.value);$('prev').onclick=()=>seek(viewing.cursor-1);$('forward').onclick=()=>seek(viewing.cursor+1);
$('returnLive').onclick=()=>{viewing=null;display();void cpu();};
$('challenge').onclick=()=>{
  if(!viewing||viewed().outcome)return;
  const prefix=viewing.game.moves.slice(0,viewing.cursor), color=side(prefix.length+1);
  modal('Challenge this position','<p>Play as '+names[color]+' against the computer from move '+prefix.length+'. This replaces the live position. Completed replays stay on the shelf.</p><form id="branchForm"><button class="primary">Start challenge</button></form>');
  $('branchForm').onsubmit=e=>{e.preventDefault();start(newGame(prefix,viewing.game.level,color));$('dialog').close();document.querySelector('.table').scrollIntoView({block:'nearest'});};
};
$('shelf').onclick=()=>{
  archive=freshShelf(archive);
  modal('Replay shelf','<p>'+ (storageFailed?'Browser storage is unavailable. Keep a replay code to save this match.':archive.length?'Completed matches on this device.':'Completed matches will appear here.')+'</p><div id="savedGames"></div><div class="shelftools"><label for="shareCode">Current match code</label><input id="shareCode" class="codebox" readonly><form id="loadForm"><label for="loadCode">Open a replay code</label><input id="loadCode" class="codebox" spellcheck="false" placeholder="QF1-…"><button class="primary">Open replay</button><p class="error" id="loadError" role="alert"></p></form></div>');
  $('shareCode').value=encode(currentGame().moves);$('shareCode').onclick=e=>e.currentTarget.select();
  for(const game of archive){const el=document.createElement('button');el.className='shelfitem';el.textContent=resultText(replay(game.moves))+' · '+game.moves.length+' moves ↗';el.onclick=()=>{$('dialog').close();review(game,game.moves.length);};$('savedGames').append(el);}
  $('loadForm').onsubmit=e=>{e.preventDefault();try{const moves=decode($('loadCode').value);$('dialog').close();review(newGame(moves),moves.length);}catch(err){$('loadError').textContent=err.message;}};
};
$('study').onclick=()=>{
  if(busy)return;
  const state=viewed(),game=currentGame();
  const moves=game.moves.slice(0,state.count-(state.outcome?1:0));
  showStudy({moves,liveMove:!viewing&&!state.outcome,modal,commit:(prefix,lane,useLive)=>{
    $('dialog').close();
    if(!useLive)start(newGame([...prefix],game.level,side(prefix.length+1)));
    place(lane,true);
  }});
};
display();void cpu();
