'use strict';
const E=RimEngine, $=id=>document.getElementById(id);
const dirNames=['北','东北','东','东南','南','西南','西','西北'], arrows=['↑','↗','→','↘','↓','↙','←','↖'];
const signed=n=>n>0?'+'+n:String(n).replace('-','−');
const name=p=>p==='B'?'黑':'白', fmt=n=>String(n).padStart(2,'0');
let chapter=0, history=[], selected=null, prediction=new Set(), review=null, timer, flash=[], notice='';
let reviewAfter=false;
let book={chapter:0,lines:{}};
const storageKey='last-rim.study.v1';
const C=()=>Chapters[chapter];
const current=()=>history.at(-1)?.after||C().board;
const turn=()=>history.length?E.other(history.at(-1).side):C().side;
const finished=()=>!E.moves(current(),'B').length&&!E.moves(current(),'W').length;
function save(){
  book.chapter=chapter;
  book.lines[chapter]=history.map(h=>({at:h.at,p:h.guess}));
  try{localStorage.setItem(storageKey,JSON.stringify(book));}catch{notice='浏览器无法保存，本局可继续。';}
}
function add(at,guess=[]){
  const side=turn(),before=current(),computer=side!==C().side;
  if(at===null){
    if(E.moves(before,side).length||!E.moves(before,E.other(side)).length)throw Error('Invalid pass');
    history.push({before,after:before,at:null,side,computer,guess:[]});return;
  }
  const rank=E.rank(before,side), line=rank.find(r=>r.at===at);
  if(!line)throw Error('Invalid saved move');
  if(!Array.isArray(guess)||guess.some(i=>!Number.isInteger(i)||i<0||i>7))throw Error('Invalid prediction');
  const groups=E.captures(before,side,at), flips=groups.flatMap(g=>g.flips), dirs=groups.map(g=>g.dir);
  history.push({before,after:E.place(before,side,at),at,side,computer,guess:[...new Set(guess)].sort(),dirs,flips,loss:rank[0].score-line.score,best:rank[0],score:line.score});
}
function load(n){
  clearTimeout(timer);chapter=n;history=[];review=null;selected=null;prediction.clear();flash=[];E.clear();
  try{
    const line=book.lines[n]||[];
    if(!Array.isArray(line)||line.length>20)throw Error('Invalid record');
    for(const h of line)add(h.at,h.p);
  }catch{history=[];notice='本章存档损坏，已恢复原始残局。';}
  save();render();advance();
}
function advance(){
  clearTimeout(timer);
  if(review!==null||finished())return;
  const side=turn(), moves=E.moves(current(),side);
  if(!moves.length){
    add(null);save();render();advance();return;
  }
  if(side===C().side)return;
  timer=setTimeout(()=>{
    const best=E.rank(current(),side)[0];add(best.at);
    flash=history.at(-1).flips;save();render();advance();
  },500);
}
function openReview(index){
  clearTimeout(timer);reviewAfter=false;review=index;selected=null;prediction.clear();flash=[];render();
}
function resume(){
  review=null;flash=[];render();advance();
}
function pick(at){
  notice='';selected=at;prediction.clear();flash=[];render();
  $('board').querySelector('[data-at="'+at+'"]').focus({preventScroll:true});
}
function humanPlay(){
  if(review!==null){
    history=history.slice(0,review); const at=selected; review=null;selected=null;prediction.clear();flash=[];
    save();render();advance();if(at!==null&&turn()===C().side&&!finished())pick(at);return;
  }
  if(finished()){
    const errors=history.map((h,i)=>({h,i})).filter(o=>!o.h.computer&&o.h.loss>0).sort((a,b)=>b.h.loss-a.h.loss);
    openReview(errors.length?errors[0].i:0);return;
  }
  if(selected===null||!prediction.size||turn()!==C().side)return;
  add(selected,[...prediction]);flash=history.at(-1).flips;selected=null;prediction.clear();save();render();advance();
}
function drawBoard(board,legal,last){
  const grid=$('board');grid.innerHTML='';
  for(let i=0;i<64;i++){
    const hit=legal.includes(i),active=i===selected,cell=document.createElement('button');
    cell.className='cell'+(hit?' legal':'')+(active?' selected':'')+(i===last?' last':'')+(flash.includes(i)?' changed':'');
    cell.dataset.at=i;cell.dataset.coord=E.coord(i);cell.disabled=!hit;
    cell.setAttribute('aria-label',E.coord(i)+' '+(board[i]==='.'?(hit?'合法落点':'空位'):name(board[i])+'棋'));
    if(board[i]!=='.')cell.innerHTML='<span class="disc '+(board[i]==='B'?'black':'white')+'"></span>';
    else if(hit)cell.innerHTML='<span class="hint"></span>';
    if(hit)cell.onclick=()=>pick(i);grid.append(cell);
  }
}
function directionPad(enabled){
  const pad=$('pad');pad.replaceChildren();pad.hidden=false;pad.style.display='grid';
  for(const dir of [7,0,1,6,-1,2,5,4,3]){
    if(dir===-1){const hub=document.createElement('span');hub.className='hub';hub.textContent=selected===null?'◎':E.coord(selected);pad.append(hub);continue;}
    const b=document.createElement('button');b.disabled=!enabled;b.dataset.dir=dir;b.setAttribute('aria-pressed',prediction.has(dir));b.setAttribute('aria-label',dirNames[dir]);b.innerHTML='<b>'+arrows[dir]+'</b>'+dirNames[dir];
    b.onclick=()=>{if(prediction.has(dir))prediction.delete(dir);else prediction.add(dir);render();$('pad').querySelector('[data-dir="'+dir+'"]').focus({preventScroll:true});};pad.append(b);
  }
}
function button(text,enabled){
  $('commit').innerHTML='<span>'+text+'</span><span aria-hidden="true">⟶</span>';$('commit').disabled=!enabled;
}
function desk(title,description){$('desk').innerHTML='<h2>'+title+'</h2><p>'+description+'</p>';}
function directionList(dirs){return dirs.length ? dirs.map(i=>dirNames[i]).join('、') : '无';}
function actual(h){return directionList(h.dirs);}
function markMove(event){
  if(event.at===null)return;
  for(const i of event.flips){
    const cell=$('board').querySelector('[data-at="'+i+'"]');
    cell.classList.add('review-flip');
    cell.setAttribute('aria-label',cell.getAttribute('aria-label')+'，本手翻子');
  }
  const origin=$('board').querySelector('[data-at="'+event.at+'"]');
  origin.classList.add('review-origin');
  origin.setAttribute('aria-label',origin.getAttribute('aria-label')+'，本手落点');
}
function reviewPrediction(h){
  if(h.at===null)return;
  const missing=h.dirs.filter(i=>!h.guess.includes(i)),extra=h.guess.filter(i=>!h.dirs.includes(i));
  const summary=!h.computer?'<dt>当时勾选</dt><dd data-guess>'+directionList(h.guess)+'</dd>':'';
  const mismatch=!h.computer?'<dt>漏勾 / 多勾</dt><dd data-errors>'+directionList(missing)+' / '+directionList(extra)+'</dd>':'';
  $('desk').insertAdjacentHTML('beforeend','<dl class="prediction-detail">'+summary+'<dt>实际翻向</dt><dd data-actual>'+actual(h)+'</dd>'+mismatch+
    '<dt>圈内翻子</dt><dd data-flipped>'+h.flips.map(E.coord).join(' · ')+'</dd></dl>'+
    '<div class="board-switch"><button id="showBefore" aria-pressed="'+(!reviewAfter)+'">落子前</button><button id="showAfter" aria-pressed="'+reviewAfter+'">落子后</button></div>');
  for(const [id,after] of [['showBefore',false],['showAfter',true]]){
    $(id).onclick=()=>{reviewAfter=after;render();$(id).focus({preventScroll:true});};
  }
}
function render(){
  const ch=C(), r=review===null?null:history[review], board=r?(reviewAfter?r.after:r.before):current(), end=finished(), human=turn()===ch.side;
  const legal= !r&&!end&&human?E.moves(board,turn()):[];
  const shownHistory=r?history.slice(0,review):history, last=shownHistory.filter(h=>h.at!==null).at(-1);
  $('title').textContent=ch.title;$('theme').textContent=ch.note;$('study').textContent='STUDY '+fmt(chapter+1)+'  /  '+ch.en.toUpperCase();
  $('stamp').textContent=fmt(chapter+1);$('boardTag').textContent=r?(reviewAfter?'回看 · 落子后':'回看 · 落子前'):end?'终局棋盘':'实战棋盘';
  $('empty').textContent=E.count(board,'.')+' 空位  /  8 × 8';
  for(const [label,side] of [['black','B'],['white','W']]){$(label+'Score').textContent=fmt(E.count(board,side));$(label+'Role').textContent=name(side)+'棋 · '+(side===ch.side?'你':'电脑');}
  drawBoard(board,legal,last?.at);
  $('storageNotice').textContent=notice;
  $('feedback').textContent='';
  directionPad(selected!==null&&human&&!end&&!r);
  if(r){
    $('pad').style.display='none';
    const details=r.at===null?'当时没有合法落点，轮到对方。':'翻 '+r.flips.length+' 枚 · '+actual(r)+'。该手终局净差 '+signed(r.score)+'。';
    desk('第 '+(review+1)+' 手 · '+name(r.side)+(r.at===null?'方跳过':' '+E.coord(r.at)),details);
    markMove(r);reviewPrediction(r);
    if(r.loss>0){
      $('desk').insertAdjacentHTML('beforeend','<button id="compare" class="compare-link">对照本手与最佳着　↗</button>');
      $('compare').onclick=()=>openComparison(r);
    }
    const msg=r.at!==null?'最佳 '+E.coord(r.best.at)+'，净差 '+signed(r.best.score)+'。'+(r.loss?'本手少 '+r.loss+' 子。':'本手达到最佳净差。'):'';
    $('feedback').textContent=msg;
    $('desk').insertAdjacentHTML('beforeend','<div class="review-controls"><button id="prev">← 上一手</button><button id="next">下一手 →</button><button id="back">回到实战</button></div>');
    $('prev').disabled=review===0;$('next').disabled=review===history.length-1;
    $('prev').onclick=()=>openReview(review-1);$('next').onclick=()=>openReview(review+1);$('back').onclick=resume;
    button('从这手重试',!r.computer&&r.at!==null);
  }else if(end){
    $('pad').style.display='none';const diff=E.count(board,ch.side)-E.count(board,E.other(ch.side));
    desk(diff>0?'本章胜出':diff<0?'本章惜败':'本章和棋','双方均无合法落点。你的终局净差 '+signed(diff)+'。');button('复盘关键回合',true);
    $('feedback').textContent=ch.lesson;
  }else{
    desk(human?(selected===null?'轮到你执'+name(ch.side):'预测 '+E.coord(selected)+' 的翻向'):'电脑正在读盘',human?(selected===null?'点选棋盘上的虚线圆，再判断会翻动哪些方向。':'以落点为中心，勾选所有夹住对方棋子的方向。'):'对手正在计算至终局的最佳应手。');
    button(selected===null?'先选择落点':prediction.size?'确认落子 '+E.coord(selected):'先勾选翻子方向',selected!==null&&prediction.size&&human);
    const prior=history.filter(h=>!h.computer&&h.at!==null).at(-1);
    if(prior)$('feedback').textContent='上手 '+E.coord(prior.at)+' · '+(prior.guess.join()===prior.dirs.join()?'预测命中':'实际 '+actual(prior))+' · 翻 '+prior.flips.length+' 枚';
  }
  const log=$('history');log.replaceChildren();$('logN').textContent='MOVE LOG  /  '+fmt(history.length);
  if(!history.length)log.innerHTML='<p class="logempty">你的第一手将记在这里。</p>';
  history.forEach((h,i)=>{
    const b=document.createElement('button');b.className='move'+(review===i?' active':'');b.dataset.ply=i;
    b.innerHTML='<span><i class="stone '+(h.side==='B'?'black':'white')+'"></i>'+fmt(i+1)+'　'+name(h.side)+' '+(h.at===null?'跳过':E.coord(h.at))+'</span><span>'+(h.at===null?'无合法落点':h.computer?'电脑 · 翻 '+h.flips.length:h.loss?'少 '+h.loss+' 子 ↗':'最佳 ↗')+'</span>';b.onclick=()=>openReview(i);log.append(b);
  });
}
function modal(html){$('modal').innerHTML=html;$('dialog').showModal();}
$('close').onclick=()=>$('dialog').close();
$('dialog').onclick=e=>{if(e.target===$('dialog'))$('dialog').close();};
$('rulesBtn').onclick=()=>modal('<h2>如何下这盘棋</h2><p>你从五至七个空位的残局开始，执棋颜色见比分。虚线圆表示合法落点。先选一格，再从该格向外判断夹住异色棋子的方向，按「确认落子」。</p><p>横、直、斜线均可翻子，需要本色棋子在远端封住连续的异色棋。预测错误也能落子，夹住的棋子都会翻面。无合法步会自动跳过，双方均无步时按盘面实子数结算。</p><p>电脑精确算至终局。点棋谱中的一手可查看当时棋盘、最佳净差，或回到自己的回合重试。每章在本机浏览器分别保存。</p>');
$('chapBtn').onclick=()=>{
  modal('<h2>选择残局</h2>'+Chapters.map((ch,i)=>'<button class="chapter '+(chapter===i?'chosen':'')+'" data-ch="'+i+'"><span>'+fmt(i+1)+'</span><strong>'+ch.title+'</strong><small>'+E.count(ch.board,'.')+' 空位 / 执'+name(ch.side)+'</small></button>').join(''));
  document.querySelectorAll('.chapter').forEach(b=>b.onclick=()=>{$('dialog').close();notice='';load(Number(b.dataset.ch));});
};
$('restart').onclick=()=>{modal('<h2>重开本章？</h2><p>本章棋谱会清空，棋盘回到原创残局的起点。</p><button class="primary" id="confirmReset">确认重开 ⟶</button>');$('confirmReset').onclick=()=>{book.lines[chapter]=[];notice='';$('dialog').close();load(chapter);};};
$('commit').onclick=humanPlay;
document.querySelector('.cols').innerHTML=[...'ABCDEFGH'].map(x=>'<span>'+x+'</span>').join('');
document.querySelector('.rows').innerHTML=[...'12345678'].map(x=>'<span>'+x+'</span>').join('');
try{const raw=localStorage.getItem(storageKey);if(raw){const b=JSON.parse(raw);if(!b||!Number.isInteger(b.chapter)||!Chapters[b.chapter]||!b.lines||typeof b.lines!=='object'||Array.isArray(b.lines))throw Error();book=b;}}catch{notice='本机存档无法读取，已打开初始残局。';}
load(book.chapter);
