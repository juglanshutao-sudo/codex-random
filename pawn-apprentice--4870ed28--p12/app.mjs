import {START,HUMAN,BOT,coord,notation,moves,beads,boxID,oracle,newGame,advance,frame} from './engine.mjs';

const $ = id => document.getElementById(id);
const KEY = 'pawn-apprentice-4870ed28-v1';
const fresh = () => ({version:1,memory:{},history:[],game:newGame(1962),nextSeed:null});
let state = fresh(), writable = true, disk = null;
let selected = null, tab = 'beads', replay = null;
const sideName = side => side === HUMAN ? '朱红' : '学徒';
const pad = value => String(value).padStart(2,'0');
const piece = red => '<span class="pawn '+(red?'red':'')+'" aria-hidden="true"><i></i><b></b><em></em><u></u></span>';
function restore() {
  try {
    disk = localStorage.getItem(KEY);
    if (disk) {
      const data = JSON.parse(disk);
      if (data.version !== 1 || !Array.isArray(data.history) || !data.game?.log || !data.memory) throw Error();
      state = data;
    } else state = fresh();
    selected = null;
    replay = null;
  } catch { writable = false; }
}
function store() {
  if (!writable) return;
  try {
    if (disk !== localStorage.getItem(KEY)) { restore(); return; }
    const encoded = JSON.stringify(state);
    localStorage.setItem(KEY,encoded);
    disk = encoded;
  } catch { writable = false; }
}
restore();
window.addEventListener('storage',e=>{if(e.key === KEY || !e.key){restore();render();}});
function display() {
  const game = replay ? state.history[replay.index] : state.game;
  const ply = replay ? replay.ply : game.log.length;
  return {game,ply,board:frame(game,ply),last:game.log[ply-1],atEnd:ply === game.log.length && !!game.result};
}
function drawBoard(board,active,last) {
  const legal = active ? moves(board,HUMAN) : [];
  $('board').innerHTML = [...board].map((cell,i)=>{
    const selectable = legal.some(m=>m[0] === i);
    const target = legal.some(m=>m[0] === selected && m[1] === i);
    const occupant = cell === '.' ? '空格' : sideName(cell)+'卒';
    const label = coord(i)+' '+occupant+(target?'，可落子':'');
    const trail = last?.move.includes(i);
    return '<button class="cell '+(selectable?'selectable ':'')+(selected===i?'chosen ':'')+(target?'target ':trail?'last ':'')+'" data-pos="'+i+'" aria-label="'+label+'" '+(selectable||target?'':'disabled')+'>'+ (cell==='.'?'':piece(cell===HUMAN)) +'</button>';
  }).join('');
}
function playCell(pos) {
  if (replay || state.game.result) return;
  const legal = moves(state.game.board,HUMAN);
  const move = legal.find(m=>m[0]===selected && m[1]===pos);
  if (move) {
    advance(state.game,state.memory,move);
    if (state.game.result) state.history.push(structuredClone(state.game));
    selected = null;
    store();
  } else if (legal.some(m=>m[0] === pos)) selected = selected===pos ? null : pos;
  render();
  if (selected !== null) $('board').querySelector('[data-pos="'+selected+'"]').focus({preventScroll:true});
  else if (move && !state.game.result) $('board').querySelector('.selectable')?.focus({preventScroll:true});
  else if (move && state.game.result) $('newRound')?.focus({preventScroll:true});
}
$('board').addEventListener('click',e=>{
  const cell = e.target.closest('[data-pos]');
  if(cell) playCell(Number(cell.dataset.pos));
});
function boxView(game,ply,atEnd) {
  if (atEnd && game.emptyBox) return {board:game.emptyBox,spent:true,items:beads(game.emptyBox,state.memory)};
  // When the replay stops immediately before the apprentice draws, show its box.
  const next = replay && game.log[ply]?.side===BOT ? game.log[ply] : null;
  const entry = next || game.log.slice(0,ply).findLast(m=>m.side===BOT);
  return entry ? {board:entry.before,items:entry.decision.beads,chosen:next?null:entry.decision.token,entry} : null;
}
function analysis(view) {
  const {game,ply,atEnd,board} = view;
  const box = boxView(game,ply,atEnd);
  const trainingShown = tab === 'beads';
  $('beadTab').setAttribute('aria-pressed',trainingShown);
  $('oracleTab').setAttribute('aria-pressed',!trainingShown);
  const count = box ? box.items.filter(i=>i.present).length : 0;
  $('artBeads').innerHTML = '<i></i>'.repeat(count);
  if (!box && trainingShown) {
    $('analysis').innerHTML = '<div class="boxhead"><strong>等待第一手</strong><small>尚未抽珠</small></div><p class="bodycopy">你走一步，学徒就打开对应局面的棋盒。盒里每颗珠子代表一种走法。</p>';
    return;
  }
  const heading = box ? '棋盒 № '+boxID(box.board) : '初始棋盘';
  const extra = box ? (box.spent?'空盒认输':'抽前 '+count+' / '+box.items.length+' 珠') : '朱红先行';
  const solution=oracle(box?.board || board,box?BOT:HUMAN);
  const name=box?'学徒':'朱红';
  let html='<div class="boxhead"><strong>'+heading+'</strong><small>'+extra+'</small></div>';
  if (!trainingShown) html+='<p class="bodycopy">双方走最优着，'+name+'理论'+(solution.win?'胜':'负')+'，'+solution.plies+' 手结束。逐着结果均从'+name+'一方计算。</p>';
  else if (box.spent) html+='<p class="bodycopy">这个局面的珠子已经抽空，惩罚回溯到学徒此前的一手。</p>';
  const entries=box?box.items:solution.options.map(o=>({move:o.move,present:true}));
  for (const row of entries) {
    const decision = box?.chosen === row.token;
    const penalty = atEnd && game.penalty && box?.board === game.penalty.board && game.penalty.token === row.token;
    const exact = solution.options.find(o=>o.move.join()===row.move.join());
    const status = penalty?'本局剔除':!row.present?'此前剔除':decision?'本手抽中':'可抽';
    html+='<div class="ledgerline"><code>'+notation(row.move)+'</code><small class="'+(decision||penalty?'taken':'')+'">'+(box?status:'')+(!trainingShown?(box?' · ':'')+(exact.win?'可胜':'必负')+' / '+exact.plies+' 手':'')+'</small></div>';
  }
  if (atEnd && game.penalty && box?.spent) html+='<p class="notice">回溯至棋盒 № '+boxID(game.penalty.board)+'，剔除 '+notation(game.penalty.move)+'。</p>';
  $('analysis').innerHTML = html;
}
function render() {
  const view = display();
  const {game,ply,board,last,atEnd}=view;
  const active=!replay&&!game.result;
  $('count').textContent=state.history.length;
  const id = replay?replay.index+1:state.history.length+(game.result?0:1);
  $('round').textContent=(replay?'复盘':'对局')+' / '+String(id).padStart(3,'0');
  $('seedLabel').textContent=game.seed;
  $('seedBtn').hidden=!!replay;
  $('status').textContent=replay?'逐手复盘':game.result?(game.result.winner===HUMAN?'朱红获胜':'学徒获胜'):'轮到你落子';
  let hint='点选一枚朱红卒，再点亮圈所示的位置。';
  if (selected!==null) hint='已选 '+coord(selected)+'，点亮圈落子，再点原卒可取消。';
  else if (atEnd) hint=sideName(game.result.winner)+'胜 · '+game.result.reason+(game.penalty?'。学徒剔除 '+notation(game.penalty.move)+'。':'。棋盒保留原有珠子。');
  else if (replay) hint=last?'第 '+ply+' 手 · '+sideName(last.side)+' '+notation(last.move):'开局，朱红先行。';
  else if (last) hint='学徒走了 '+notation(last.move)+'。请选择下一枚朱红卒。';
  $('hint').textContent=hint;
  $('plies').textContent='手数 '+pad(ply)+(replay?' / '+pad(game.log.length):'');
  drawBoard(board,active,last);
  const actions=$('gameActions');
  if (replay) {
    actions.innerHTML='<div class="reviewbuttons"><button class="action secondary" id="prev" aria-label="上一步" '+(!ply?'disabled':'')+'>←</button><label>手数<input id="scrub" aria-label="复盘手数" type="range" min="0" max="'+game.log.length+'" value="'+ply+'"></label><button class="action secondary" id="next" aria-label="下一步" '+(ply===game.log.length?'disabled':'')+'>→</button><button class="action" id="leave">返回棋桌</button></div>';
    $('prev').onclick=()=>setPly(ply-1,'prev');$('next').onclick=()=>setPly(ply+1,'next');
    $('scrub').oninput=e=>setPly(+e.target.value,'scrub');
    $('leave').onclick=()=>{replay=null;render();};
  } else if (game.result) {
    actions.innerHTML='<div class="gamebuttons"><button class="action" id="newRound">再下一局 →</button><button class="action secondary" id="review">复盘本局</button></div>';
    $('newRound').onclick=()=>{
      state.game=newGame(state.nextSeed??((game.seed+1)>>>0));state.nextSeed=null;
      selected=null;tab='beads';store();render();
    };
    $('review').onclick=()=>startReplay(state.history.length-1);
  } else actions.replaceChildren();
  analysis(view);
  $('saved').textContent=writable?'在此浏览器自动保存':'当前浏览器未能保存，刷新会丢失本次操作';
}
function setPly(ply,focus) {replay.ply=ply;render();$(focus)?.focus({preventScroll:true});}
function startReplay(index) {
  selected=null;replay={index,ply:state.history[index].log.length};
  if ($('modal').open) $('modal').close();
  render();
}
function openDialog(html) {$('dialogBody').innerHTML=html;$('modal').showModal();}
$('closeModal').onclick=()=>$('modal').close();
$('modal').addEventListener('click',e=>{if (e.target!==$('modal'))return;const b=$('modal').getBoundingClientRect();if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)$('modal').close();});
$('beadTab').onclick=()=>{tab='beads';render();};$('oracleTab').onclick=()=>{tab='oracle';render();};
$('rules').onclick=()=>openDialog('<h2>玩法说明</h2><ol><li>朱红从下向上走，墨蓝从上向下走。直进一格需要前方为空；斜前一格只能吃对方卒。</li><li>一枚卒抵达对面底线、吃光对手，或让对手无棋可走，即获胜。</li><li>学徒每次从对应棋盒的剩余珠子里随机抽一颗。输局后丢弃最后一手的珠子；若在空盒认输，则惩罚此前抽过的一手。赢局留下所有珠子。</li><li>左右镜像的局面共享一个盒。“精确对照”穷举博弈树，显示同一着法在双方最优应对下的胜负。</li></ol>');
$('archive').onclick=()=>{
  const rows=state.history.map((g,i)=>'<button class="archrow" data-history="'+i+'"><span>第 '+pad(i+1)+' 局 · '+sideName(g.result.winner)+'胜<small>种子 '+g.seed+' · '+g.log.length+' 手 · '+g.result.reason+'</small></span><b>复盘 →</b></button>').reverse().join('');
  openDialog('<h2>对局档案</h2>'+ (rows || '<p>打完第一局后，逐手棋谱与剔除的珠子会收在这里。</p>'));
  $('dialogBody').querySelectorAll('[data-history]').forEach(b=>b.onclick=()=>startReplay(+b.dataset.history));
};
$('seedBtn').onclick=()=>{
  const first=!state.game.log.length;
  const value=first?state.game.seed:state.nextSeed??((state.game.seed+1)>>>0);
  openDialog('<h2>训练种子</h2><p>棋盒记忆相同、走法相同时，相同种子会抽出相同的珠子。</p><form id="seedForm"><label>'+(first?'本局种子':'下一局种子')+'<input type="number" step="1" min="0" max="4294967295" required id="seedInput" value="'+value+'"></label><button class="action">保存种子</button></form>');
  $('seedForm').onsubmit=e=>{
    e.preventDefault();const value=Number($('seedInput').value);
    if(first)state.game=newGame(value);else state.nextSeed=value;
    store();$('modal').close();render();
  };
};
render();
