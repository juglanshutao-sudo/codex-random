import {IDS, TRAITS, coord, traits, fresh, play, replay, record, readRecord, choose, threats, winningCells, analysis} from './engine.mjs';
import {pieceSVG} from './pieces.mjs';

const $ = id => document.getElementById(id);
const storageKey = 'fourfold-gift-v1';
const dialog = $('dialog');
let mode='solo', moves=[], live=fresh(), cursor=null, selected=null, timer=null, storageNotice='';
const serial = i => String(i).padStart(2,'0');
const label = i => '#' + serial(i) + ' ' + traits(i).join(' · ');
const player = n => mode==='solo' ? ['你','电脑'][n] : ['玩家一','玩家二'][n];
const current = () => cursor===null ? live : replay(moves.slice(0,cursor));
const myTurn = () => cursor===null && (mode==='duo' || live.actor===0);
function persist(){
  try { localStorage.setItem(storageKey,JSON.stringify(record(mode,moves)));storageNotice=''; }
  catch {storageNotice='本机保存不可用，可在菜单导出棋谱';}
}
function restore(){
  try {
    const saved=localStorage.getItem(storageKey);
    if (saved) {const data=readRecord(JSON.parse(saved));mode=data.mode;moves=data.actions;live=data.state;}
  } catch {storageNotice='旧棋谱无法读取，已打开空棋盘';}
}
function setGame(data){
  const parsed=readRecord(data);
  clearTimeout(timer);timer=null;
  mode=parsed.mode;moves=parsed.actions;live=parsed.state;selected=null;cursor=null;
  persist();dialog.close();draw();schedule();
}
function commit(action){
  live=play(live,action);moves.push(action);selected=null;
  persist();draw();schedule();
  if(matchMedia('(max-width:740px)').matches && (myTurn() || live.phase==='end')){
    const target=live.phase==='give'?document.querySelector('.reserve'):document.querySelector('.turn');
    const rect=target.getBoundingClientRect();
    if(rect.top<0 || rect.top>innerHeight*.62)target.scrollIntoView({block:'start',behavior:'instant'});
  }
}
function schedule(){
  clearTimeout(timer);timer=null;
  if (mode==='solo' && cursor===null && !dialog.open && live.phase!=='end' && live.actor===1)
    timer=setTimeout(()=>{timer=null;commit(choose(live));},360);
}
function modal(title,html){
  clearTimeout(timer);timer=null;
  $('dialog-title').textContent=title;$('dialog-body').innerHTML=html;
  if (!dialog.open)dialog.showModal();
}
dialog.addEventListener('close',schedule);
$('close').onclick=()=>dialog.close();
dialog.addEventListener('click',e=>{if(e.target===dialog){const r=dialog.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dialog.close();}});
function confirmReplace(title, action){
  if(!moves.length){action();return;}
  modal(title,'<p class="dialog-copy">当前棋局将被替换。需要保留时，可先导出棋谱。</p><div class="actions"><button class="primary" id="accept">继续</button><button class="sub" id="backup">导出当前棋谱</button><button class="sub" id="cancel">返回</button></div>');
  $('accept').onclick=action;$('backup').onclick=exportFile;$('cancel').onclick=menu;
}
function exportFile(){
  const url=URL.createObjectURL(new Blob([JSON.stringify(record(mode,moves),null,2)+'\n'],{type:'application/json'}));
  const a=document.createElement('a');a.href=url;a.download='fourfold-'+String(moves.length)+'-moves.json';a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function menu(){
  modal('对局菜单','<div class="actions"><button class="sub" id="solo">新开人机对局<small>你先赠子，电脑回应</small></button><button class="sub" id="duo">新开同屏双人局<small>两位玩家在同一台设备交替操作</small></button><button class="sub" id="puzzle">残局练习 · 最后四枚<small>从真实棋谱继续，与电脑对弈</small></button><button class="sub" id="export">导出棋谱 JSON</button><button class="sub" id="load">导入棋谱 JSON</button></div>');
  for(const m of ['solo','duo'])$(m).onclick=()=>confirmReplace('开始新局？',()=>setGame(record(m,[])));
  $('puzzle').onclick=async()=>{
    try {
      const response=await fetch('./fixtures/four-gifts.json');if(!response.ok)throw Error('缺少残局文件');
      const data=await response.json();readRecord(data);
      confirmReplace('进入残局练习？',()=>setGame(data));
    } catch {modal('残局读取失败','<p>请通过本地 HTTP 服务打开，并检查 fixtures 目录。</p>');}
  };
  $('export').onclick=exportFile;$('load').onclick=()=>$('import').click();
}
$('menu').onclick=menu;
$('import').onchange=async event=>{
  const file=event.target.files[0];event.target.value='';if(!file)return;
  try{
    if(file.size>65536)throw Error('文件过大，上限 64 KiB');
    let data;try{data=JSON.parse(await file.text());}catch{throw Error('文件并非有效 JSON');}
    readRecord(data);confirmReplace('导入这份棋谱？',()=>setGame(data));
  } catch(e){
    modal('导入失败','<p id="error" role="alert"></p><p class="action-hint">当前对局仍可继续。</p><button id="retry" class="sub">重新选择文件</button>');
    $('error').textContent=e.message;$('retry').onclick=()=>$('import').click();
  }
};
$('rules').onclick=()=>{
  modal('玩法','<ol class="rule-list"><li>先手从棋子盘选一枚，送给对手。</li><li>接子的人任选一个空格落下，然后为对手挑下一枚。</li><li>四枚在同一横行、竖列或长对角线共享任意一种性状，刚落子的人立刻获胜。棋盘填满且无人连线即和棋。</li></ol><div class="rule-sample">'+pieceSVG(0)+pieceSVG(15)+'</div><p class="dialog-copy">十六枚棋子各具四种性状。看颜色（麦金／朱红）、轮廓（圆／方）、中心（实心／穿孔）、表面（素面／刻纹）。</p><button class="primary" id="understood">回到棋桌</button>');
  $('understood').onclick=()=>dialog.close();
};
function draw(){
  const s=current(), placed=s.board.filter(i=>i>=0).length, reviewing=cursor!==null, human=myTurn(), end=s.phase==='end', place=s.phase==='place';
  const who=player(s.actor), target=player(1-s.actor);
  $('context').textContent=(mode==='solo'?'人机对局':'同屏双人')+' / '+(reviewing?'棋谱复盘':end?'对局结束':who+'的回合');
  $('headline').textContent=end?(s.winner===null?'满盘和棋。':mode==='solo'?(s.winner===0?'你赢了。':'你输了。'):player(s.winner)+'获胜。'):
    place?(mode==='solo'&&s.actor===0?'落下收到的棋子。':who+'落子。'):(mode==='solo'&&s.actor===0?'挑一枚，赠给对手。':who+'赠子。');
  $('prompt').textContent=reviewing?'正在查看第 '+cursor+' / '+moves.length+' 手。可逐手检查，或从这里续局。':
    end?(s.winner===null?'十六枚已落定，没有共同属性线。':'高亮格组成胜线，每条线的共同属性列于棋盘下方。'):
    place?(human?'点击棋盘空位，放入 '+label(s.hand)+'。':'电脑正在选择落点。'):
    human?'先选棋子盘中的一枚，再确认赠出。':'电脑正在挑选送给你的棋子。';
  $('turn-icon').innerHTML=place?pieceSVG(s.hand):'';
  $('filled').innerHTML='<b>'+serial(placed)+'</b> / 16 已落';
  $('available').innerHTML='<b>'+serial(s.pool.length)+'</b> / 16 待赠';
  const winning=new Set(s.lines.flatMap(l=>l.cells));
  const prefix=reviewing?moves.slice(0,cursor):moves;
  const lastIndex=prefix.length-(prefix.length%2?2:1);
  const last=lastIndex>=1?prefix[lastIndex]:null;
  $('board').innerHTML=s.board.map((p,i)=>{
    const active=place&&human&&p<0&&!reviewing;
    return '<button class="cell '+(p<0?'empty ':'')+(active?'can ':'')+(i===last?'last ':'')+(winning.has(i)?'win':'')+'" data-cell="'+i+'" aria-label="'+coord(i)+' '+(p<0?'空位':label(p))+'" title="'+coord(i)+' '+(p<0?'空位':label(p))+'" '+(active?'':'disabled')+'>'+(p<0?'':pieceSVG(p))+'</button>';
  }).join('');
  $('rack').innerHTML=IDS.map(i=>{
    const avail=s.pool.includes(i), active=avail&&human&&!reviewing&&!end&&!place;
    return '<button class="piece '+(avail?'':'used ')+(i===selected?'selected':'')+'" data-piece="'+i+'" aria-label="'+label(i)+(avail?'':' 已取出')+'" title="'+label(i)+'" aria-pressed="'+(i===selected)+'" '+(active?'':'disabled')+'>'+(avail?pieceSVG(i):'')+'<small>'+serial(i)+'</small></button>';
  }).join('');
  $('line-proof').innerHTML=s.lines.length?'<div class="proof"><strong>共同属性</strong>'+s.lines.map(l=>l.cells.map(coord).join(' · ')+'　'+l.attributes.join('、')).join('<br>')+'</div>':'';
  $('selection-label').textContent=selected!==null?'已选棋子':place?'收到的棋子':'选子信息';
  $('details').textContent=selected!==null?label(selected):place?label(s.hand):end?'本局棋谱可导出或逐手回看。':reviewing?'回到对局，或从此处续局。':human?'选择一枚，查看它的四种性状。':'等待电脑赠子。';
  const confirm=$('confirm');
  confirm.disabled=!(human&&selected!==null&&!place&&!end&&!reviewing);
  confirm.textContent=end?'开始新局':reviewing?'回到当前对局':place?'在棋盘选择落点':selected===null?'选好后赠出':'赠给'+target+'　→';
  if(end&&!reviewing){confirm.disabled=false;confirm.onclick=()=>confirmReplace('再开一局？',()=>setGame(record(mode,[])));}
  else if(reviewing){confirm.disabled=false;confirm.onclick=exitReplay;}
  else confirm.onclick=()=>{if(selected!==null&&myTurn()&&live.phase==='give')commit(selected);};
  $('strategy').disabled=end;
  $('strategy').textContent='查看局势';
  $('save-note').textContent=storageNotice||'本机自动保存';
  $('save-note').className=storageNotice?'notice':'';
  if(reviewing){
    $('board-tip').innerHTML='<span class="review-controls"><button class="sub" id="back" '+(cursor===0?'disabled':'')+'>← 上一手</button><span>'+cursor+' / '+moves.length+'</span><button class="sub" id="forward" '+(cursor===moves.length?'disabled':'')+'>下一手 →</button><button class="text-btn" id="branch">从此续局</button></span>';
    $('back').onclick=()=>{cursor--;draw();};$('forward').onclick=()=>{cursor++;draw();};
    $('branch').onclick=()=>{const branch=record(mode,moves.slice(0,cursor));confirmReplace('从第 '+cursor+' 手继续？',()=>setGame(branch));};
    $('replay').textContent='退出复盘';
  }else{
    $('board-tip').textContent=last===null?'空盘 · 先手赠子':('上次落点 '+coord(last)+' · '+label(s.board[last]).split(' ')[0]);
    $('replay').textContent='↶ 复盘';$('replay').disabled=!moves.length;
  }
}
function exitReplay(){cursor=null;selected=null;draw();schedule();}
$('replay').onclick=()=>{if(cursor!==null){exitReplay();return;}clearTimeout(timer);cursor=moves.length;selected=null;draw();};
$('board').onclick=e=>{const cell=e.target.closest('[data-cell]');if(cell&&!cell.disabled&&myTurn()&&live.phase==='place')commit(Number(cell.dataset.cell));};
$('rack').onclick=e=>{const item=e.target.closest('[data-piece]');if(!item||item.disabled)return;selected=Number(item.dataset.piece);draw();$('rack').querySelector('[data-piece="'+selected+'"]').focus({preventScroll:true});};
function describeResponse(state, action) {
  let pos=state, next=action;
  const steps=[];
  while(pos.phase!=='end'){
    steps.push(player(pos.actor)+(pos.phase==='give'?'赠 #'+serial(next):'落 '+coord(next)));
    pos=play(pos,next);
    if(pos.phase!=='end')next=choose(pos);
  }
  const proof=pos.lines.map(line=>line.cells.map(coord).join('、')+' 同为'+line.attributes.join('、')).join('；');
  return {steps, result:pos.winner===null?'填满和棋':player(pos.winner)+'获胜 · '+proof};
}
function showStrategy(){
  const s=current();if(s.phase==='end')return;
  const watch=threats(s.board);
  const late=s.board.filter(i=>i<0).length<=5;
  const choices=late?analysis(s).choices:[];
  const actions=s.phase==='give'?s.pool:IDS.filter(i=>s.board[i]<0);
  const immediate=s.phase==='place'?winningCells(watch,s.hand):[];
  const rows=actions.map((a,i)=>{
    const pin=s.phase==='give'?winningCells(watch,a):[];
    const direct=s.phase==='give'?(pin.length?'对手可直胜于 '+pin.map(coord).join('、'):'对手无一步胜点'):(immediate.includes(a)?'落此处立即成列':'本手无法成列');
    const name=s.phase==='give'?'#'+serial(a):coord(a);
    if(!late)return '<div class="history-item"><b>'+name+'</b>　'+direct+'</div>';
    const score=choices[i].score, outcome=score>0?'必胜':score<0?'必败':'可和';
    return '<button class="outcome" data-variant="'+a+'" aria-expanded="false"><b>'+name+'</b><span>'+direct+'</span><strong>'+outcome+' ›</strong></button><div class="variation" id="variant-'+a+'" hidden></div>';
  }).join('');
  const caption=late?'已推演至终局。胜负从'+player(s.actor)+'的视角计算，假设双方都选择最佳应对。点任一行查看走法。':'列出一步内能成列的落点。剩余五格及以内，可查看各步的终局结果。';
  modal('局势手记','<p class="dialog-copy">'+caption+'</p>'+rows);
  if(late)$('dialog-body').querySelectorAll('[data-variant]').forEach(button=>button.onclick=()=>{
    const a=Number(button.dataset.variant), details=$('variant-'+a);
    if(!details.hidden){details.hidden=true;button.setAttribute('aria-expanded','false');return;}
    const line=describeResponse(s,a);details.innerHTML='<ol>'+line.steps.map(step=>'<li>'+step+'</li>').join('')+'</ol><p>'+line.result+'</p>';
    details.hidden=false;button.setAttribute('aria-expanded','true');
  });
}
$('strategy').onclick=showStrategy;
restore();draw();schedule();
