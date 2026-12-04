import {W,H,LIMIT,scenarios,start,name,leaps,solve,apply,record,validate,goal,continuations} from './engine.mjs';
const $ = id=>document.getElementById(id);
const KEY = 'endline.club.1';
const NAV_KEY = KEY + '.navigation';
let book={selected:'switchback', chapter:'switchback', records:{}}, storageOK=true, warning='';
let pendingRecords={};

function checkNavigation({selected,chapter}) {
  start(selected);
  if(!scenarios.slice(0,-1).some(s=>s.id===chapter)) throw Error('未知战术章。');
}
function readBook() {
  const raw=localStorage.getItem(KEY);
  if(!raw)return null;
  const parsed=JSON.parse(raw);
  checkNavigation(parsed);
  for(const [id,rec] of Object.entries(parsed.records)){
    if(rec.id!==id)throw Error('局谱与章节不符。');
    validate(rec);
  }
  return parsed;
}
try {
  book=readBook()??book;
  // Existing endline.club.1 saves supply the selection until the first navigation.
  const raw=localStorage.getItem(NAV_KEY);
  if(raw){
    const nav=JSON.parse(raw);
    checkNavigation(nav);
    book.selected=nav.selected;book.chapter=nav.chapter;
  }
} catch {warning='本地存档无法读取，已打开新场。';}
let current,states,cursor=null,source=null,hint=null,focusCell, placeOnly=false;
const config=()=>scenarios.find(x=>x.id===current.id);
const state=()=>states[cursor??states.length-1];
function refreshRecords() {
  try {
    const latest=readBook();
    if(latest)book.records={...latest.records,...pendingRecords};
  } catch {storageOK=false;}
}
function saveNavigation() {
  try {
    localStorage.setItem(NAV_KEY,JSON.stringify({selected:book.selected,chapter:book.chapter}));
  } catch {storageOK=false;}
}
function persist() {
  refreshRecords();
  book.records[current.id]=current;
  try{
    localStorage.setItem(KEY,JSON.stringify(book));
    pendingRecords={};
    storageOK=true;
    saveNavigation();
  }catch{pendingRecords[current.id]=current;storageOK=false;}
}
function showGame(rec) {
  cursor=null;source=null;hint=null;placeOnly=false;
  current=rec;states=validate(current);focusCell=state().ball;
  draw();
}
function enter(id) {
  refreshRecords();
  showGame(book.records[id]??record(id));
}
function navigate(id) {
  book.selected=id;if(id!=='duel')book.chapter=id;
  saveNavigation();
  enter(id);
}
function act(action) {
  try {
    const next=apply(state(),action);
    states.push(next);current=record(current.id,[...current.actions,action]);
    hint=null;placeOnly=false;warning='';persist();draw();
  } catch(e){$('status').textContent=e.message;}
}
function makeButton(label,id,handler,options={}) {
  const b=document.createElement('button');b.textContent=label;b.id=id;
  b.disabled=!!options.disabled;b.className=options.primary?'primary':'';
  b.onclick=handler;return b;
}
function modal(title,...children) {
  $('dlgtitle').textContent=title;$('dlgbody').replaceChildren(...children);$('dialog').showModal();
}
function textEl(tag,content) {const e=document.createElement(tag);e.textContent=content;return e;}
function retry() {
  const fresh=()=>{warning='';current=record(current.id);persist();showGame(current);};
  if(!current.actions.length){fresh();return;}
  modal('重置这一局？',textEl('p','当前局谱将从开局重新开始。需要保留的走法可先导出。'),makeButton('重新开场','resetConfirm',()=>{$('dialog').close();fresh();},{primary:true}));
}
function step(n){cursor=n;hint=null;warning='';focusCell=state().ball;draw();}
function startReplay(rec,imported) {
  const checked=validate(rec);
  source={saved:book.selected,imported};
  current=rec;states=checked;cursor=0;warning='';hint=null;focusCell=state().ball;draw();
}
function compareRoutes(){
  const rows=document.createElement('div');rows.className='branchlist';
  for(const branch of continuations(state())){
    const line=document.createElement('div');
    const destination=name(branch.to);
    line.append(textEl('strong',destination),
      textEl('span',branch.wins?'可进门 · 最少 '+branch.actions.length+' 跳':'本手无法进目标门'),
      makeButton('试看','branch-'+destination,()=>{
        const frame=cursor,parent=current;
        current=record(parent.id,[...parent.actions.slice(0,frame),...branch.actions]);
        source.parent={record:parent,frame};
        states=validate(current);$('dialog').close();step(frame+1);
        ($('next').disabled?$('returnRoute'):$('next')).focus({preventScroll:true});
      }));
    rows.append(line);
  }
  modal('比较下一跳',textEl('p','从当前帧试走不同落点。可进门的分支会附上最短后续，原局谱可随时取回。'),rows);
}
function returnToRoute(){
  const parent=source.parent;
  delete source.parent;
  current=parent.record;states=validate(current);step(parent.frame);
  $('compare')?.focus({preventScroll:true});
}
function undo() {
  if(!current.actions.length)return;
  current=record(current.id,current.actions.slice(0,-1));states.pop();hint=null;warning='已撤回一项行动。';persist();draw();
}
function assist() {
  const s=state(),path=solve(s.ball,s.bridges,s.team);
  if(!path){hint=null;warning='当前路线无法在本手进门，可撤回再试。';}
  else {hint=path[0].to;warning='观察 '+name(hint)+'，这一段跨过 '+path[0].over.map(name).join('、')+'。';}
  draw();
}
const side=team=>team==='east'?'东':'西';
const club=team=>team==='east'?'橙':'蓝';
function verdict(s) {
  if(s.result==='draw')return '回合用尽，双方握手言和。';
  if(s.result==='miss')return '攻势结束。撤回一步，或重新开场。';
  if(s.result && current.id==='duel')return club(s.result)+'方进球，比赛结束。';
  if(s.result) return s.result===config().team?'进球！本章攻破'+side(s.result)+'门。':'球进入己方终线。撤回一步再读这条线。';
  return '';
}
function board(s) {
  const options=leaps(s.ball,s.bridges), legal=new Set(options.map(o=>o.to));
  const frag=document.createDocumentFragment();
  for(let p=0;p<W*H;p++) {
    const b=document.createElement('button');
    const kind=p===s.ball?'ball':s.bridges.includes(p)?'token':legal.has(p)&&!s.result?'landing':'empty';
    b.className='cell '+kind+(hint===p?' hint':'');b.dataset.cell=name(p);b.tabIndex=p===focusCell?0:-1;
    const description={ball:'球',token:'桥子',landing:'可跳落点',empty:'空格'}[kind];
    b.setAttribute('aria-label',name(p)+' '+description);b.title=name(p)+' · '+description;
    if(kind!=='empty') b.append(document.createElement('i'));
    b.onfocus=()=>{focusCell=p;for(const old of $('grid').querySelectorAll('[tabindex="0"]')) old.tabIndex=-1;b.tabIndex=0;};
    b.onclick=()=>{
      if(cursor!==null || s.result) return;
      focusCell=p;
      if(placeOnly&&current.id==='duel'&&!s.chain.length&&(kind==='empty'||kind==='landing')&&!goal(p))act({type:'place',to:p});
      else if(kind==='landing'&&!placeOnly)act({type:'jump',to:p});
      else if(current.id==='duel'&&!s.chain.length&&kind==='empty'&&!goal(p))act({type:'place',to:p});
      else $('status').textContent=kind==='ball'?'点虚线圆环开始跳球。':kind==='token'?'桥子供双方跨越。请选择虚线落点。':goal(p)?'只能用跳球进入终线。':'此格不能作为本段落点。';
      if(document.activeElement===document.body)$('grid').querySelector('[data-cell="'+name(focusCell)+'"]').focus({preventScroll:true});
    };
    b.onkeydown=e=>{
      const delta={ArrowUp:[0,-1],ArrowDown:[0,1],ArrowLeft:[-1,0],ArrowRight:[1,0]}[e.key];if(!delta)return;
      e.preventDefault();const x=Math.min(W-1,Math.max(0,p%W+delta[0])),y=Math.min(H-1,Math.max(0,Math.floor(p/W)+delta[1]));
      $('grid').children[y*W+x].focus({preventScroll:true});
    };
    frag.append(b);
  }
  $('grid').replaceChildren(frag);
  const xy=p=>[(p%W+.5)*100,(Math.floor(p/W)+.5)*100];
  const path=s.chain.map(h=>xy(h.from)).concat([xy(s.ball)]);
  const line=document.createElementNS('http://www.w3.org/2000/svg','polyline');
  line.setAttribute('points',path.map(a=>a.join(',')).join(' '));line.setAttribute('fill','none');line.setAttribute('stroke','#ffba76');line.setAttribute('stroke-width',4);line.setAttribute('stroke-dasharray','11 7');
  $('traces').replaceChildren(line);
}
function ledger(count) {
  const log=$('log');log.replaceChildren();
  const row=(index,main,detail)=>{
    const line=document.createElement('div');line.className='logline';
    line.append(textEl('b',String(index).padStart(2,'0')),textEl('strong',main),textEl('small',detail));log.append(line);
  };
  for(let i=count;i>=1;i--) {
    const a=current.actions[i-1],s=states[i-1];
    if(a.type==='jump') {
      const over=leaps(s.ball,s.bridges).find(x=>x.to===a.to).over;
      row(i,name(s.ball)+' → '+name(a.to),'收桥 '+over.map(name).join('、'));
    } else if(a.type==='place')row(i,name(a.to),club(s.team)+'方放桥');
    else row(i,name(s.ball),club(s.team)+'方停球');
  }
  row(0,name(states[0].ball),'开球 · '+side(states[0].team)+'门方向');
}
function draw() {
  const previouslyFocused = document.activeElement?.id;
  const s=state(),cfg=config(),duel=current.id==='duel',replaying=cursor!==null;
  $('tactics').classList.toggle('active',!duel);$('duel').classList.toggle('active',duel);
  $('fieldmode').textContent=replaying?(source.parent?'分支试演':'局谱回放'):duel?'双人对局':'战术演练';
  $('turn').textContent=replaying?'FRAME '+String(cursor).padStart(2,'0')+' / '+String(current.actions.length).padStart(2,'0'):'TURN '+String(s.turn).padStart(2,'0')+' / '+(duel?LIMIT:'01');
  $('attack').textContent=(duel?club(s.team)+'方 · ':'')+(s.team==='east'?'攻东门 →':'← 攻西门');
  $('booklabel').textContent=duel?'LOCAL DERBY':'TACTICAL PLAYBOOK';
  $('chaptercount').textContent=duel?'2 PLAYERS':String(scenarios.indexOf(cfg)+1).padStart(2,'0')+' / 04';
  $('title').textContent=cfg.title;$('tag').textContent=cfg.tag;$('brief').textContent=cfg.note;
  const ch=$('chapterbar');ch.replaceChildren();
  if(!duel&&!replaying) {
    const sel=document.createElement('select');sel.id='chapterSelect';sel.setAttribute('aria-label','选择战术章');
    scenarios.slice(0,-1).forEach((v,i)=>{
      const o=document.createElement('option');o.value=v.id;
      const saved=book.records[v.id];
      const done=saved&&validate(saved).at(-1).result===v.team;
      o.textContent='第 '+(i+1)+' 章　'+v.title+(done?'　✓ 已攻破':'');sel.append(o);
    });
    sel.value=current.id;sel.onchange=()=>{warning='';navigate(sel.value);$('grid').querySelector('[tabindex="0"]').focus();};ch.append(sel);
  }
  const liveText=duel?(s.chain.length?'可继续跳，或停球交给对方。':'点内场空格放桥，或点虚线圆环跳球。'):'点虚线圆环跳球，一手内攻入'+side(s.team)+'门。';
  $('status').textContent=warning||verdict(s)||(replaying?'按步查看球与桥子的变化。':liveText);
  const buttons=$('buttons');buttons.replaceChildren();
  const add=(...args)=>buttons.append(makeButton(...args));
  if(replaying) {
    add('上一步','prev',()=>step(cursor-1),{disabled:cursor===0});add('下一步','next',()=>step(cursor+1),{disabled:cursor===current.actions.length,primary:true});
    if(source.parent)add('回原局谱','returnRoute',returnToRoute);
    else if(!duel&&!s.result&&leaps(s.ball,s.bridges).length)add('比较下一跳','compare',compareRoutes);
    add('退出回放','exit',()=>{enter(source.saved);$('replay').focus();});
  } else {
    if(duel && !s.result && !s.chain.length && leaps(s.ball,s.bridges).some(h=>!goal(h.to))) add(placeOnly?'取消放桥':'只放桥','placeMode',()=>{placeOnly=!placeOnly;warning=placeOnly?'放桥模式：选择内场空格，含虚线圈。':'';draw();},{primary:placeOnly});
    if(!s.result && duel && s.chain.length)add('停球换手','stop',()=>act({type:'stop'}),{primary:true});
    if(!duel && !s.result) add('提示','hint',assist);
    if(!duel && s.result===cfg.team && scenarios.indexOf(cfg)<3) add('下一章','advance',()=>navigate(scenarios[scenarios.indexOf(cfg)+1].id),{primary:true});
    add('撤回','undo',undo,{disabled:!current.actions.length});add('重开','restart',retry);
  }
  $('replay').disabled=replaying||!current.actions.length;
  $('persist').textContent=replaying?(source.parent?'分支试演，可单独导出这条变化。':source.imported?'正在查看导入的局谱。':'正在查看本局记录。'):(storageOK?'进度已自动保存在此浏览器。':'浏览器存储不可用，请导出局谱留存。');
  board(s);ledger(cursor??current.actions.length);
  $('changeChapter').hidden=duel||replaying;
  $('changeChapter').textContent=cfg.title+' · 换章';
  if(previouslyFocused && document.activeElement===document.body){
    let target=$(previouslyFocused);
    if(!target || target.disabled){
      target=replaying?($('next').disabled?$('exit'):$('next')):$('grid').querySelector('[tabindex="0"]');
    }
    target?.focus({preventScroll:true});
  }
}
for(let x=0;x<W;x++){const c=textEl('span',String.fromCharCode(65+x));c.className='coord x';c.style.left=((x+.5)/W*100)+'%';$('coords').append(c);}
for(let y=0;y<H;y++){const c=textEl('span',String(y+1));c.className='coord y';c.style.top=((y+.5)/H*100)+'%';$('coords').append(c);}
$('close').onclick=()=>$('dialog').close();
$('rules').onclick=()=>{
  const list=document.createElement('ol');list.className='rulelist';
  ['球可沿横、竖、斜共八向越过连续的桥子，落在紧接的第一个空格。橙色虚线圈标出此刻可跳的格。','每段跨过的桥子立刻移走。可用剩余桥子再次起跳、转向；球不能跳出场。','战术章限一次持球，攻入目标端的任意一格即完成。点击提示查看从当前局面出发的一段最短解。','双人每手在 B–H 列的空格放一枚公共桥子，或跳球后选择停球换手。落在虚线圈时优先跳球；若要在该格放桥，请使用放桥模式。','A 列是西门，I 列是东门。橙方攻东，蓝方攻西，乌龙球计给对方。第 36 手结束仍未进球则平局。','方向键选格，回车或空格行动；Tab 可进入操作按钮。可逐步导入、回放和导出局谱。'].forEach(t=>list.append(textEl('li',t)));
  modal('场边规则',list);
};
$('tactics').onclick=()=>{warning='';navigate(book.chapter);};
$('duel').onclick=()=>{warning='';navigate('duel');};
$('changeChapter').onclick=()=>$('chapterSelect')?.focus();
$('replay').onclick=()=>{startReplay(current,false);$('next').focus();};
$('save').onclick=()=>{
  const url=URL.createObjectURL(new Blob([JSON.stringify(current,null,2)],{type:'application/json'}));
  const a=document.createElement('a');a.href=url;a.download='endline-'+current.id+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
};
$('load').onclick=()=>$('file').click();
$('file').onchange=async e=>{
  const f=e.target.files[0];if(!f)return;
  try{if(f.size>60000)throw Error('文件超过 60 KB。');startReplay(JSON.parse(await f.text()),true);}
  catch(err){$('status').textContent='导入失败。'+err.message;}
  e.target.value='';
};
showGame(book.records[book.selected]??record(book.selected));
