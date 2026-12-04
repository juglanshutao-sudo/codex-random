import {faces, home, label, sideName, alive, coverage, targets, choices, play, replay, fresh, randomIndex, describe} from './rules.mjs';
import {format,plain,startVariation,dieOrigin,readVariation} from './variations.mjs';
import {lessons} from './lessons.mjs';

const $ = id => document.getElementById(id);
const storeKey='missing-six.match.v1', resultKey='missing-six.lessons.v1';
let match=fresh(), mode='play', selected=null, cursor=12, viewed=null, step=0;
let lesson=0, stage='move', lessonState, lessonMessage='';
let notice='', saveWarning='', variation=null;
const branchKey='missing-six.branch.v1';
const solved=new Set(readSolvedLessons());
try {
  const saved=localStorage.getItem(storeKey);
  if(saved){const parsed=JSON.parse(saved);replay(parsed);match=parsed;}
} catch { notice='本机记录无法读取，已打开初始棋桌。'; }
try {
  const saved=localStorage.getItem(branchKey);
  if(saved)variation=readVariation(JSON.parse(saved));
  if(variation&&localStorage.getItem('missing-six.active')==='branch')mode='branch';
}catch {notice='保存的变例无法读取。';}
function readSolvedLessons(){
  try{
    const saved=JSON.parse(localStorage.getItem(resultKey));
    return Array.isArray(saved)?saved.filter(id=>Number.isInteger(id)&&id>=0&&id<lessons.length):[];
  }catch{return [];}
}
async function completeLesson(id){
  solved.add(id);
  function mergeAndSave(){
    for(const completed of readSolvedLessons()) solved.add(completed);
    try{localStorage.setItem(resultKey,JSON.stringify([...solved].sort((a,b)=>a-b)));}catch{}
  }
  // Serialize the read and write when two tabs submit at the same time.
  try{
    if(navigator.locks){
      await navigator.locks.request(resultKey,mergeAndSave);
      return;
    }
  }catch{}
  mergeAndSave();
}
function markMode(){
  try{localStorage.setItem('missing-six.active',mode);}catch{}
}
function activeGame(){return mode==='branch'?variation.line:match;}
function persist(){
  try{localStorage.setItem(mode==='branch'?branchKey:storeKey,JSON.stringify(mode==='branch'?variation:match));saveWarning='';}
  catch{saveWarning='浏览器未能保存进度，请从棋谱导出副本。';}
}
const button=(id,title,cls='secondary',disabled=false)=>'<button id="'+id+'" class="'+cls+'"'+(disabled?' disabled':'')+'>'+title+'</button>';
function listen(id,fn){$(id)?.addEventListener('click',fn);}
const faceText=f=>f===0?'免掷':f===null?'待掷':'骰 '+f;
const activeLesson=()=>lessons[lesson];
const lastState=()=>replay(activeGame()).at(-1);
const activeRoll=(state,provided)=> !state.winner && alive(state.board,state.side).length===1 ? 0 : provided;
function situation(){
  if(mode==='learn')return {state:lessonState,roll:stage==='move'?activeLesson().roll:null};
  if(mode==='replay'){const states=replay(viewed);return {state:states[step],roll:step===viewed.moves.length?viewed.pending:null};}
  const state=lastState();return {state,roll:activeRoll(state,activeGame().pending)};
}
function say(s){$('notice').textContent=s;}
function switchTo(next,index){
  if(location.hash)history.replaceState(null,'',location.pathname+location.search);
  const before=mode,same=mode===next;mode=next;markMode();notice='';selected=null;
  restoreChoice();
  if(next==='learn') startLesson(index??lesson);
  else if(next==='replay'){
    if(!same||!viewed)viewed=structuredClone(before==='branch'?variation.line:match);
    step=index??viewed.moves.length;
  }
  show();
}
function startLesson(i){lesson=i;stage='move';lessonState=activeLesson().state;selected=activeLesson().from;cursor=selected;lessonMessage='';}
function wind(){
  return '<svg class="wind" aria-hidden="true" viewBox="0 0 100 100" fill="none" stroke="#d2d9b8"><circle cx="50" cy="50" r="29" stroke-width=".8"/><circle cx="50" cy="50" r="24" stroke-dasharray="1 5"/><path d="M50 9 55 44 91 50 55 55 50 91 45 55 9 50 45 44Z" stroke-width=".9"/><path d="M50 9 50 50 45 44ZM91 50 50 50 55 44ZM50 91 50 50 55 55ZM9 50 50 50 45 55Z" fill="#cad4b4" stroke="none"/><path d="m28 28 44 44m0-44L28 72" stroke-width=".8"/></svg>';
}
function dieArt(roll,side){
  const color=side===1?['#f4ce9f','#e5a367','#b57b49']:['#fff8df','#e2dbc5','#b1af9b'];
  const pips=[[0,0],[1,0],[-1,0],[-1,-1],[1,1],[1,-1],[-1,1]];
  const lookup={1:[0],2:[3,4],3:[3,0,4],4:[3,4,5,6],5:[3,4,5,6,0],6:[3,4,5,6,1,2]};
  const marks=lookup[roll]?.map(i=>{const [x,y]=pips[i];return '<circle cx="'+(29+x*7)+'" cy="'+(39+y*7+x*2)+'" r="2.4"/>';}).join('')||'<path d="m23 39 10 3" fill="none" stroke="#594c37" stroke-width="2.5"/>';
  return '<svg viewBox="0 0 80 80" class="die-art" aria-hidden="true"><ellipse cx="42" cy="65" rx="29" ry="5" fill="#d4d2bd"/><g stroke="#656451" stroke-width="1.1" stroke-linejoin="round"><path fill="'+color[0]+'" d="m12 22 26-11 30 7-26 13z"/><path fill="'+color[1]+'" d="m12 22 30 9 1 32-29-10z"/><path fill="'+color[2]+'" d="m42 31 26-13-1 31-24 14z"/></g><g fill="#594c37">'+marks+'<ellipse cx="39" cy="21" rx="2.9" ry="1.4"/><ellipse cx="53" cy="38" rx="1.8" ry="2.7"/><ellipse cx="60" cy="44" rx="1.8" ry="2.7"/></g></svg>';
}
function drawBoard(state,roll){
  const choose=['play','branch'].includes(mode)||(mode==='learn'&&stage==='move');
  const candidates=choose?choices(state,roll):[];
  if(selected!==null&&!candidates.includes(state.board[selected]*state.side)) selected=null;
  if(choose&&candidates.length===1&&selected===null)selected=state.board.indexOf(state.side*candidates[0]);
  const valid=selected===null?[]:targets(selected,state.side);
  const last=mode==='replay'?viewed.moves[step-1]:['play','branch'].includes(mode)?activeGame().moves.at(-1):null;
  $('board').innerHTML=state.board.map((stone,p)=>{
    const isPick=candidates.includes(stone*state.side), destination=valid.includes(p);
    const name=[label(p),stone?sideName(Math.sign(stone))+Math.abs(stone)+'号':'空格',p===0?'白瓷目标':p===24?'琥珀目标':'',isPick?'可动棋子':'',destination?(isPick?'可切换或确认收己子':'可走落点'):''].filter(Boolean).join('，');
    const cls=['cell',(Math.floor(p/5)+p%5)%2?'alt':'',p===0||p===24?'goal':'',stone||p===12?'':'cross',isPick?'pick':'',selected===p?'selected':'',destination?'target':'',last?.[2]===p?'last':''].join(' ');
    return '<button class="'+cls+'" data-pos="'+p+'" tabindex="'+(cursor===p?'0':'-1')+'" aria-label="'+name+'">'+(p===12?wind():'')+(stone?'<span aria-hidden="true" class="token '+(stone>0?'a':'b')+'">'+Math.abs(stone)+'</span>':'')+'</button>';
  }).join('');
}
function matrix(state,side,roll,heading='行动骰面'){
  const numbers=alive(state.board,side);
  let html='<div class="chart-head"><h3>'+heading+'</h3><small>'+sideName(side)+'方 · '+numbers.length+' 枚在场</small></div><div class="matrix" role="table" aria-label="'+sideName(side)+'方每枚棋子可用的骰面">';
  html+='<div role="row" style="display:contents">'+['棋子',...faces,'机会'].map(n=>'<span role="columnheader" class="header">'+n+'</span>').join('')+'</div>';
  for(const n of numbers){
    const usable=coverage(numbers,n);
    html+='<div role="row" style="display:contents"><span role="rowheader" class="num '+(side===-1?'white':'')+'">'+n+'</span>'+faces.map(f=>'<span role="cell" class="'+(usable.includes(f)?'live':'off')+(f===roll?' roll-col':'')+'" aria-label="骰 '+f+(usable.includes(f)?' 可选':' 不可选')+'">'+(usable.includes(f)?'●':'·')+'</span>').join('')+'<span role="cell" class="count">'+usable.length+'/6</span></div>';
  }
  return html+'</div><p class="footnote">实点表示该棋子可被选中。同一骰面可以属于两枚棋。</p>';
}
const titleLine=(left,right)=>'<div class="card-label"><span>'+left+'</span><small>'+right+'</small></div>';
function playPanel(state,roll) {
  const branch=mode==='branch',game=activeGame();
  const origin=branch?dieOrigin(variation.source,game.moves.length,state):null;
  const options=choices(state,roll), winner=state.winner;
  let line=winner?'本局以'+state.reason+'结束。打开棋谱可逐手检查双方的骰面与落点。':
    roll===null?'掷一枚六面骰，决定本手可以移动哪枚棋。':
    roll===0?'只剩一枚棋，所有骰面都选中它。点亮格落子。':
    options.length===1?'已选 '+options[0]+' 号。点亮格落子，可吃掉格内的任一棋子。':'缺少 '+roll+' 号，可选较小号或较大号，再点亮格落子。';
  if(branch&&!winner){
    if(roll===null && origin.face)line='本手沿用'+origin.name+'的骰 '+origin.face+'。取骰后选择棋子和落点。';
    else line+=' 骰源为'+origin.name+'。';
  }
  const title=winner?sideName(winner)+'方获胜':sideName(state.side)+'方行动';
  const act=winner?button('view','查看全局棋谱 <span class="arrow">→</span>','primary big'):roll===null?button('roll',(branch?(origin.face?'取原谱骰 '+origin.face:'掷新骰'):'掷骰')+' <span class="arrow">↗</span>','primary big'):
    '<div class="chips">'+options.map(n=>'<button data-piece="'+n+'" aria-pressed="'+(state.board[selected]===state.side*n)+'" class="choice">'+n+' 号</button>').join('')+'</div>';
  $('action').innerHTML=titleLine(branch?'变例 · 分岔于第 '+variation.fork+' 手后':winner?'对局结束':'本手行动',winner?'FINISH':roll===null?'ROLL':faceText(roll))+'<div class="turn-head"><h2>'+title+'</h2>'+dieArt(roll,winner||state.side)+'</div><p>'+line+'</p>'+act+'<div class="panel-links">'+(branch?button('base','回看原谱','text-button')+button('exchange','导出 / 导入变例','text-button'):button('setup',game.moves.length||game.pending!==null?'另开一局':'调整布阵','text-button')+button('view2','本局棋谱','text-button'))+'</div>'+((notice||saveWarning)?'<p class="statusline">'+(notice||saveWarning)+'</p>':'');
  $('extra').innerHTML=matrix(state,winner||state.side,roll);
  listen('roll',()=>{game.pending=origin?.face??(randomIndex(6)+1);persist();notice='';cursor=state.board.indexOf(state.side*choices(state,game.pending)[0]);show();focusCell();say('骰面 '+game.pending+'。'+$('action').querySelector('p').textContent);});
  listen('base',()=>openRecord(variation.source,Math.min(variation.source.moves.length,game.moves.length)));listen('exchange',exchange);
  listen('setup',openSetup);listen('view',()=>switchTo('replay'));listen('view2',()=>switchTo('replay'));
  document.querySelectorAll('[data-piece]').forEach(b=>b.onclick=()=>{selected=state.board.indexOf(state.side*Number(b.dataset.piece));cursor=selected;rememberChoice();show();focusCell();});
}
function logRows(data,all=false) {
  const states=replay(data), end=all?data.moves.length:Math.min(3,data.moves.length);
  let rows='';
  for(let i=data.moves.length-1;i>=data.moves.length-end;i--){
    const d=describe(states[i],data.moves[i]);
    rows+='<div class="log-row"><small>'+String(i+1).padStart(2,'0')+'</small><span>'+d.side+' '+d.stone+'号</span><small>'+d.route+'</small><span>'+d.capture+'</span><button class="at-end" data-jump="'+(i+1)+'" aria-label="回看第 '+(i+1)+' 手">'+(typeof d.roll==='number'?'骰 ':'')+d.roll+'</button></div>';
  }
  return rows||'<p class="empty-log">首手落子后，这里会记录骰面、路线和吃子。</p>';
}
function lessonPanel(){
  const l=activeLesson(),running=stage==='move', finished=stage==='done';
  let prompt=running?l.prompt:finished?l.explanation:l.question;
  const answers=stage==='quiz'?'<div class="answers">'+l.options.map((o,i)=>'<button class="choice" data-answer="'+i+'">'+o+'</button>').join('')+'</div>':'';
  $('action').innerHTML=titleLine('训练 '+(lesson+1)+' / 3',running?'走棋':finished?'已完成':'预测')+'<div class="turn-head"><h2>'+l.name+'</h2>'+dieArt(l.roll,l.state.side)+'</div><p>'+prompt+'</p>'+answers+(lessonMessage?'<p class="statusline">'+lessonMessage+'</p>':'')+
     (finished?button('nextLesson',lesson===2?'回到棋桌 →':'下一课 →','primary big'):'')+'<div class="panel-links">'+button('retry','重练本课','text-button')+'</div>';
  $('extra').innerHTML=stage==='quiz'?matrix(l.state,l.state.side,null,'落子前的行动骰面'):matrix(lessonState,l.state.side,running?l.roll:null,finished?'落子后的行动骰面':'行动骰面');
  $('lower').innerHTML='<section class="lower-card"><h3>三个训练残局</h3><div class="lesson-list">'+lessons.map((a,i)=>'<button class="lesson-pick" data-lesson="'+i+'" '+(lesson===i?'aria-current="step"':'')+'><span>0'+(i+1)+'</span>'+a.name+'<small>'+(solved.has(i)?'已解':'')+'</small></button>').join('')+'</div></section>';
  listen('retry',()=>switchTo('learn',lesson));listen('nextLesson',()=>lesson===2?switchTo('play'):switchTo('learn',lesson+1));
  document.querySelectorAll('[data-lesson]').forEach(b=>b.onclick=()=>switchTo('learn',Number(b.dataset.lesson)));
  document.querySelectorAll('[data-answer]').forEach(b=>b.onclick=async()=>{
    if(Number(b.dataset.answer)===l.answer){
      await completeLesson(lesson);
      if(!b.isConnected)return;
      stage='done';lessonMessage='';
    }else lessonMessage=lesson===2?'只剩一枚棋时无需掷骰。再看 A2 到 A1 的距离。':'参照落子前的行动图，找出被收回棋子的相邻存活号，再试一次。';
    show();say(stage==='done'?l.explanation:lessonMessage);
  });
}
function replayPanel(state){
  const last=viewed.moves[step-1], d=last?describe(replay(viewed)[step-1],last):null;
  $('action').innerHTML=titleLine('逐手回放',step+' / '+viewed.moves.length)+'<div class="turn-head"><h2>'+(d?d.side+' '+d.stone+' 号':'起始布阵')+'</h2>'+dieArt(last?.[0]??null,step?-state.side:1)+'</div><p>'+(d?faceText(last[0])+' · '+d.route+(d.capture?' · '+d.capture:'')+(state.winner?' · '+state.reason+'获胜':''):'双方各六枚棋，从两角出发。')+(step===viewed.moves.length&&viewed.pending!==null?' 待走骰面为 '+viewed.pending+'。':'')+'</p><div class="btns">'+button('prev','← 上一手','nav-step',step===0)+button('next','下一手 →','nav-step',step===viewed.moves.length)+'</div><div class="panel-links">'+button('fork','从此处开变例','text-button',Boolean(state.winner))+button('exchange','导入 / 分享','text-button')+button('return','回到我的对局','text-button')+'</div>';
  $('extra').innerHTML=matrix(state,state.winner||state.side,null);
  $('lower').innerHTML='<section class="lower-card"><h3>双方棋谱</h3>'+logRows(viewed,true)+'</section>';
  for(const [id,n] of [['prev',-1],['next',1]]) listen(id,()=>{step+=n;show();const b=$(id);if(!b.disabled)b.focus({preventScroll:true});else $(id==='next'?'prev':'next').focus({preventScroll:true});say($('action').querySelector('p').textContent);});
  listen('fork',()=>requestBranch(startVariation(viewed,step)));listen('exchange',exchange);listen('return',()=>switchTo('play'));
}
function requestBranch(data){
  function begin(){
    if($('dialog').open)$('dialog').close();
    variation=data;mode='branch';selected=null;notice='';comparePly=null;
    if(location.hash)history.replaceState(null,'',location.pathname+location.search);
    persist();markMode();restoreChoice();show();say('已打开可继续走棋的变例。');
    ($('roll')||document.querySelector('[data-piece]')||$('view'))?.focus({preventScroll:true});
  }
  if(!variation||JSON.stringify(data)===JSON.stringify(variation)){begin();return;}
  dialog('替换练习中的变例？','<p>原对局仍保存在棋桌。本机会保留一条练习变例；可先返回并导出当前变例。</p><div class="intent-actions">'+button('keep','保留当前变例','primary')+button('replace','打开新的变例')+'</div>');
  listen('keep',()=>{$('dialog').close();switchTo('branch');});listen('replace',begin);$('keep').focus();
}
let comparePly=null;
function comparison(){
  const {source,line,fork}=variation, n=line.moves.length;
  const available=n>fork;
  const ply=available?Math.min(n,Math.max(fork+1,comparePly??n)):fork+1;
  const sourceStates=replay(source), lineStates=replay(line);
  const baseMove=source.moves[ply-1], choice=line.moves[ply-1];
  function slip(title,move,states,cls,empty){
    if(!move)return '<div class="slip '+cls+'"><small>'+title+'</small><strong>'+empty+'</strong></div>';
    const s=describe(states[ply-1],move);
    return '<div class="slip '+cls+'"><small>'+title+' · '+faceText(move[0])+'</small><strong>'+s.route+'</strong><span>'+s.side+' '+s.stone+' 号 · '+(s.capture||'空格')+'</span></div>';
  }
  const origin=dieOrigin(source,ply-1,lineStates[ply-1]);
  let odds='';
  if(baseMove && choice){
    const side=lineStates[ply-1].side, baseNumbers=alive(sourceStates[ply].board,side), newNumbers=alive(lineStates[ply].board,side);
    const count=(nums,k)=>nums.includes(k)?coverage(nums,k).length+'/6':'离场';
    for(const k of faces){
      const a=count(baseNumbers,k),b=count(newNumbers,k);
      if(a!==b)odds+='<span><b>'+k+'号</b> '+a+' → '+b+'</span>';
    }
    odds='<p class="diff-label">'+sideName(side)+'落子后可动机会 · 原谱 → 变例</p><div class="odds-diffs">'+(odds||'<span>本手后各号机会一致</span>')+'</div>';
  }else if(choice)odds='<p class="footnote">原谱没有第 '+ply+' 手，因此无法对照同手局面。</p>';
  const opts=Array.from({length:Math.max(1,n-fork)},(_,j)=>{const v=fork+j+1;return '<option value="'+v+'" '+(v===ply?'selected':'')+'>第 '+v+' 手</option>';}).join('');
  $('extra').innerHTML='<div class="chart-head"><h3>同手对照</h3><select aria-label="对照手数" id="compare-ply">'+opts+'</select></div><div class="slips">'+slip('原谱',baseMove,sourceStates,'base','原谱无落子')+slip('变例',choice,lineStates,'line','等待落子')+'</div><p class="footnote">变例骰源 · '+origin.name+(origin.face?'，骰 '+origin.face:'')+'</p>'+odds;
  $('compare-ply').onchange=e=>{comparePly=Number(e.target.value);comparison();$('compare-ply').focus({preventScroll:true});};
  const state=lineStates.at(-1);
  $('lower').innerHTML='<section class="lower-card">'+matrix(state,state.winner||state.side,activeRoll(state,line.pending))+'</section>';
}
function focusCell(){document.querySelector('[data-pos="'+cursor+'"]')?.focus({preventScroll:true});}
function rememberChoice(){
  if(!['play','branch'].includes(mode))return;
  const data=mode==='play'?match:variation.line;
  try{localStorage.setItem('missing-six.choice.'+mode,JSON.stringify([JSON.stringify(data),selected]));}catch{}
}
function restoreChoice(){
  if(!['play','branch'].includes(mode))return;
  const data=mode==='play'?match:variation.line;
  try{
    const saved=JSON.parse(localStorage.getItem('missing-six.choice.'+mode));
    if(saved?.[0]===JSON.stringify(data)&&Number.isInteger(saved[1]))cursor=selected=saved[1];
  }catch{}
}
function useCell(p,confirmed=false){
  cursor=p;const {state,roll}=situation();
  const moves=choices(state,roll);
  if(mode==='replay'||(mode==='learn'&&stage!=='move')){say(label(p)+' '+(state.board[p]?sideName(Math.sign(state.board[p]))+Math.abs(state.board[p])+'号':'空格'));return;}
  if(selected!==null&&targets(selected,state.side).includes(p)){
    if(!confirmed&&moves.includes(state.side*state.board[p])){
      const source=Math.abs(state.board[selected]), dest=Math.abs(state.board[p]);
      dialog(label(p)+' 有两种走法','<p>这里的 '+dest+' 号也能行动。请选择本手意图。</p><div class="intent-actions">'+button('switch-piece','改选 '+dest+' 号 · 保留两子','primary')+button('take-piece','用 '+source+' 号收掉己方 '+dest+' 号')+'</div>');
      listen('switch-piece',()=>{$('dialog').close();selected=p;cursor=p;rememberChoice();show();focusCell();say('已改选 '+dest+' 号，尚未落子。');});
      listen('take-piece',()=>{$('dialog').close();useCell(p,true);});
      $('switch-piece').focus();return;
    }
    if(mode==='learn'){
      const l=activeLesson();
      if(selected!==l.from||p!==l.to){
        if(lesson===2&&p===6){
          const branch=play(state,roll,selected,p), reply=play(branch,0,5,0);
          lessonMessage='收己方 5 号后，'+sideName(reply.winner)+'可免掷从 A2 进入 A1 获胜。试试直接消除威胁。';
        }else lessonMessage='这一步偏离本课任务。按提示的起点和终点再试。';
        show();say(lessonMessage);focusCell();return;
      }
      lessonState=play(state,roll,selected,p);stage='quiz';lessonMessage='';selected=null;show();say(l.question);document.querySelector('[data-answer]')?.focus({preventScroll:true});return;
    }
    const from=selected, moved=play(state,roll,from,p);
    const game=activeGame();comparePly=null;game.moves.push([roll,from,p]);game.pending=null;persist();selected=null;notice='';
    show();say(moved.winner?sideName(moved.winner)+'方获胜':sideName(moved.side)+'方行动');
    const control=$('roll')||$('view');if(control)control.focus({preventScroll:true});else focusCell();return;
  }
  if(moves.includes(state.side*state.board[p])){selected=p;notice='';rememberChoice();}
  else if(['play','branch'].includes(mode)) notice=state.winner?'本局已结束。':roll===null?'请先掷骰。':'选择可动棋子，再选择亮格。';
  else lessonMessage=activeLesson().prompt;
  show();say(notice||lessonMessage||label(p)+' 已选');focusCell();
}
function show(){
  const {state,roll}=situation();
  $('tab-branch').hidden=!variation;
  ['play','learn','replay','branch'].forEach(key=>{const b=$('tab-'+key);if(mode===key)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current');});
  $('subtitle').textContent=mode==='branch'?'沿用原谱同一手的骰面，比较换一条走法的结果。':mode==='learn'?'三个残局，读懂收掉己方棋子的代价。':mode==='replay'?'循着双方的骰序，逐手还原这盘棋。':'掷骰选棋，一步向前。先抵对角或清空对方即胜。';
  $('board-title').textContent=mode==='branch'?'变例棋盘':mode==='play'?'对局棋盘':mode==='learn'?'残局棋盘':'回放棋盘';
  $('counter').textContent=mode==='learn'?'STUDY 0'+(lesson+1):mode==='replay'?'PLY '+String(step).padStart(2,'0'):'TURN '+String(activeGame().moves.length+(state.winner?0:1)).padStart(2,'0');
  drawBoard(state,roll);
  if(mode==='branch'){playPanel(state,roll);comparison();}
  if(mode==='play'){playPanel(state,roll);$('lower').innerHTML='<section class="lower-card"><h3>最近落子</h3>'+logRows(match)+'</section>';}
  if(mode==='learn')lessonPanel();
  if(mode==='replay')replayPanel(state);
  document.querySelectorAll('[data-jump]').forEach(b=>b.onclick=()=>{if(mode!=='replay')viewed=structuredClone(match);mode='replay';step=Number(b.dataset.jump);selected=null;show();});
}
$('board').onclick=e=>{const b=e.target.closest('[data-pos]');if(b)useCell(Number(b.dataset.pos));};
$('board').onkeydown=e=>{
  const d={ArrowRight:[1,0],ArrowLeft:[-1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
  if(!d)return;e.preventDefault();const p=Number(document.activeElement.dataset.pos);
  cursor=Math.max(0,Math.min(4,p%5+d[0]))+5*Math.max(0,Math.min(4,Math.floor(p/5)+d[1]));
  const cells=$('board').children;cells[p].tabIndex=-1;cells[cursor].tabIndex=0;focusCell();
};
function dialog(title,html){$('dialogTitle').textContent=title;$('dialogBody').innerHTML=html;if(!$('dialog').open)$('dialog').showModal();}
listen('close',()=>$('dialog').close());
listen('rules',()=>dialog('玩法与操作','<div class="dialog-copy"><h3>向对角走一步</h3><p>琥珀从左上向右、下或右下走一格。白瓷方向相反。到达对角，或吃掉最后一枚敌棋，即刻获胜。</p><h3>用骰面选择棋子</h3><p>若同号棋仍在，必须走它。若缺号，取仍在场的最近较小号、最近较大号，任择其一。只余一子时免掷，每手直接走它。</p><h3>吃子改变下一掷</h3><p>落点上的敌棋或己棋都会被移除。试试训练室的三个残局，亲手比较前后机会。</p><h3>同屏与键盘</h3><p>两人轮流操作。方向键在棋盘内移动，回车或空格选棋和落子，Tab 转到操作钮。棋子按钮也能直接选中可行动号码。</p><h3>原作</h3><p>改编自 Ingo Althöfer 的 <em>EinStein würfelt nicht!</em>。棋盘、插图和训练残局为此版本原创。</p></div>'));
function openSetup(){
  const layout=match.layout.map(a=>a.slice());let selectedSlot=null;
  function form(){
    let grids='';
    for(let s=0;s<2;s++){
      grids+='<div><h3>'+sideName(s?-1:1)+'</h3><div class="mini '+(s?'b':'a')+'">'+home.map((p,i)=>{
        const col=p%5,row=Math.floor(p/5), lateral=s?3-col:col+1, vertical=s?3-row:row+1;
        return '<button class="'+(selectedSlot?.[0]===s&&selectedSlot[1]===i?'sel':'')+'" data-s="'+s+'" data-i="'+i+'" aria-label="'+sideName(s?-1:1)+' '+label(s?24-p:p)+' '+layout[s][i]+'号" style="grid-column:'+lateral+';grid-row:'+vertical+'">'+layout[s][i]+'</button>';
      }).join('')+'</div></div>';
    }
    dialog('开局布阵','<div class="dialog-copy"><p>依次点同方两枚棋，交换起始位置。琥珀先手。</p><div class="setup">'+grids+'</div>'+((match.moves.length||match.pending!==null)?'<p class="statusline">开始新局会替换本机对局。可先在棋谱中导出当前进度。</p>':'')+'<div class="btns">'+button('begin','开始新局','primary')+button('mix','随机布阵')+'</div></div>');
    document.querySelectorAll('[data-s]').forEach(b=>b.onclick=()=>{
      const s=Number(b.dataset.s),i=Number(b.dataset.i);
      if(selectedSlot?.[0]===s){const j=selectedSlot[1];[layout[s][j],layout[s][i]]=[layout[s][i],layout[s][j]];selectedSlot=null;}
      else selectedSlot=[s,i];
      form();document.querySelector('[data-s="'+s+'"][data-i="'+i+'"]').focus();
    });
    listen('mix',()=>{for(const a of layout)for(let i=a.length-1;i>0;i--){const j=randomIndex(i+1);[a[i],a[j]]=[a[j],a[i]];}selectedSlot=null;form();$('mix').focus();});
    listen('begin',()=>{match=fresh(layout);selected=null;notice='';mode='play';persist();$('dialog').close();show();$('roll').focus();});
  }
  form();
}
const shareURL=data=>location.href.split('#')[0]+'#r='+btoa(JSON.stringify(data));
function readCode(raw) {
  if(typeof raw!=='string'||raw.length>64000)throw Error('棋谱长度超限');
  const val=raw.trim(), hash=val.indexOf('#r=');
  const data=JSON.parse(hash===-1?val:atob(val.slice(hash+3)));
  return data?.kind===format?readVariation(data):plain(data);
}
function openRecord(data,at=data.moves.length){viewed=data;step=at;mode='replay';markMode();selected=null;notice='';show();}
function exchange(){
  const isBranch=mode==='branch',out=isBranch?variation:viewed;
  dialog(isBranch?'导入 / 分享变例':'导入 / 分享棋谱','<div class="dialog-copy"><p>'+ (isBranch?'变例包含完整原谱、分岔手数和实走记录。导入后可继续推演。':'普通棋谱在回放中打开。变例文件同时保存原谱与实走路线，可导入后续走。') +'</p><div class="btns">'+button('copy','复制回放链接','primary')+button('download','下载 JSON')+'</div><h3><label for="code">导入回放链接或 JSON</label></h3><textarea id="code" spellcheck="false"></textarea><div class="btns">'+button('decode','打开棋谱')+button('fileButton','选取文件')+button('sample','示例：抵达对角')+button('solo','示例：清空对手')+button('exampleBranch','示例：第六手收己子')+'</div><input type="file" hidden id="file" accept=".json,application/json"><p id="feedback" role="status"></p></div>');
  const feedback=s=>{$('feedback').textContent=s;};
  function load(raw){try{const parsed=readCode(raw);$('dialog').close();if(parsed.kind===format)requestBranch(parsed);else openRecord(parsed);say('棋谱已加载');}catch(e){feedback('无法读取棋谱。'+(e instanceof SyntaxError?'请检查 JSON 或回放链接。':e.message));}}
  listen('copy',async()=>{const url=shareURL(out);try{await navigator.clipboard.writeText(url);feedback('已复制回放链接。');}catch{$('code').value=url;$('code').focus();$('code').select();feedback('已选中回放链接，可手动复制。');}});
  listen('download',()=>{const u=URL.createObjectURL(new Blob([JSON.stringify(out,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=u;a.download=isBranch?'missing-six-variation.json':'missing-six-replay.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);feedback('已生成棋谱文件。');});
  listen('decode',()=>load($('code').value));
  listen('fileButton',()=>$('file').click());$('file').onchange=async()=>{const f=$('file').files[0];if(f&&f.size<=64000)load(await f.text());else feedback('棋谱文件过大。');};
  for(const [id,file] of [['sample','match'],['solo','last-stone'],['exampleBranch','variation']])listen(id,async()=>{try{const r=await fetch('examples/'+file+'.json');if(!r.ok)throw Error();load(await r.text());}catch{feedback('示例文件无法读取。');}});
}
for(const name of ['play','learn','replay','branch'])listen('tab-'+name,()=>switchTo(name));
document.querySelector('.brand').onclick=e=>{e.preventDefault();switchTo('play');};
function fromHash(){if(location.hash.startsWith('#r=')){try{const parsed=readCode(location.hash);if(parsed.kind===format){if(variation&&JSON.stringify(variation)===JSON.stringify(parsed))switchTo('branch');else{show();requestBranch(parsed);}}else openRecord(parsed);}catch{mode='play';notice='分享链接含无效棋谱，已打开本机棋桌。';show();}}else show();}
window.addEventListener('hashchange',fromHash);
restoreChoice();fromHash();
