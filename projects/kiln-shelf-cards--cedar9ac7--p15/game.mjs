import {tr,markName,shelfName,toggleLanguage,translatePage,guideBody} from './language.mjs';
import {levels, marks, moves, change, report, goals, solve, stars, cellName} from './engine.mjs';
import {icon, rune, decoration} from './art.mjs';

const $=id=>document.getElementById(id);
const shelves=levels.map(level=>{
  const terminals=goals(level);
  return {...level,terminals,par:solve(level.start,terminals).length};
});
const palette=[
  ['#e7bd82','#994a2e','#6d3c29'],['#adcdc0','#295f54','#234e45'],
  ['#eeead4','#365d77','#344e63'],['#c3d1b5','#455f43','#354d38'],
  ['#e3c18c','#955037','#673c2a'],['#c6d9d3','#315f70','#234d59'],
  ['#dedfc4','#4a715c','#354e43'],['#eadab8','#8c5138','#60372b'],
  ['#abc8ba','#376650','#284d3c']
];
const backPalette=[
  ['#e4dcca','#476e65','#314e48'],['#d5b080','#8e5135','#653923'],
  ['#b5c7c6','#3c6172','#304d59'],['#e1cbb0','#9a593e','#623e30'],
  ['#b2c9ba','#43674e','#304d39'],['#e7dab9','#946441','#67452f'],
  ['#dfb99a','#895141','#693d32'],['#c5d6cc','#436959','#334e43'],
  ['#e4c29a','#8a5036','#683a2c']
];
const key='kilnshelf-cedar-p15-v1';
let shelfIndex=0,selected=0,hist=[],best=Array(6).fill(null),state=[],info='',won=false;
let journals=shelves.map(()=>({selected:0,history:[]}));
let modalOpener=null;
const level=()=>shelves[shelfIndex];
function rebuild(){
  state=[...level().start];
  for(const [i,op] of hist) state[i]=change(state[i],op);
}
function restore(){
  try{
    const raw=localStorage.getItem(key);
    if(!raw) return;
    const d=JSON.parse(raw),validIndex=n=>Number.isInteger(n)&&n>=0&&n<9;
    const validJournal=j=>j && validIndex(j.selected) && Array.isArray(j.history) &&
      j.history.every(a=>Array.isArray(a)&&a.length===2&&validIndex(a[0])&&moves.includes(a[1]));
    if(!Number.isInteger(d.shelf) || !shelves[d.shelf] || !Array.isArray(d.best) ||
      d.best.length!==shelves.length || !d.best.every((v,i)=>v===null || (Number.isSafeInteger(v)&&v>=shelves[i].par))) throw Error('invalid progress');
    if(d.version===1 && validJournal(d)){
      journals[d.shelf]={selected:d.selected,history:d.history};
    }else if(d.version===2 && Array.isArray(d.journals) && d.journals.length===shelves.length && d.journals.every(validJournal)){
      journals=d.journals;
    }else throw Error('invalid journal');
    shelfIndex=d.shelf;selected=journals[shelfIndex].selected;hist=journals[shelfIndex].history;best=d.best;
  } catch {info=tr('The saved shelf could not be read. A fresh shelf is ready.','上次的进度无法读取，已重新摆好第一关。');}
}
function save(){
  journals[shelfIndex]={selected,history:hist};
  try {localStorage.setItem(key,JSON.stringify({version:2,shelf:shelfIndex,journals,best}));}
  catch {info=tr('Storage is unavailable. You can play for this session.','浏览器存储不可用，可继续在本次会话中游玩。');}
}
function tileLabel(i,visible){
  const face=state[i]<4?tr('front','正面'):tr('back','背面');
  return cellName(i)+', '+face+', '+visible.map((m,k)=>tr(['north','east','south','west'][k],['上','右','下','左'][k])+' '+markName(m)).join(', ');
}
function drawBoard(r){
  const sides=['n','e','s','w'];
  $('board').innerHTML=[0,1,2].map(y=>'<div class="boardrow" role="row">'+[0,1,2].map(x=>{
    const i=y*3+x,pose=state[i],p=(pose<4?palette:backPalette)[i];
    return '<div role="gridcell" aria-selected="'+(i===selected)+'" class="cellbox"><button class="tile '+(i===selected?'selected':'')+'" data-cell="'+i+'" tabindex="'+(i===selected?0:-1)+'" aria-label="'+tileLabel(i,r.visible[i])+'" style="--paper:'+p[0]+';--pigment:'+p[1]+';--edge:'+p[2]+'">'+decoration(i,pose)+r.visible[i].map((m,k)=>'<span class="edge '+sides[k]+'">'+rune(m)+'</span>').join('')+'</button>'+r.seams.filter(b=>b.i===i).map(b=>'<span aria-hidden="true" class="break '+b.axis+'">×</span>').join('')+'</div>';
  }).join('')+'</div>').join('');
}
function chainLine(c){
  const label=c.axis==='row'?c.number+1:String.fromCharCode(65+c.number);
  return '<div class="chain" aria-label="'+(c.axis==='row'?tr('row','行'):tr('column','列'))+' '+label+tr(', target ','，目标 ')+c.target.map(i=>i===null?tr('any','任意'):markName(i)).join(', ')+', '+(c.ok?tr('matched','吻合'):tr('open','待合'))+'"><strong>'+label+'</strong><span class="targets">'+c.target.map(m=>'<span>'+rune(m,18)+'</span>').join('')+'</span><span class="stamp '+(c.ok?'ok':'')+'">'+(c.ok?icon('check',13)+tr('Matched','吻合'):'<em></em> '+tr('Open','待合'))+'</span></div>';
}
function draw(focus=false){
  const l=level(),r=report(l,state);
  won=r.won;
  $('edition').textContent=tr('SHELF ','窑架 ')+String(shelfIndex+1).padStart(2,'0')+' / 06';
  $('title').textContent=shelfName(l,shelfIndex);
  $('slipnumber').textContent='NO. '+String(shelfIndex+1).padStart(2,'0');
  $('selected').textContent=cellName(selected)+' · '+(state[selected]<4?tr('Front','正面'):tr('Back','背面'));
  $('moves').textContent=hist.length;$('par').textContent=l.par;$('matched').textContent=r.chains.filter(c=>c.ok).length+'/6';
  drawBoard(r);
  $('chains').innerHTML=[tr('Rows · read right →','横行 · 依次读右边 →'),tr('Columns · read down ↓','纵列 · 依次读下边 ↓')].map((label,g)=>'<div class="linegroup"><h3>'+label.toUpperCase()+'</h3>'+r.chains.slice(3*g,3*g+3).map(chainLine).join('')+'</div>').join('');
  $('undo').disabled=!hist.length;$('reset').disabled=!hist.length;
  $('turn').disabled=$('flip').disabled=$('hint').disabled=won;
  $('feedback').textContent=info || (won?tr('Shelf complete. Open Shelves to continue, or replay this board.','本关已完成。可选关继续，或重玩本关。'):'');
  if(focus) document.querySelector('[data-cell="'+selected+'"]').focus({preventScroll:true});
}
function select(i,focus=true){
  selected=i;save();draw(focus);
}
function play(op,focus=false){
  if(won) return;
  hist.push([selected,op]); state[selected]=change(state[selected],op);
  info=cellName(selected)+(op==='turn'?tr(' turned clockwise.',' 已顺转。'):tr(' flipped to its ',' 已翻到')+(state[selected]<4?tr('front.','正面。'):tr('back.','背面。')));
  if(report(level(),state).won) best[shelfIndex]=Math.min(best[shelfIndex]??Infinity,hist.length);
  save();draw(focus);
  if(won) result();
}
function undo(focus=false) {
  if(!hist.length) return;
  const [i]=hist.pop();selected=i;rebuild();info=tr('Undid the last move on '+cellName(i)+'.','已撤销 '+cellName(i)+' 的上一步。');save();draw(focus);
}
function start(i,replay=false){
  shelfIndex=i;
  const journal=replay?{selected:0,history:[]}:journals[i];
  selected=journal.selected;hist=journal.history;info='';rebuild();save();draw();window.scrollTo(0,0);
}
function hint(){
  const path=solve(state,level().terminals);
  if(!path?.length) return;
  selected=path[0].i;
  info=cellName(selected)+' · '+(path[0].action==='turn'?tr('Turn clockwise','顺转'):tr('Flip the tile','翻面'))+tr('. Shortest route from here: '+path.length+' '+(path.length===1?'move.':'moves.'),'。当前最短解还需 '+path.length+' 步。');
  save();draw();
}
function openDialog(tag,html){
  modalOpener=document.activeElement;
  $('modalTag').textContent=tag;$('modalbody').innerHTML=html;
  const modal=$('modal');
  if(!modal.open) modal.showModal();
  $('close').focus();
}
function closeDialog(){if($('modal').open)$('modal').close();}
$('modal').addEventListener('close',()=>{if(modalOpener?.isConnected && !modalOpener.disabled)modalOpener.focus({preventScroll:true});else document.querySelector('.tile.selected')?.focus({preventScroll:true});});
function guide(){
  openDialog(tr('PLAYING GUIDE','玩法'),guideBody());
}
function collection() {
  openDialog(tr('COLLECTION','窑架收藏'),'<h2>'+tr('Your shelves','选择关卡')+'</h2>'+shelves.map((l,i)=>'<button class="shelfchoice" data-shelf="'+i+'"><span>'+String(i+1).padStart(2,'0')+'</span><strong>'+shelfName(l,i)+'</strong><small>'+(best[i]===null?(i===shelfIndex?tr('Current','当前关卡'):(journals[i].history.length?tr('In progress','进行中'):tr('Unplayed','未开始'))):stars(best[i],l.par)+'★ · '+best[i]+tr(' moves',' 步'))+'</small></button>').join(''));
}
function result(){
  const count=hist.length,score=stars(count,level().par);
  const note=tr('All six lines match in <b>'+count+' moves</b>. The proven minimum is '+level().par+'. Your best is '+best[shelfIndex]+'.','六条符文链全部吻合，共 <b>'+count+' 步</b>。本关最少 '+level().par+' 步，个人最佳 '+best[shelfIndex]+' 步。');
  openDialog(tr('SHELF COMPLETE','烧制完成'),'<h2>'+shelfName(level(),shelfIndex)+'</h2><div class="stars" aria-label="'+score+tr(' out of three stars',' 星，共三星')+'">'+[1,2,3].map(i=>'<span class="'+(i<=score?'on':'')+'">'+icon('star',30)+'</span>').join('')+'</div><p>'+note+'</p><div class="resultbtns"><button data-next class="primary">'+(shelfIndex<5?tr('Next shelf','下一关'):tr('Your shelves','选关'))+' '+icon('arrow')+'</button><button class="secondary" data-replay>'+tr('Replay shelf','重玩本关')+'</button></div>');
}
$('board').addEventListener('click',e=>{const t=e.target.closest('[data-cell]');if(t)select(+t.dataset.cell);});
$('board').addEventListener('keydown',e=>{
  if(e.metaKey||e.altKey) return;
  const x=selected%3,y=Math.floor(selected/3),k=e.key.toLowerCase();
  const nav={arrowleft:y*3+Math.max(0,x-1),arrowright:y*3+Math.min(2,x+1),arrowup:Math.max(0,y-1)*3+x,arrowdown:Math.min(2,y+1)*3+x,home:e.ctrlKey?0:y*3,end:e.ctrlKey?8:y*3+2};
  if(k in nav){e.preventDefault();select(nav[k]);return;}
  if(e.ctrlKey)return;
  if(['r','f','z'].includes(k)){e.preventDefault();if(k==='z')undo(true);else play(k==='r'?'turn':'flip',true);}
});
$('modalbody').addEventListener('click',e=>{
  const s=e.target.closest('[data-shelf]');
  if(s){closeDialog();if(+s.dataset.shelf!==shelfIndex)start(+s.dataset.shelf);return;}
  if(e.target.closest('[data-next]')){if(shelfIndex===5){collection();return;}closeDialog();start(shelfIndex+1);}
  if(e.target.closest('[data-replay]')){closeDialog();start(shelfIndex,true);}
});
$('guide').onclick=guide;$('collection').onclick=collection;$('close').onclick=closeDialog;
$('turn').onclick=()=>play('turn');$('flip').onclick=()=>play('flip');$('hint').onclick=hint;
$('undo').onclick=()=>undo();$('reset').onclick=()=>start(shelfIndex,true);
document.querySelectorAll('[data-icon]').forEach(el=>el.innerHTML=icon(el.dataset.icon));
$('language').onclick=()=>{toggleLanguage();info='';draw();};
translatePage();restore();rebuild();draw();
