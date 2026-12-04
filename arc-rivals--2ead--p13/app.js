'use strict';
const G = ArcGame;
const get = id => document.getElementById(id);
const names = ['过线手','套线手'];
const types = {cross:'交错', nest:'包套', apart:'分离'};
const reward = {cross:'过线 +1',nest:'套线 +1',apart:'双方 +0'};
const initial = {sample:[[1,3],[2,8]],ending:[[1,2],[3,4]],gift:[[1,3]],blank:[]};
const titles = {sample:'两针示范',ending:'四孔残局',gift:'送分保和',blank:'空白绣条',branch:'改针试局'};
const key = 'arc-rivals-game.v1';
const selectionKey = key + '.selection';
const letter = i => 'ABCD'[i];
const fmt = p => p.join('–');
const sign = n => n > 0 ? '+'+n : String(n);
const outcome = n => n === 0 ? '和棋' : names[n>0?0:1]+'胜 '+Math.abs(n)+' 分';
let savedWarning = '';
let bookId='legacy';
const newRevision=()=>Date.now().toString(36)+'-'+Math.random().toString(36).slice(2);
function fresh(opening='sample', mode='local', human=0) {
  const prefix=G.replay(initial[opening]);
  return {opening,mode,human,round:1,previous:null,prefix,history:prefix};
}
function readStoredBook(){
  const raw=localStorage.getItem(key);
  if(!raw)return null;
  const data=JSON.parse(raw);
  const stored=ArcBook.read(data);
  const revision=data.storageRevision || 'legacy';
  const selectionRevision=data.storageSelectionRevision || revision;
  const [savedRevision,index]=(localStorage.getItem(selectionKey)||'').split(':');
  if(savedRevision===selectionRevision && /^\d+$/.test(index) && stored.lines[Number(index)]){
    stored.active=Number(index);
  }
  return {book:stored,revision,selectionRevision,id:data.storageBookId || 'legacy'};
}
function restore(){
  try {
    const stored=readStoredBook();
    if(stored){bookId=stored.id;return stored.book;}
    return ArcBook.start(fresh());
  }catch{savedWarning='无法读取上局，已打开两针示范。';return ArcBook.start(fresh());}
}
let book=restore(), game=book.lines[book.active].state;
let unsavedContent=false;
let selected=[],cursor=null,forecast=null,timer=0,epoch=0;
const visible=()=>cursor===null?game.history:game.history.slice(0,cursor);
const isCPU=()=>game.mode==='cpu'&&game.history.length<4&&game.history.length%2!==game.human;
// All content writers take the same origin-wide lock before checking their target.
// Plain HTTP can lack Web Locks; an IndexedDB read/write transaction also
// excludes transactions on the same store in other tabs.
let lockDatabase;
async function withBookWrite(action){
  if(navigator.locks){
    let entered=false;
    try{return await navigator.locks.request(key,()=>{entered=true;return action(true);});}
    catch(error){if(entered)throw error;return action(false);}
  }
  let transaction;
  try{
    lockDatabase ??= new Promise((resolve,reject)=>{
      const open=indexedDB.open(key+'.writers',1);
      open.onupgradeneeded=()=>open.result.createObjectStore('turns');
      open.onsuccess=()=>resolve(open.result);
      open.onerror=()=>reject(open.error);
    });
    transaction=(await lockDatabase).transaction('turns','readwrite');
  }catch{return action(false);}
  return new Promise((resolve,reject)=>{
    const request=transaction.objectStore('turns').get(key);
    request.onsuccess=()=>{
      try{resolve(action(true));}catch(error){reject(error);}
    };
    request.onerror=()=>resolve(action(false));
  });
}
function persist(canWrite,active,revision,selectionRevision=revision){
  try{
    if(!canWrite)throw Error('Shared storage unavailable');
    localStorage.setItem(key,JSON.stringify({...book,active,storageBookId:bookId,
      storageRevision:revision,storageSelectionRevision:selectionRevision}));
    unsavedContent=false;savedWarning='';
  }catch{unsavedContent=true;savedWarning='本机无法保存，此页仍可打完本局。';}
}
function occupant(index) {
  if(game.mode==='cpu')return game.human===index?'我':'电脑';
  return (game.round===1?index===0:index===1)?'甲':'乙';
}
// A confirmed click may be followed immediately by reload while waiting for
// another tab's lock. Keep its intent in this tab until its locked write finishes.
const pendingKey=key+'.pending';
let lastEdit;
function pendingEdits(){
  try{
    const edits=JSON.parse(sessionStorage.getItem(pendingKey));
    return Array.isArray(edits)?edits.filter(op=>op && typeof op.token==='string' &&
      ['move','round','fork','replace'].includes(op.kind)):[];
  }catch{return [];}
}
function savePending(edits){
  try{
    if(edits.length)sessionStorage.setItem(pendingKey,JSON.stringify(edits));
    else sessionStorage.removeItem(pendingKey);
  }catch{ /* The open page can still finish its queued write. */ }
}
function submit(kind,fields={}){
  const op={kind,token:newRevision(),id:bookId,index:book.active,
    expected:JSON.stringify(book.lines[book.active]),...fields};
  if(kind!=='cpu')savePending([...pendingEdits(),op]);
  lastEdit=runEdit(op,epoch);
  return lastEdit;
}
function runEdit(op,turn){
  return withBookWrite(canWrite=>{
    try{applyEdit(op,turn,canWrite);}
    finally{
      if(op.kind!=='cpu')savePending(pendingEdits().filter(entry=>entry.token!==op.token));
    }
  });
}
function applyEdit(op,turn,canWrite){
  const background=op.kind==='cpu';
  if(background && (turn!==epoch || cursor!==null || !isCPU() || document.querySelector('dialog[open]')))return;
  let stored;
  if(canWrite && (!unsavedContent || op.kind==='replace')){
    try{stored=readStoredBook();}catch{if(op.kind!=='replace')canWrite=false;}
  }
  if(stored?.revision===op.token)return;
  if(op.kind==='replace'){
    book=op.incoming;bookId=op.token;
    persist(canWrite,book.active,op.token);showLine(book.active);
    return;
  }
  const sharedActive=stored?.book.active ?? op.index;
  if(stored){book=stored.book;bookId=stored.id;}
  if(bookId!==op.id || op.expected!==JSON.stringify(book.lines[op.index])){
    // An import replaced this book, or another writer already took this turn.
    if(!background)savedWarning='另一标签页已更新棋谱，请按新局面重新操作。';
    showLine(bookId===op.id && book.lines[op.index]?op.index:sharedActive,false);
    return;
  }
  book.active=op.index;game=book.lines[op.index].state;
  if(op.kind==='fork'){
    const prefix=game.history.slice(0,op.depth);
    resetView();
    game={...game,opening:'branch',prefix,history:op.move?G.stitch(prefix,op.move):prefix};
    ArcBook.add(book,game,op.index,op.depth);
  }else if(op.kind==='round'){
    const previous=G.ledger(game.history).margin;
    resetView();
    game=game.round===1?{...game,round:2,human:1-game.human,previous,history:G.replay(game.prefix)}:
      fresh('blank',game.mode,game.human===0?1:0);
    if(book.lines.length>1)ArcBook.add(book,game);else book=ArcBook.start(game);
    game=book.lines[book.active].state;
  }else{
    const move=background?G.solve(game.history).line[0]:op.move;
    game.history=G.stitch(game.history,move);selected=[];
  }
  persist(canWrite && !unsavedContent,background?sharedActive:book.active,op.token,
    background && stored?stored.selectionRevision:op.token);
  get('audit').open=game.history.length===4;
  render();queueCPU();
}
function replaceBook(incoming){
  resetView();
  return submit('replace',{incoming});
}
function queueCPU(){
  clearTimeout(timer);
  if(cursor!==null||!isCPU()||document.querySelector('dialog[open]'))return;
  const turn=epoch;
  timer=setTimeout(()=>{
    if(turn!==epoch||cursor!==null||!isCPU()||document.querySelector('dialog[open]'))return;
    submit('cpu');
  },440);
}
function resetView(){epoch++;clearTimeout(timer);cursor=null;selected=[];}
function draw(history,preview=null,labels=true){
  const all=preview?[...history,preview]:history;
  let content='<line class="seam" x1="0" y1="177" x2="800" y2="177"/>';
  all.forEach((p,i)=>{
    const left=50+(Math.min(...p)-1)*100,right=50+(Math.max(...p)-1)*100;
    const mid=(left+right)/2,rise=28+(right-left)*.175;
    const cls=i===history.length?'ghost':(i%2?'nest':'cross');
    content+='<path class="thread '+cls+'" d="M '+left+' 177 Q '+mid+' '+(177-2*rise)+' '+right+' 177"/>';
    if(labels)content+='<text text-anchor="middle" class="arcname" x="'+mid+'" y="'+(171-rise)+'">'+letter(i)+'</text>';
  });
  return content;
}
const samplePairs={cross:[[1,3],[2,4]],nest:[[1,4],[2,3]],apart:[[1,2],[3,4]]};
function example(kind){
  let paths='';
  samplePairs[kind].forEach(([a,b],i)=>{
    const l=4+(a-1)*16,r=4+(b-1)*16;
    paths+='<path d="M'+l+' 24Q'+((l+r)/2)+' '+(23-(r-l)*.95)+' '+r+' 24" fill="none" stroke="'+(i?'#285966':'#a54024')+'" stroke-width="2.2" '+(i?'stroke-dasharray="3 1"':'')+'/>';
  });
  return '<div class="example"><svg viewBox="0 0 57 27" aria-hidden="true">'+paths+'</svg><div><strong>'+types[kind]+'</strong><small>'+reward[kind]+'</small></div></div>';
}
get('ruleKey').innerHTML=get('ruleExamples').innerHTML=Object.keys(types).map(example).join('');
G.holes.forEach(h=>{
  const b=document.createElement('button');b.className='hole';b.id='hole'+h;
  b.innerHTML='<span class="dot"></span><span class="number">'+h+'</span>';
  b.onclick=()=>choose(h);get('holes').append(b);
});
for(let i=0;i<4;i++){
  const b=document.createElement('button');b.onclick=()=>review(i+1);get('timeline').append(b);
}
function choose(h){
  if(cursor!==null||isCPU()||game.history.flat().includes(h))return;
  selected=selected.includes(h)?selected.filter(x=>x!==h):selected.length===2?[h]:[...selected,h];
  render();
}
function render(){
  const hist=visible(), n=hist.length, finished=n===4, reviewing=cursor!==null;
  const active=!reviewing&&!finished&&!isCPU();
  const preview=active&&selected.length===2?G.stitch(hist,selected).at(-1):null;
  const {score,pairs,margin}=G.ledger(hist);
  get('position').textContent=titles[game.opening]+' · '+(game.mode==='cpu'?'人机':'同机')+'第'+(game.round===1?'一':'二')+'局';
  get('turn').textContent=reviewing?'复盘 · '+(n?'第 '+n+' 针后':'空板'):finished?'四针已落 · '+outcome(margin):occupant(n%2)+' · '+names[n%2]+'行针';
  get('count').textContent=n+' / 4 针';
  get('statusThread').textContent='余 '+(8-n*2)+' 孔';
  get('arcs').innerHTML=draw(hist,preview);
  for(const h of G.holes){
    const b=get('hole'+h), used=hist.findIndex(p=>p.includes(h)), picked=selected.includes(h)&&active;
    b.className='hole'+(used>=0?' used '+(used%2?'nest':'cross'):'')+(picked?' selected':'');
    b.firstChild.textContent=used>=0?letter(used):picked?'✓':'';
    b.disabled=used>=0||!active;b.setAttribute('aria-pressed',String(picked));
    b.setAttribute('aria-label',h+' 号孔'+(used>=0?'，'+letter(used)+' 针已用':picked?'，已选':'，空孔'));
  }
  get('crossScore').textContent=score.cross;get('nestScore').textContent=score.nest;
  get('prompt').textContent=reviewing?'正在回看棋谱':finished?outcome(margin):isCPU()?'电脑正在选孔':preview?'预览 '+letter(n)+' 针 · '+fmt(preview):selected.length?'已选 '+selected[0]+' 号孔':'选择两个空孔';
  get('detail').textContent=reviewing?'用棋谱下方的按钮逐针前进、退回或改针。':finished?'展开针对明细，核对每一分。':isCPU()?'电脑会按双方最优终局选择一针。':preview?'虚线是待落针；确认后将封住这两个孔。':selected.length?'再点一个空孔，查看这一针的得分。':'点选后先看针对得分，再确认落针。';
  const commit=get('commit');
  commit.textContent=finished&&!reviewing?(game.round===1?'换席再赛':'再开一轮'):'落针';
  commit.hidden=reviewing;commit.disabled=!finished&&!preview;
  get('analysisControls').hidden=reviewing||finished||!active;
  get('analysis').textContent=preview?'推演此针应答 ↗':'推演最佳应答 ↗';
  get('clear').disabled=!selected.length;
  const rels=preview?G.ledger([...hist,preview]).pairs.filter(x=>x.j===n):[];
  get('effect').innerHTML=preview?'<p>本针即时分 · '+(rels.length?rels.map(r=>letter(r.i)+'×'+letter(n)+' '+types[r.kind]+'（'+reward[r.kind]+'）').join('、'):'首针，无旧针可比。')+'</p>':'';
  let result=finished?'<p><b>'+outcome(margin)+'</b></p>':'';
  if(finished&&game.round===2){
    const total=game.previous-margin,first=game.mode==='cpu'?(game.human===1?'我':'电脑'):'甲';
    const other=game.mode==='cpu'?(first==='我'?'电脑':'我'):'乙';
    result+='<p>两局净分 · '+first+' '+sign(total)+' / '+other+' '+sign(-total)+'</p>';
  }
  get('result').innerHTML=result;
  [...get('timeline').children].forEach((b,i)=>{
    const p=game.history[i];b.disabled=!p;b.className=(p?'affix':'')+(reviewing&&cursor===i+1?' active':'');
    b.innerHTML='<b>'+letter(i)+'</b><span>'+(p?fmt(p):'待落')+'</span>';
    b.setAttribute('aria-label','查看第 '+(i+1)+' 针'+(p?' '+fmt(p):'，待落'));
  });
  get('replayBack').disabled=!game.history.length;get('replayPanel').hidden=!reviewing;
  get('replayInfo').textContent='复盘 '+n+' / '+game.history.length+' 针，当前比分 '+score.cross+' ∶ '+score.nest+'。';
  get('prev').disabled=n===0;get('next').disabled=n===game.history.length;get('branch').disabled=n===4;
  get('auditTitle').textContent='针对明细 · '+pairs.length+' 对';
  get('pairs').innerHTML=pairs.map(r=>'<li><b>'+letter(r.i)+' '+fmt(hist[r.i])+' × '+letter(r.j)+' '+fmt(hist[r.j])+'</b>'+types[r.kind]+' · '+reward[r.kind]+'</li>').join('')||'<li>两针落下后显示首个针对。</li>';
  renderLines();
  get('saveNote').textContent=savedWarning;
}
function review(i){epoch++;clearTimeout(timer);cursor=i;selected=[];render();}
get('replayBack').onclick=()=>review(0);
get('prev').onclick=()=>review(Math.max(0,cursor-1));
get('next').onclick=()=>review(Math.min(game.history.length,cursor+1));
get('return').onclick=()=>{resetView();render();queueCPU();};
get('branch').onclick=()=>submit('fork',{depth:visible().length});
get('clear').onclick=()=>{selected=[];render();};
get('commit').onclick=()=>{
  if(cursor!==null)return;
  if(game.history.length===4)return submit('round');
  if(selected.length===2 && !isCPU())return submit('move',{move:selected.slice()});
};
function lineName(i) {
  const entry=book.lines[i];
  if(entry.parent!==null) return '变体 '+i;
  return i===0?'原谱':'实局 '+(i+1);
}
function lineDescription(i){
  const state=book.lines[i].state, {score}=G.ledger(state.history);
  return lineName(i)+' · '+state.history.length+' 针 · '+score.cross+' ∶ '+score.nest;
}
function childrenOf(i){return book.lines.map((line,k)=>line.parent===i?k:-1).filter(k=>k>=0);}
function renderLines(){
  get('linesPanel').hidden=book.lines.length<2;
  const choices=get('lineSelect');
  choices.replaceChildren(...book.lines.map((_,i)=>new Option(lineDescription(i),String(i))));
  choices.value=String(book.active);
  const {parent,depth}=book.lines[book.active];
  const children=childrenOf(book.active);
  get('sourceLine').hidden=parent===null;
  get('childLine').hidden=!children.length;
  if(parent!==null)get('sourceLine').textContent='返回'+lineName(parent);
  if(children.length)get('childLine').textContent='切回'+lineName(children.at(-1));
  get('lineStatus').textContent=parent===null?'当前查看实局。线路菜单可打开已保留的变体。':
    '从'+lineName(parent)+'的第 '+depth+' 针后分出；双方的棋谱和比分分别保留。';
}
function showLine(i,resume=true){
  resetView();book.active=i;game=book.lines[i].state;
  get('audit').open=game.history.length===4;render();if(resume)queueCPU();
}
function switchLine(i){
  if(!unsavedContent){
    try{
      const stored=readStoredBook();
      if(stored){
        book=stored.book;bookId=stored.id;
        if(!book.lines[i])i=book.active;
        // CPU replies keep this bookmark generation valid across their writes.
        localStorage.setItem(selectionKey,stored.selectionRevision+':'+i);
        savedWarning='';
      }
    }catch{savedWarning='本机无法同步当前选谱。';}
  }
  showLine(i);
}
get('lineSelect').onchange=e=>switchLine(Number(e.target.value));
get('sourceLine').onclick=()=>switchLine(book.lines[book.active].parent);
get('childLine').onclick=()=>switchLine(childrenOf(book.active).at(-1));
get('exportBook').onclick=async()=>{
  await lastEdit;
  let exported=book;
  if(!unsavedContent){
    try{
      const stored=readStoredBook();
      if(stored){
        exported=stored.book;
        if(stored.id===bookId && exported.lines[book.active])exported.active=book.active;
      }
    }catch{ /* The page still has its last readable book. */ }
  }
  const body=JSON.stringify(exported,null,2)+'\n';
  const url=URL.createObjectURL(new Blob([body],{type:'application/json'}));
  const a=document.createElement('a');a.href=url;a.download='arc-rivals.json';a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
  get('fileStatus').textContent='已导出 '+exported.lines.length+' 条线路。';
};
get('importBook').onchange=async e=>{
  const file=e.target.files[0];if(!file)return;
  try{
    const incoming=ArcBook.read(JSON.parse(await file.text()));
    await replaceBook(incoming);
    get('fileStatus').textContent='已载入 '+book.lines.length+' 条线路。';
  }catch{get('fileStatus').textContent='载入失败，当前绣谱已保留。请检查文件格式、孔号与分支来源。';}
  e.target.value='';
};
function openDialog(id){clearTimeout(timer);get(id).showModal();}
get('rulesOpen').onclick=()=>openDialog('rules');
get('setupOpen').onclick=()=>openDialog('setup');
document.querySelectorAll('dialog').forEach(d=>d.addEventListener('close',queueCPU));
const newForm=get('newForm');
function modeChanged(){get('seatSelect').hidden=newForm.elements.mode.value!=='cpu';}
newForm.onchange=modeChanged;
newForm.onsubmit=e=>{
  e.preventDefault();
  const incoming=ArcBook.start(fresh(newForm.elements.opening.value,newForm.elements.mode.value,Number(get('side').value)));
  get('setup').close();get('fileStatus').textContent='';return replaceBook(incoming);
};
get('analysis').onclick=()=>{
  const base=visible(), hasChoice=selected.length===2;
  const after=hasChoice?G.stitch(base,selected):base;
  const sol=G.solve(after),line=hasChoice?[after.at(-1),...sol.line]:sol.line;
  forecast={base,line,step:0,margin:sol.margin,hasChoice};
  updateForecast();openDialog('forecast');
};
function updateForecast(){
  const {base,line,step,margin,hasChoice}=forecast;
  const here=[...base,...line.slice(0,step)],s=G.ledger(here).score;
  get('forecastText').textContent=(hasChoice?'固定所选一针后，':'从当前局面，')+'双方最优终局为'+outcome(margin)+'。当前步比分 '+s.cross+' ∶ '+s.nest+'。';
  get('forecastBoard').innerHTML='<svg aria-label="推演弧线" viewBox="0 0 800 180" preserveAspectRatio="none">'+draw(here)+'</svg>';
  get('forecastLine').innerHTML=line.map((p,i)=>'<li'+(step===i+1?' aria-current="step"':'')+'>'+letter(base.length+i)+' · '+names[(base.length+i)%2]+' '+fmt(p)+(i===0&&hasChoice?'（所选）':'')+'</li>').join('');
  get('fprev').disabled=!step;get('fnext').disabled=step===line.length;
}
get('fprev').onclick=()=>{forecast.step--;updateForecast();};
get('fnext').onclick=()=>{forecast.step++;updateForecast();};
// The two moves must always be valued against the same board and the same seat.
let comparison=null;
function setComparison(){
  const active=book.lines[book.active],children=childrenOf(book.active);
  const fork=cursor!==null?null:active.parent!==null?active:children.length?book.lines[children.at(-1)]:null;
  const depth=fork?fork.depth:Math.min(visible().length,2);
  const base=game.history.slice(0,depth), choices=G.moves(base);
  let first,second;
  if(fork) {
    first=book.lines[fork.parent].state.history[depth];
    second=fork.state.history[depth];
  }else{
    first=selected.length===2&&cursor===null&&depth===game.history.length?G.stitch(base,selected).at(-1):game.history[depth];
  }
  const gift=depth===1&&fmt(base[0])==='1–3';
  first=first||(gift?[2,8]:G.solve(base).line[0]);
  if(!second&&gift&&fmt(first)!=='4–5')second=[4,5];
  second=second||choices.find(p=>fmt(p)!==fmt(first))||first;
  comparison={base,choices};
  for(let i=0;i<2;i++){
    const select=get('candidate'+i);
    select.replaceChildren(...choices.map(pair=>new Option(fmt(pair),fmt(pair))));
    select.value=fmt(i===0?first:second);
  }
  updateComparison();openDialog('compare');
}
function displayedCandidate(i){
  return comparison.choices.find(p=>fmt(p)===get('candidate'+i).value);
}
function tacticalResult(base,move) {
  const next=G.stitch(base,move), sol=G.solve(next);
  const before=G.ledger(base).score,now=G.ledger(next).score, end=G.ledger([...next,...sol.line]).score;
  const seat=base.length%2, ownMargin=seat===0?sol.margin:-sol.margin;
  return {cross:now.cross-before.cross,nest:now.nest-before.nest,end,reply:sol.line,ownMargin,seat};
}
function updateComparison(){
  const {base,choices}=comparison,depth=base.length;
  const seat=depth%2;
  get('sharedPrefix').textContent='共同起点 · '+(depth?base.map((p,i)=>letter(i)+' '+fmt(p)).join('，'):'空白绣条')+'。轮到'+names[seat]+'下 '+letter(depth)+' 针。';
  const values=[];
  for(let i=0;i<2;i++){
    const move=displayedCandidate(i), result=tacticalResult(base,move);
    values.push(result.ownMargin);
    const replies=result.reply.map((p,k)=>letter(depth+k+1)+' '+fmt(p)).join(' → ');
    const nextScore=result.end.cross+' ∶ '+result.end.nest;
    const played=book.lines.flatMap((entry,k)=>{
      const history=entry.state.history;
      if(history.length!==4||!base.every((p,j)=>fmt(p)===fmt(history[j]))||fmt(history[depth])!==fmt(move))return [];
      const score=G.ledger(history).score;
      return [lineName(k)+' · 实战 '+score.cross+' ∶ '+score.nest];
    });
    get('plan'+i).innerHTML='<div class="planScore"><small>'+names[seat]+'可保证净分</small><b>'+sign(result.ownMargin)+'</b></div>'+
      '<dl><dt>本针即时得分</dt><dd>过线 +'+result.cross+' · 套线 +'+result.nest+'</dd>'+
      '<dt>双方最优的一条续局</dt><dd>'+(replies||'四针已完局')+'</dd>'+
      '<dt>终局 · 过线 ∶ 套线</dt><dd>'+nextScore+'</dd></dl>'+
      (played.length?'<p class="played">'+played.join('；')+'</p>':'');
  }
  let verdict;
  if(choices.length===1)verdict='余下只有这一针，两栏都会到达同一终局。';
  else if(fmt(displayedCandidate(0))===fmt(displayedCandidate(1)))verdict='两栏选择了同一针，换一个孔对即可比较。';
  else if(values[0]===values[1])verdict='双方最优时，两针为'+names[seat]+'保住的终局净分相同。';
  else {
    const k=values[0]>values[1]?0:1;
    verdict='选 '+fmt(displayedCandidate(k))+'，'+names[seat]+'能比另一针多保住 '+Math.abs(values[0]-values[1])+' 分。';
  }
  get('verdict').textContent=verdict;
}
function tryCandidate(i){
  const action=submit('fork',{depth:comparison.base.length,move:displayedCandidate(i)});
  get('compare').close();
  return action;
}
get('compareOpen').onclick=setComparison;
for(let i=0;i<2;i++){
  get('candidate'+i).onchange=updateComparison;
  get('try'+i).onclick=()=>tryCandidate(i);
}
if(game.history.length===4)get('audit').open=true;
render();
async function resumeBook(){
  for(const op of pendingEdits())await runEdit(op,epoch);
  queueCPU();
}
lastEdit=resumeBook();
