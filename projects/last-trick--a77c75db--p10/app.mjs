import {choices,createState,legal,play,readRecord,replay,winningCard} from './engine.mjs';
import {deals} from './deals.mjs';
const $ = id => document.getElementById(id);
const seats = ['北','东','南','西'], directions = ['north','east','south','west'];
const symbols = {S:'♠',H:'♥',D:'♦',C:'♣'}, suitName = {S:'黑桃',H:'红桃',D:'方块',C:'梅花',N:'无将'};
const pip = c => c[1] === 'T' ? '10' : c[1];
const face = c => symbols[c[0]] + pip(c);
const red = c => 'HD'.includes(c[0]) ? ' red' : '';
const key = 'last-trick.session.1';
let record, activeDeal, cursor=null, hints=false;
for (const d of deals) $('puzzles').add(new Option(d.number+' · '+d.name,d.number));
function matchDeal() {
  const b=record.board;
  return deals.find(d=>d.board.leader===b.leader && d.board.target===b.target && d.board.trump===b.trump &&
    d.board.hands.every((hand,i)=>hand.join(' ')===(b.hands[i].join(' '))));
}
function install(r) {
  record=r; activeDeal=matchDeal(); hints=false; cursor=null;
  $('puzzles').querySelector('[value="custom"]')?.remove();
  if (!activeDeal) $('puzzles').add(new Option('自定义残局','custom'));
  $('puzzles').value=activeDeal?.number??'custom';
}
function newDeal(d) {install({format:'last-trick/1',board:d.board,actions:[]});}
function remember() {
  try {localStorage.setItem(key,JSON.stringify({record,cursor}));}
  catch {$('notice').textContent='浏览器无法保存进度，可导出牌谱。';}
}
function defend() {
  let state=replay(record.board,record.actions);
  while (legal(state).length && state.turn%2) {
    const options=Object.entries(choices(state));
    const min=Math.min(...options.map(x=>x[1]));
    const [card]=options.find(x=>x[1]===min);
    record.actions.push({seat:state.turn,card}); state=play(state,card);
  }
}
function finishAction() {remember();render();}
function commit(card) {
  if (cursor!==null) return;
  const s=replay(record.board,record.actions);
  if (s.turn%2 || !legal(s).includes(card)) return;
  record.actions.push({seat:s.turn,card});hints=false;defend();finishAction();
  const next=document.querySelector('.active button.card:not(:disabled)')||$('review');
  next?.focus({preventScroll:true});
}
function buildSeat(s,i,isLive) {
  const section=document.createElement('div');
  const turn=s.turn===i && legal(s).length>0;
  section.className='seat '+directions[i]+(turn?' active':'');
  const label=document.createElement('div');label.className='seat-label';
  label.innerHTML='<b>'+'NESW'[i]+'</b>'+seats[i]+'座<span>'+(i%2?'防守':'你方')+'</span>';
  section.append(label);
  const hand=document.createElement('div');hand.className='hand';
  const canClick=isLive && turn && !(i%2);
  for (const card of s.hands[i]) {
    const el=document.createElement(canClick?'button':'span');
    el.className='card'+red(card);el.innerHTML='<b>'+pip(card)+'</b><i>'+symbols[card[0]]+'</i>';
    el.setAttribute('aria-label',seats[i]+'座 '+suitName[card[0]]+pip(card));
    if(canClick) {el.dataset.card=card;el.disabled=!legal(s).includes(card);el.onclick=()=>commit(card);}
    hand.append(el);
  }
  if(!s.hands[i].length){hand.innerHTML='<span class="emptyhand">已出完</span>';}
  section.append(hand);return section;
}
function reason(trick,trump) {
  const top=trick.cards.find(a=>a.seat===trick.winner).card;
  return top[0]===trump && top[0]!==trick.cards[0].card[0] ? '将吃' : '同花最大';
}
function firstLoss() {
  let state=createState(record.board);
  for(const [index,action] of record.actions.entries()){
    if(state.turn%2===0){
      const options=choices(state);
      if(options[action.card]<Math.max(...Object.values(options))) return index;
    }
    state=play(state,action.card);
  }
  return -1;
}
function render() {
  const b=record.board,n=cursor??record.actions.length;
  const s=replay(b,record.actions.slice(0,n)), complete=s.tricks.length===3;
  const live=cursor===null; const last=s.tricks.at(-1);
  $('number').textContent='NO. '+(activeDeal?.number??'—');
  $('title').textContent=activeDeal?.name??'自定义残局';
  $('strain').textContent=b.trump==='N'?'NT · 无将':symbols[b.trump]+' '+suitName[b.trump]+'将';
  $('counter').textContent='第 '+Math.min(3,s.tricks.length+1)+' / 3 墩';
  $('score').textContent=s.won;$('target').textContent=b.target;$('goal').textContent='南北目标 '+b.target+' 墩';
  $('table').replaceChildren(...seats.map((_,i)=>buildSeat(s,i,live)));
  const mid=document.createElement('div');mid.className='middle';
  const table=s.table.length?s.table:last?.cards;
  if (table) {
    const top=winningCard(table,b.trump);
    mid.innerHTML='<div class="plays">'+table.map(a=>'<span class="played '+(a.seat===top.seat?'winner':'')+'">'+seats[a.seat]+'<b class="'+red(a.card)+'">'+face(a.card)+'</b></span>').join('')+'</div><span class="centertext">'+(s.table.length?'当前领先 · '+seats[top.seat]+'座':'上一墩 · '+seats[top.seat]+'座赢')+'</span>';
  } else mid.innerHTML='<div class="compass" aria-hidden="true"><b>♠</b></div><span class="centertext">'+seats[b.leader]+'座首引</span>';
  $('table').append(mid);
  const result= s.won>=b.target?'挑战成功':'未达目标';
  $('status').textContent=!live?'复盘 · 第 '+n+' / '+record.actions.length+' 着':complete?result+' · 南北取得 '+s.won+' 墩':seats[s.turn]+'座出牌 · '+(s.table.length?(s.hands[s.turn].some(c=>c[0]===s.table[0].card[0])?'请跟'+suitName[s.table[0].card[0]]:'缺门，可垫牌或将吃'):'请选择首引');
  if (b.trump==='N' && $('status').textContent.includes('缺门')) $('status').textContent=seats[s.turn]+'座出牌 · 缺门，可自由垫牌';
  $('hint').disabled=complete||!live;$('hint').textContent=hints?'收起提示':'分析选牌';
  $('hintbox').hidden=!hints||!live||complete;
  if (!$('hintbox').hidden) $('hintbox').textContent='最佳防守下，南北最终可获　'+Object.entries(choices(s)).map(([c,v])=>face(c)+' → '+v+' 墩').join('　');
  $('ledger').innerHTML=Array.from({length:3},(_,i)=>{
    const t=s.tricks[i];return '<div class="ledgerrow"><i class="tick '+(t?(t.winner%2?'lose':'win'):'')+'"></i><div class="'+(t?'':'pending')+'">第 '+(i+1)+' 墩　'+(t?seats[t.winner]+'座赢':'待结算')+'<b>'+(t?t.cards.map(a=>seats[a.seat]+face(a.card)).join(' ' )+' · '+reason(t,b.trump):'—')+'</b></div></div>';
  }).join('');
  $('review').textContent=live?'逐着复盘':'返回实战';$('review').disabled=!record.actions.length;
  $('replaybox').hidden=live;
  if(!live){
    $('mistake').hidden=firstLoss()<0;
    $('cursor').max=record.actions.length;$('cursor').value=n;
    $('next').disabled=n>=record.actions.length;$('prev').disabled=n===0;
    $('branch').disabled=complete||s.turn%2===1||n>=record.actions.length;
    if (n<record.actions.length) {
      const options=choices(s),vals=Object.values(options);
      const best=s.turn%2 ? Math.min(...vals):Math.max(...vals),a=record.actions[n],selected=options[a.card];
      $('analysis').textContent='下一着 '+seats[a.seat]+face(a.card)+'。南北最终可获 '+selected+' 墩。此刻最佳选择 '+Object.keys(options).filter(c=>options[c]===best).map(face).join('、')+'（'+best+' 墩）。'+(s.turn%2===0 && selected<best?'这一步少保 '+(best-selected)+' 墩。':'');
    } else $('analysis').textContent=complete?result+'。南北最终 '+s.won+' 墩，目标 '+b.target+' 墩。':'已到当前实战位置。';
  }
}
$('hint').onclick=()=>{hints=!hints;render();};
$('puzzles').onchange=()=>{newDeal(deals.find(d=>d.number===$('puzzles').value));$('notice').textContent='';finishAction();};
$('restart').onclick=()=>{install({...record,actions:[]});defend();finishAction();};
function reviewAt(n){cursor=n;hints=false;finishAction();}
$('review').onclick=()=>{reviewAt(cursor===null?0:null);if(cursor!==null)$('replaybox').scrollIntoView({block:'nearest'});};
$('mistake').onclick=()=>{const loss=firstLoss();if(loss>=0)reviewAt(loss);};
$('prev').onclick=()=>reviewAt(Math.max(0,cursor-1));
$('next').onclick=()=>reviewAt(Math.min(record.actions.length,cursor+1));
$('cursor').oninput=()=>reviewAt(Number($('cursor').value));
$('resume').onclick=()=>reviewAt(null);
$('branch').onclick=()=>{record.actions=record.actions.slice(0,cursor);cursor=null;defend();finishAction();};
$('rules').onclick=()=>$('help').showModal();
$('export').onclick=()=>{const a=document.createElement('a'),url=URL.createObjectURL(new Blob([JSON.stringify(record,null,2)+'\n'],{type:'application/json'}));
  a.href=url;a.download='last-trick-'+(activeDeal?.number??'custom')+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
$('import').onclick=()=>$('file').click();
$('file').onchange=async()=>{
  try {
    const f=$('file').files[0];if(!f)return;if(f.size>65536)throw Error('文件超过 64 KiB');
    const r=readRecord(JSON.parse(await f.text()));install(r);defend();
    $('notice').textContent='已验证并载入牌谱。';finishAction();
  }catch(e){$('notice').textContent='导入失败：'+e.message;}
  finally{$('file').value='';}
};
try {
  const saved=JSON.parse(localStorage.getItem(key)||'null');
  if(saved){install(readRecord(saved.record));defend();cursor=Number.isInteger(saved.cursor)&&saved.cursor>=0&&saved.cursor<=record.actions.length?saved.cursor:null;}
  else newDeal(deals[0]);
} catch {newDeal(deals[0]);$('notice').textContent='已恢复默认牌局。';}
render();
