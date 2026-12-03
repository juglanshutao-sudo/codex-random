import {exportGame,importGame,maxBytes,routeLegs} from './transfer.mjs';
import {label,square,movesFrom,counts,signature} from './rules.mjs';
import {studies,fresh,frames,solved,outcome,readSave,computer,description} from './game.mjs';
const $=id=>document.getElementById(id);
const key='loop-harbour-1:', modes={study:'残局习题',local:'同屏双人',cpu:'人机对弈'};
const X=n=>130+52*(n%6), Y=n=>130+52*Math.floor(n/6);
let game,seq,cursor,from=null,to=null,choice=0,focus=0,msg='',timer,confirmAction,activeLevel=0;
let saveOK=true, leg=-1, lessonID='', pendingImport=null;
function load(mode,level,imported=null) {
  clearTimeout(timer); leg=-1;lessonID='';game=fresh(mode,level); msg='';saveOK=true;
  try {if(imported)game=imported;else {const data=localStorage.getItem(key+mode+level); if(data) game=readSave(data);}}
  catch {msg='存档无法读取，已重新开局。';saveOK=false;}
  seq=frames(game); cursor=seq.length-1; from=null;to=null;choice=0;
  if(mode==='study'&&!cursor) from=square(studies[level].from);
  focus=from??24;remember();render();schedule();
}
function remember(){
  try{localStorage.setItem(key+'active',JSON.stringify([game.mode,game.level]));localStorage.setItem(key+game.mode+game.level,JSON.stringify(game));}
  catch{saveOK=false;}
}
function schedule() {
  clearTimeout(timer);
  if(!document.querySelector('dialog[open]')&&game.mode==='cpu'&&cursor===seq.length-1&&seq[cursor].side===-1&&!outcome(game,seq[cursor])) {
    timer=setTimeout(()=>{const f=seq.at(-1),m=computer(f.board,f.side);if(m) perform(m);},320);
  }
}
function perform(m){
  game.history.push(signature(m));seq=frames(game);cursor=seq.length-1;from=null;to=null;choice=0;msg='';remember();render();schedule();
}
function arcsPath(m) {
  let d='M '+X(m.from)+' '+Y(m.from);
  m.edges.forEach((sign,k)=>{
    const p=m.path[k+1];
    d+=sign?' A '+52*m.rail+' '+52*m.rail+' 0 1 '+(sign>0?0:1)+' '+X(p)+' '+Y(p):' L '+X(p)+' '+Y(p);
  });
  return d;
}
function tracks(){
  let s='';
  for(let i=0;i<6;i++){const c=130+52*i;s+='<path class="grid" d="M130 '+c+'H390 M'+c+' 130V390"/>';s+='<text x="'+c+'" y="14" text-anchor="middle">'+'ABCDEF'[i]+'</text><text x="11" y="'+(c+4)+'">'+(i+1)+'</text>';}
  for(const k of [1,2]) {
    const r=52*k;
    for(const [x,y,sx,sy] of [[130,130,1,1],[390,130,-1,1],[390,390,-1,-1],[130,390,1,-1]]){
      s+='<path class="track level'+k+'" d="M '+(x+sx*r)+' '+y+' A '+r+' '+r+' 0 1 '+(sx*sy>0?0:1)+' '+x+' '+(y+sy*r)+'"/>';
    }
  }
  return s;
}
const staticTracks=tracks();
function arrows(move) {
  let output='';
  for(let i=0;i<move.edges.length;i++){
    if(move.edges[i])continue;
    const a=move.path[i], b=move.path[i+1];
    // A chevron at the midpoint cannot be hidden by a piece on either endpoint.
    const angle=Math.atan2(Y(b)-Y(a),X(b)-X(a))*180/Math.PI;
    output+='<path class="bearing" d="M-3 -4 L2 0 -3 4" transform="translate('+((X(a)+X(b))/2)+' '+((Y(a)+Y(b))/2)+') rotate('+angle+')"/>';
  }
  return output;
}
function draw(board,legal,preview,segment) {
  let s=staticTracks;
  if(preview){const d=arcsPath(preview);s+='<path d="'+d+'" class="pathUnder"/><path d="'+d+'" class="pathOver"/>';s+=arrows(preview);if(segment){const part=arcsPath(segment);s+='<path d="'+part+'" class="legPath"/>';s+=arrows(segment);}}
  for(let i=0;i<36;i++) {
    const color=board[i],dest=legal.some(m=>m.to===i);
    s+='<g class="cell" role="button" aria-label="'+label(i)+' '+(color===1?'蓝子':color===-1?'红子':'空点')+(dest?' 可落点':'')+'" tabindex="'+(i===focus?'0':'-1')+'" data-n="'+i+'" transform="translate('+X(i)+' '+Y(i)+')">';
    s+='<circle class="gridpoint" r="2.2"/>';
    if(dest&&!color)s+='<circle class="legal" r="5.2"/>';
    if(color){const fill=color===1?'#145e65':'#af4c3c';s+='<circle r="16.5" cy="1.4" fill="#6b6048" opacity=".28"/><circle r="15.5" fill="'+fill+'" stroke="#f7f0dc" stroke-width="1.4"/><circle r="12.5" fill="none" stroke="#f7f0dc" stroke-width=".8" opacity=".55"/>';s+=color===1?'<path d="M-6 2 Q-3 -1 0 1 T6 1" fill="none" stroke="#f7f0dc" stroke-width="1.7"/>':'<path d="M0 -4 L4 0 0 4 -4 0Z" fill="#f7f0dc"/>';}
    if(from===i)s+='<circle class="selected" r="20"/>';
    if(dest&&color&&to===null)s+='<circle class="target" r="21"/>';
    if(to===i)s+='<path class="landmark" d="M-22 -12v-10h10 M12 -22h10v10 M22 12v10h-10 M-12 22h-10v-10"/>';
    s+='<rect class="hit" x="-25.5" y="-25.5" width="51" height="51" rx="5"/></g>';
  }
  $('board').innerHTML=s;
}
function optionsFor(){return from===null?[]:movesFrom(seq[cursor].board,from).filter(m=>m.to===to).sort((a,b)=>a.arcs-b.arcs||a.path.length-b.path.length);}
function render() {
  const f=seq[cursor], live=cursor===seq.length-1, history=!live, study=game.mode==='study',end=live?outcome(game,f):'';
  const legal=from===null?[]:movesFrom(f.board,from),opts=optionsFor(),selected=opts[choice];
  const preview=selected||f.last, id=preview?signature(preview):'';
  if(id!==lessonID){leg=-1;lessonID=id;}
  const legs=preview?.arcs?routeLegs(preview):[];
  $('lesson').hidden=!legs.length;
  $('learn').setAttribute('aria-expanded',String(leg>=0));$('learn').textContent=leg<0?'逐段读线':'看整条航线';
  $('lessonControls').hidden=leg<0;
  if(leg>=0&&legs[leg]){
    $('legText').textContent=(leg+1)+' / '+legs.length+' · '+legs[leg].name;
    $('legPrev').disabled=leg===0;$('legNext').disabled=leg===legs.length-1;
  }
  const [a,b]=counts(f.board);draw(f.board,legal,preview,legs[leg]?.move);
  document.querySelectorAll('[data-mode]').forEach(el=>el.setAttribute('aria-pressed',String(el.dataset.mode===game.mode)));
  $('modeTag').textContent=modes[game.mode];$('score').textContent='海蓝 '+a+'  /  朱红 '+b;
  $('chapter').textContent=study?'航路习题  '+String(game.level+1).padStart(2,'0')+' / 03':game.mode==='cpu'?'蓝方执子 · 电脑执红':'两人交替执子';
  $('title').textContent=study?studies[game.level].name:(game.mode==='cpu'?'与领航员对弈':'两岸对局');
  $('instructions').textContent=study?studies[game.level].hint:'一步可走向邻近空点。想吃子时，寻找一条穿过盘外圆弧的航线。';
  $('route').textContent=history?'第 '+cursor+' 手 · 回放':end|| (selected?description(selected):from!==null?label(from)+' → ?':(f.side===1?'海蓝':'朱红')+'方行棋');
  const options=$('options');options.replaceChildren();
  if(selected?.arcs)opts.forEach((m,j)=>{const btn=document.createElement('button');btn.textContent=(m.rail===1?'内环':'外环')+' · '+m.arcs+' 弧 · 先经 '+label(m.path[1]);btn.setAttribute('aria-pressed',String(choice===j));btn.onclick=()=>{choice=j;msg='';render();};options.append(btn);});
  $('message').textContent=msg||(history?'可前后翻阅，回到最新一步后继续。':end?(study?'已记录此题的航线，可以查看棋谱。':'终局棋谱可逐手回放。'):selected?'金线为本手实际通过的路径。':from===null?'选择一枚己方棋子。':'选择标记的格点或敌子，预览路线。');
  $('commit').textContent=history?'返回当前棋局':end&&study?(game.level<2?'下一道习题 →':'开始人机对弈 →'):'落子';
  $('commit').disabled=live&&!(end&&study)&&(!selected||Boolean(end));
  $('studyNav').replaceChildren();
  if(study)studies.forEach((p,i)=>{const el=document.createElement('button');el.textContent=(i+1)+' · '+p.name;el.setAttribute('aria-pressed',String(i===game.level));el.onclick=()=>{activeLevel=i;load('study',i);};$('studyNav').append(el);});
  $('stepCount').textContent=game.history.length+' 手';$('position').textContent=cursor+' / '+game.history.length;
  $('prev').disabled=!cursor;$('next').disabled=live;$('agree').hidden=study;$('agree').disabled=Boolean(end)||history;
  $('saveState').textContent=saveOK?'本机已保存':'仅本次会话';
  const record=$('record');record.replaceChildren();seq.slice(1).forEach((item,i)=>{const li=document.createElement('li');li.textContent=(i%2?'红 ':'蓝 ')+description(item.last);record.append(li);});
}
function select(n){
  const f=seq[cursor];
  if(cursor!==seq.length-1||outcome(game,f)||(game.mode==='cpu'&&f.side===-1))return;
  focus=n;msg='';
  if(f.board[n]===f.side){from=from===n?null:n;to=null;choice=0;}
  else if(from!==null&&movesFrom(f.board,from).some(m=>m.to===n)){to=n;choice=0;}
  else {to=null;msg='这条路线走不通。普通步须相邻，吃子须过弧且途中无子。';}
  render();
}
$('board').addEventListener('click',e=>{const cell=e.target.closest('[data-n]');if(cell)select(+cell.dataset.n);});
$('board').addEventListener('keydown',e=>{
 const cell=e.target.closest('[data-n]');if(!cell)return;const n=+cell.dataset.n;
 if(['Enter',' '].includes(e.key)){e.preventDefault();select(n);}
 else {const vectors={ArrowUp:[0,-1],ArrowDown:[0,1],ArrowLeft:[-1,0],ArrowRight:[1,0]};
 if(!vectors[e.key])return;e.preventDefault();const [dx,dy]=vectors[e.key];focus=Math.max(0,Math.min(5,n%6+dx))+6*Math.max(0,Math.min(5,Math.floor(n/6)+dy));render();}
 $('board').querySelector('[data-n="'+focus+'"]').focus();
});
$('commit').onclick=()=>{
 if(cursor!==seq.length-1){replay(seq.length-1);return;}
 if(game.mode==='study'&&outcome(game,seq[cursor])){if(game.level<2){activeLevel=game.level+1;load('study',activeLevel);}else load('cpu',0);return;}
 const m=optionsFor()[choice];if(!m)return;
 if(game.mode==='study'&&!solved(game.level,m)){msg='这是合法着法，尚未满足题面航线。可切换路线或改选棋点。';render();return;}perform(m);
};
function replay(i){clearTimeout(timer);cursor=i;from=null;to=null;choice=0;msg='';render();schedule();}
$('prev').onclick=()=>replay(cursor-1);$('next').onclick=()=>replay(cursor+1);
document.querySelectorAll('[data-mode]').forEach(el=>el.onclick=()=>load(el.dataset.mode,el.dataset.mode==='study'?activeLevel:0));
function openDialog(dialog){clearTimeout(timer);dialog.showModal();}
for(const dialog of document.querySelectorAll('dialog'))dialog.addEventListener('close',schedule);
function ask(q,d,fn){$('question').textContent=q;$('detail').textContent=d;confirmAction=fn;openDialog($('confirm'));}
$('restart').onclick=()=>ask('重新开始这一局？','此玩法的现有棋谱将清空。',()=>{game=fresh(game.mode,game.level);remember();load(game.mode,game.level);});
$('agree').onclick=()=>ask('双方同意收局？',game.mode==='cpu'?'电脑接受提前收局，按当前余子数定胜负。':'请两位玩家确认。当前余子较多的一方获胜，相同则和局。',()=>{game.agreed=true;clearTimeout(timer);remember();render();});
$('yes').onclick=()=>{$('confirm').close();confirmAction?.();};$('cancel').onclick=()=>$('confirm').close();
$('help').onclick=()=>openDialog($('rules'));$('closeHelp').onclick=()=>$('rules').close();
$('learn').onclick=()=>{leg=leg<0?0:-1;render();};
$('legPrev').onclick=()=>{leg--;render();};$('legNext').onclick=()=>{leg++;render();};
$('export').onclick=()=>{
  const blob=new Blob([exportGame(game)],{type:'application/json'});
  const url=URL.createObjectURL(blob),anchor=document.createElement('a');
  anchor.href=url;anchor.download='loop-harbour-'+game.mode+'-'+game.history.length+'.json';
  document.body.append(anchor);anchor.click();anchor.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
};
$('import').onclick=()=>{
  pendingImport=null;$('file').value='';$('takeGame').disabled=true;$('importReport').textContent='';
  openDialog($('importDialog'));
};
$('backImport').onclick=()=>$('importDialog').close();
$('file').onchange=async()=>{
  pendingImport=null;$('takeGame').disabled=true;$('importReport').textContent='';
  const file=$('file').files[0];if(!file)return;
  try{
    if(file.size>maxBytes)throw Error('文件超过 1 MiB。');
    const text=await file.text();if(file!==$('file').files[0]||!$('importDialog').open)return;
    pendingImport=importGame(text);const g=pendingImport;
    $('importReport').textContent=[modes[g.mode],g.mode==='study'?studies[g.level].name:'标准开局',g.history.length+' 手','逐手验证通过'].join(' · ');
    $('takeGame').disabled=false;
  }catch(error){$('importReport').textContent=error.message;}
};
$('takeGame').onclick=()=>{
  if(!pendingImport)return;const imported=pendingImport;pendingImport=null;
  $('importDialog').close();if(imported.mode==='study')activeLevel=imported.level;load(imported.mode,imported.level,imported);
};
let mode='study',level=0;try {const active=JSON.parse(localStorage.getItem(key+'active'));if(active&&Object.hasOwn(modes,active[0])&&Number.isInteger(active[1])&&studies[active[1]])[mode,level]=active;}catch{}
if(mode==='study')activeLevel=level;load(mode,level);
