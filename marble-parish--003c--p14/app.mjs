import {parseBoard,count,occupied,legal,jump,won,solve,notation,compareJumps,branchOutcome} from './engine.mjs';
import {boardSvg,paperBoard,miniature,terrain} from './art.mjs';

const $=id=>document.getElementById(id);
const response=await fetch('./campaign.json');
if (!response.ok) throw Error("Campaign could not be opened.");
const catalog=(await response.json()).map(x=>({...x,board:parseBoard(x.diagram)}));
const key='marble-parish.atlas.1';
let saved={},storageAvailable=true;
try {saved=JSON.parse(localStorage.getItem(key))||{};} catch {saved={};}
if (!saved || typeof saved!=='object' || Array.isArray(saved)) saved={};
const paths={},complete=new Set();
let custom=null;
if (typeof saved.diagram==='string') {
  try {custom={name:'Imported board',diagram:saved.diagram,board:parseBoard(saved.diagram)};} catch {}
}
function entryAt(i) {return i===-1?custom:catalog[i];}
for(const [i,entry] of [...catalog.map((e,i)=>[i,e]),[-1,custom]]) {
  if (!entry) continue;
  const history=saved.paths?.[i];
  let s=entry.board.start;
  paths[i]=[];
  if (!Array.isArray(history) || history.length>22) continue;
  for(const j of history) {
    const m=entry.board.moves[j];
    if(!Number.isInteger(j)||!m||!legal(s,m)) break;
    s=jump(s,m);paths[i].push(j);
  }
  if (i>=0 && won(s,entry.board.target)) complete.add(i);
}
// Completion certificates survive replaying solved campaign boards. Validate each by replay.
const proofs={};
for(const [i,e] of catalog.entries()) {
  const p=saved.proofs?.[i];
  if (!Array.isArray(p) || p.length!==count(e.board.start)-1) continue;
  let s=e.board.start;
  if(p.every(j=>{
    const m=e.board.moves[j];
    if(!Number.isInteger(j)||!m||!legal(s,m)) return false;
    s=jump(s,m);return true;
  }) && won(s,e.board.target)){proofs[i]=p;complete.add(i);}
}
let index=Number.isInteger(saved.index)&&entryAt(saved.index)?saved.index:0;
let board,state,selected=null,focus=0,message='';
function store() {
  try {localStorage.setItem(key,JSON.stringify({index,paths,proofs,diagram:custom?.diagram}));}
  catch {storageAvailable=false;}
}
function enter(i) {
  index=i;board=entryAt(i).board;
  paths[i]??=[];
  state=paths[i].reduce((s,j)=>jump(s,board.moves[j]),board.start);
  selected=null;focus=board.holes.findIndex((_,j)=>occupied(state,j));message='';
  store();render();
}
const formatIndex=i=>String(i+1).padStart(2,'0');
const targetName=()=>board.holes[board.target].label;
function locationLabel() {return index<0?'CUSTOM PLATE':`PLATE ${formatIndex(index)} / ${String(catalog.length).padStart(2,"0")}`;}
function positionNotice(moves, ended) {
  if (ended) {
    return index>=0 && complete.size===catalog.length
      ? 'Parish route complete. All five finishes are recorded.'
      : 'Plate complete. One marble rests on '+targetName()+'.';
  }
  if (moves.length) return message || 'Select a marble, then select a marked landing hole.';
  const survivor=board.holes.find((_,i)=>occupied(state,i));
  const outcome=count(state)===1
    ? `The last marble is at ${survivor.label}. This plate requires ${targetName()}.`
    : 'No legal jumps remain.';
  if (paths[index].length) return outcome+' Undo a jump to try a different route.';
  return outcome+' Study this position, edit the board, or choose a campaign plate.';
}
function render() {
  const moves=board.moves.filter(m=>legal(state,m)),ended=won(state,board.target);
  const history=paths[index],entry=entryAt(index);
  $('folio').textContent='PEG SOLITAIRE   /   '+locationLabel();
  $('title').textContent=entry.name;
  const opening=index<0 ? `Opening marbles: ${count(board.start)}.` : `${count(board.start)-1} jumps from the start.`;
  $('metadata').textContent=`Leave one marble on the diamond at ${targetName()}. ${opening}`;
  $('stageLabel').textContent='FINISH ◇ '+targetName();
  const destinations=moves.filter(m=>m.from===selected).map(m=>m.to);
  $('board').innerHTML=boardSvg(board,state,selected,destinations,focus);
  $('undo').disabled=!history.length;
  $('hint').disabled=ended||!moves.length;
  $('restart').disabled=!history.length;
  $('next').hidden=!(ended&&index>=0&&index<catalog.length-1);
  $('notice').textContent=positionNotice(moves,ended)+(storageAvailable?'':' Browser storage is unavailable; this session is temporary.');
  $('editStalled').hidden=index!==-1||ended||moves.length>0;
  $('progress').textContent=complete.size+' / '+catalog.length;
  $('routes').innerHTML=catalog.map((e,i)=>`<button class="route" data-route="${i}" aria-current="${index===i}" aria-label="${e.name}${complete.has(i)?', completed':''}"><span class="route-id">${formatIndex(i)}</span><span class="route-name">${e.name}</span>${complete.has(i)?'<span aria-hidden="true">✓</span>':''}${miniature(e.board)}</button>`).join('');
  $('pegs').textContent=count(state)+(count(state)===1?' marble':' marbles');
  if (history.length) {
    $('history').innerHTML='<ol>'+history.map(j=>`<li>${notation(board,board.moves[j])}</li>`).join('')+'</ol>';
    $('history').firstChild.scrollTop=$('history').firstChild.scrollHeight;
  } else $('history').textContent='Your jumps will appear here.';
  const label=index<0?'Imported puzzle':entry.name;
  $('sheet').innerHTML=`<div class="sheet-head">Marble Parish · PEG SOLITAIRE</div><p class="eyebrow">${locationLabel()}</p><h1>${label}</h1><p>Leave one marble at ${targetName()}. Jump across one adjacent marble into the empty hole immediately beyond it, horizontally or vertically. Remove the jumped marble.</p>${paperBoard(board)}<p class="print-legend">● Marble &emsp; ○ Empty hole &emsp; ◇ Finish &emsp; Coordinates read column then row.</p><h2>Jump record</h2><div class="write-grid">${Array.from({length:count(board.start)-1},(_,i)=>`<span>${i+1}.</span>`).join('')}</div>`;
}
$('stage').insertAdjacentHTML('afterbegin',terrain());
function recordMove(m) {
  state=jump(state,m);paths[index].push(board.moves.indexOf(m));focus=m.to;selected=null;message='';
  if (won(state,board.target)&&index>=0) {
    complete.add(index);proofs[index]=[...paths[index]];
  } else if(board.moves.some(m=>legal(state,m))) message=notation(board,m)+'. Removed '+board.holes[m.over].label+'.';
  store();
}
function choose(i,keyboard=false) {
  focus=i;const m=board.moves.find(m=>m.from===selected&&m.to===i&&legal(state,m));
  if (m) recordMove(m);
  else if (occupied(state,i)) {
    const options=board.moves.filter(m=>m.from===i&&legal(state,m));
    selected=selected===i?null:i;
    message=selected===null?'Selection cleared.':options.length?`From ${board.holes[i].label}, land on ${options.map(m=>board.holes[m.to].label).join(' or ')}.`:`The marble at ${board.holes[i].label} has no legal jump.`;
  } else message=selected===null?'Select a marble before choosing its landing hole.':'That landing is unavailable. Choose a marked hole or another marble.';
  if(won(state,board.target)&&!m) message='Plate complete. One marble rests on '+targetName()+'.';
  render();if(keyboard) $('board').querySelector(`[data-i="${focus}"]`).focus();
}
$('board').onclick=e=>{const button=e.target.closest('[data-i]');if(button)choose(Number(button.dataset.i));};
$('board').onkeydown=e=>{
  const i=Number(e.target.closest('[data-i]')?.dataset.i);
  if(!Number.isInteger(i))return;
  if(e.key==='Enter'||e.key===' '){e.preventDefault();choose(i,true);return;}
  const delta={ArrowDown:[0,1],ArrowUp:[0,-1],ArrowLeft:[-1,0],ArrowRight:[1,0]}[e.key];
  if(!delta)return;
  e.preventDefault();const p=board.holes[i];
  for(let d=1;d<=7;d++) {
    const to=board.holes.findIndex(h=>h.x===p.x+d*delta[0]&&h.y===p.y+d*delta[1]);
    if(to>=0){focus=to;e.target.closest('[data-i]').setAttribute('tabindex','-1');const dest=$('board').querySelector(`[data-i="${to}"]`);dest.setAttribute('tabindex','0');dest.focus();return;}
  }
};
$('routes').onclick=e=>{const r=e.target.closest('[data-route]');if(r)enter(Number(r.dataset.route));};
$('next').onclick=()=>enter(index+1);
$('undo').onclick=()=>{paths[index].pop();enter(index);};
function open(html){$('dialogBody').innerHTML=html;if(!$('dialog').open)$('dialog').showModal();}
$('close').onclick=()=>$('dialog').close();
$('restart').onclick=()=>{open('<h2>Restart this plate?</h2><p>Clear the jump ledger and return to the opening position. Completed plates stay recorded.</p><div class="dialog-actions"><button id="cancelReset" class="dialog-btn">Keep playing</button><button id="doReset" class="dialog-btn primary">Restart board</button></div>');$('cancelReset').onclick=()=>$('dialog').close();$('doReset').onclick=()=>{paths[index]=[];$('dialog').close();enter(index);};};
$('rules').onclick=()=>open('<h2>How to play</h2><p>Leave one marble in the hole marked with a <b>diamond ◇</b>. Jump one marble over an adjacent marble into the empty hole immediately beyond it. Remove the marble in the middle.</p><ul><li>Jump horizontally or vertically, one marble at a time.</li><li>Select a marble to mark its possible landings. Select a marked hole to jump.</li><li>Use Tab to focus the board, arrow keys to move between holes, and Enter or Space to select.</li><li>If you run out of jumps, Undo takes you back one move. Show a hint identifies a jump on a winning route if one exists.</li></ul><p>The route index records completed plates. Your current position and jump history are saved on this browser. Print plate gives you the opening puzzle on paper.</p>');
$('print').onclick=()=>window.print();
$('hint').onclick=()=>{
  const result=solve(board,state);
  if(result.status==='solved'&&result.path.length){
    const m=result.path[0];selected=m.from;focus=m.from;
    message='Hint · '+notation(board,m)+', jumping over '+board.holes[m.over].label+'. Select '+board.holes[m.to].label+' to play it.';
  }else{selected=null;message=result.status==='limit'?'The search reached its limit. Try a legal jump to explore further.':'This position cannot finish at '+targetName()+'. '+(paths[index].length?'Undo a jump to try another route.':'Study the endpoint or edit the imported board.');}
  render();
};
$('custom').onclick=()=>{
  open('<h2>Import a board</h2><p>Draw up to 22 holes in equal-length rows (at most 7 × 7). Use <code>#</code> outside the board, <code>.</code> for a hole, <code>o</code> for a marble, <code>*</code> for an empty finish or <code>@</code> for an occupied finish.</p><label class="field" for="diagram">Board diagram</label><textarea id="diagram" spellcheck="false" rows="7"></textarea><p id="bad" class="err" role="alert"></p><button id="load" class="dialog-btn primary">Open puzzle</button>');
  $('diagram').value=custom?.diagram??'oo*#\n#...';
  $('load').onclick=()=>{try{const b=parseBoard($('diagram').value),diagram=b.rows.join('\n');if(diagram!==custom?.diagram){custom={name:'Imported board',diagram,board:b};paths[-1]=[];}
    $('dialog').close();enter(-1);
  }catch(e){$('bad').textContent=e.message;}};
};
function coordinates(mask) {
  return board.holes.filter((_,i)=>occupied(mask,i)).map(h=>h.label).join(', ');
}
$('compare').onclick=()=>{
  const report=compareJumps(board,state);
  const target=targetName();
  const summary=report.endpoints
    ? 'One-marble finishes found: '+coordinates(report.endpoints)+'.'
    : report.complete?'No one-marble finish is reachable.':'No one-marble finish has been confirmed.';
  const descriptions={
    winning:'Can finish at '+target, losing:'Cannot finish at '+target, undetermined:'Undetermined'
  };
  const rows=report.branches.map((branch,i)=>{
    const result=branchOutcome(branch,board.target);
    const endpoints=coordinates(branch.endpoints);
    const detail=endpoints
      ? (branch.complete?'Finishes: ':'Confirmed finishes: ')+endpoints
      : (branch.complete?'No one-marble finish':'No finish confirmed yet');
    return `<li class="branch-row"><div><b class="jump-coords">${notation(board,branch.move)}</b><span class="branch-verdict ${result}">${descriptions[result]}</span></div><div><small>${detail}</small><button class="branch-play" data-branch="${i}" aria-label="Play ${notation(board,branch.move)}">Play jump</button></div></li>`;
  }).join('');
  const limit=report.complete?'All one-marble outcomes are resolved.':
    'Search limit reached. Listed finishes are confirmed. Unexplored routes may reach other holes.';
  open(`<h2>Compare jumps</h2><p>Which next jumps can still leave one marble at <b>${target}</b>?</p><p class="branch-summary">${summary}</p>${rows?'<ul class="branch-list">'+rows+'</ul>':'<p>No legal jumps from this position.</p>'}<p class="sample">${rows?limit+' ':''}${report.expanded.toLocaleString('en-US')} positions expanded · ${report.budget.toLocaleString('en-US')} limit</p>`);
  $('dialogBody').querySelectorAll('[data-branch]').forEach(button=>{
    button.onclick=()=>{
      const m=report.branches[Number(button.dataset.branch)].move;
      $('dialog').close(); recordMove(m); render();
    };
  });
};
$('editStalled').onclick=()=>$('custom').click();
$('study').onclick=()=>{
  open('<h2>Study this position</h2><p>Choose a hypothetical finishing hole. Analysis starts from the marbles currently on the board.</p><label class="field" for="endpoint">One-marble endpoint</label><select id="endpoint"></select><div id="answer-box" aria-live="polite"></div>');
  $('endpoint').innerHTML=board.holes.map((h,i)=>`<option value="${i}" ${board.target===i?'selected':''}>${h.label}${board.target===i?' · plate finish':''}</option>`).join('');
  function analyse(){
    const t=Number($('endpoint').value),result=solve(board,state,t),label=board.holes[t].label;
    let explanation='';
    if(result.status==='excluded'){
      const cert=result.certificate,marks=board.holes.filter((_,i)=>occupied(cert.witness,i)).map(h=>h.label);
      explanation=`<h3>Excluded by parity</h3><p>Circle these holes: <b>${marks.join(', ')}</b>. An occupied circled hole counts as one. The current parity is <b>${cert.currentParity}</b>; one marble on ${label} would give <b>${cert.targetParity}</b>.</p><p>Each possible jump touches zero or two circled holes, so the count stays even or stays odd through every jump.</p>`;
    }else if(result.status==='solved'){
      explanation=`<h3>Reachable in ${result.path.length} jumps</h3><p>The position classes match. A legal route to ${label} confirms reachability.</p>`+(result.path.length?`<details><summary>Reveal the jump sequence</summary><ol class="answer-list">${result.path.map(m=>`<li>${notation(board,m)}</li>`).join('')}</ol></details>`:'<p>The marble is already in place.</p>');
    }else if(result.status==='unreachable'){
      explanation=`<h3>Same class, no route</h3><p>The parity checks pass, but exhaustive search ruled out every legal continuation to ${label}. Matching parities alone cannot prove a solution exists.</p>`;
    }else explanation='<h3>Search limit reached</h3><p>The parity checks pass. This search stopped before it could determine reachability.</p>';
    $('answer-box').innerHTML=explanation+`<p class="sample">${board.basis.length} independent parity checks · ${result.visited} searched positions</p>`;
  }
  $('endpoint').onchange=analyse;analyse();
};
enter(index);
