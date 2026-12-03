import {N,corners,throne,coord,index,owner,opposite,targets,puzzles,initial,advance,agreement,readGame} from './engine.mjs';
import {explanation,direction} from './witnesses.mjs';
const $=s=>document.getElementById(s);
const labels={A:'攻方',D:'守方','=':'和局'};
const pieces={A:'攻军',D:'守军',K:'王','.':'空格'};
const modes={duo:'同机双人',soloA:'单人 · 执攻',soloD:'单人 · 执守'};
const reasons={escape:'王已沿标记路线进入角堡。',ring:'标记的攻军合上围圈，王与所有守军均无法通往边线。',king:'标记格封住王的全部必要邻面。',immobile:'轮到的一方无合法步。',repeat:'相同棋面与行棋方第三次出现。',agreed:'对局双方同意和棋。'};
const key='corner-king.game.1';
let start='opening',mode='duo',swapped=false,history=[initial(start)],cursor=0,selected=null,focus=index('F6'),worker=null,confirmFn;
const cells=[], humanSide=()=>mode==='soloA'?'A':'D', last=()=>history.at(-1);
const sideName=side=>labels[side];
const seat=side=>mode==='duo'?(side===(swapped?'D':'A')?'玩家一':'玩家二'):(side===humanSide()?'你':'陪练');
const isHuman=()=>mode==='duo'||last().side===humanSide();
function serial(){
 return {format:'corner-king/1',start,mode,swapped,moves:history.filter(h=>h.from!==undefined).map(h=>[coord(h.from),coord(h.to)]),draw:last().result?.reason==='agreed'};
}
function persist(){try{localStorage.setItem(key,JSON.stringify(serial()));}catch{$('notice').textContent='浏览器无法自动保存，可导出棋谱留存。';}}
function restore(data){
 const loaded=readGame(data);
 stopAI();start=data.start;mode=data.mode;swapped=data.swapped===true;history=loaded;cursor=history.length-1;selected=null;focus=last().to??index('F6');
}
function stopAI(){if(worker){worker.terminate();worker=null;}}
function maybeAI(){
 if(worker||cursor!==history.length-1||last().result||isHuman())return;
 worker=new Worker(new URL('./opponent.mjs',import.meta.url),{type:'module'});
 worker.onmessage=e=>{stopAI();if(e.data)commit(...e.data);};
 worker.onerror=()=>{stopAI();$('notice').textContent='陪练计算失败。可刷新重试，棋局已保存在本机。';};
 worker.postMessage({board:last().board,side:last().side});
}
function commit(from,to){
 history.push(advance(history,from,to));cursor=history.length-1;selected=null;focus=to;
 $('notice').textContent='';persist();render();maybeAI();
}
function fresh(id,kind,reverse=false){
 stopAI();start=id;mode=kind;swapped=reverse;history=[initial(id)];cursor=0;selected=null;focus=index('F6');
 $('notice').textContent='';persist();render();maybeAI();
}
function view(i){stopAI();cursor=i;selected=null;focus=history[i].to??index('F6');render();maybeAI();}
function pick(i){
 focus=i;
 if(cursor!==history.length-1){$('notice').textContent='复盘中，回到最新一步即可继续对弈。';return;}
 if(last().result||!isHuman())return;
 const h=last();
 if(selected!==null&&targets(h.board,selected).includes(i)){commit(selected,i);return;}
 if(owner(h.board[i])===h.side){
  selected=selected===i?null:i;$('notice').textContent='';render();return;
 }
 selected=null;$('notice').textContent='请选择'+labels[h.side]+'的一枚棋子。';render();
}
function keypress(e,i){
 let j=i;
 switch(e.key){
  case 'ArrowUp':if(i>=N)j-=N;break;
  case 'ArrowDown':if(i<110)j+=N;break;
  case 'ArrowLeft':if(i%N>0)j--;break;
  case 'ArrowRight':if(i%N<10)j++;break;
  case 'Home':j=i-i%N;break;
  case 'End':j=i-i%N+10;break;
  case 'Escape':selected=null;render();return;
  default:return;
 }
 e.preventDefault();cells[focus].tabIndex=-1;focus=j;cells[j].tabIndex=0;cells[j].focus();
}
function buildBoard(){
 for(const name of ['north','south','west','east']){
  const node=document.querySelector('.'+name);
  for(let i=0;i<N;i++){const s=document.createElement('span');s.textContent=['north','south'].includes(name)?String.fromCharCode(65+i):11-i;node.append(s);}
 }
 for(let i=0;i<N*N;i++){
  const b=document.createElement('button');b.type='button';b.dataset.cell=coord(i);
  b.addEventListener('click',()=>pick(i));b.addEventListener('keydown',e=>keypress(e,i));
  $('board').append(b);cells.push(b);
 }
}
function drawBoard(h,legal,passage){
 for(let i=0;i<cells.length;i++){
  const b=cells[i],p=h.board[i],styles=['sq'];
  if(i%2)styles.push('dark');
  if(corners.includes(i))styles.push('fort');
  if(i===throne)styles.push('throne');
  if(i===h.from)styles.push('last');
  if(i===h.to)styles.push('lastto');
  if(h.captures.some(c=>c.at===i))styles.push('capture');
  if(h.result?.cells.includes(i))styles.push(h.result.winner==='D'?'trail':'ring');
  if(i===selected)styles.push('selected');
  if(legal.includes(i)){
    styles.push('legal');
    if(corners.includes(i))styles.push('winmove');
  }
  const routeIndex=passage.indexOf(i);
  if(routeIndex>=0)styles.push('passage');
  b.className=styles.join(' ');b.tabIndex=i===focus?0:-1;
  const description=[coord(i),pieces[p],corners.includes(i)?'角堡':i===throne?'王座':'',styles.includes('winmove')?'入堡胜着':legal.includes(i)?'可落子':'',i===selected?'已选':'',routeIndex>=0?'示例通道第 '+(routeIndex+1)+' 格':'',styles.includes('ring')?'封锁证据':'',styles.includes('trail')?'逃逸路径':'',styles.includes('capture')?'夹吃位置':''].filter(Boolean).join(' ');
  b.setAttribute('aria-label',description);b.title=description;
  if(b.dataset.piece!==p){b.replaceChildren();if(p!=='.'){const t=document.createElement('i');t.className='token '+p;t.setAttribute('aria-hidden','true');b.append(t);}b.dataset.piece=p;}
  b.querySelectorAll('.segment').forEach(marker=>marker.remove());
  if(routeIndex>=0){
    for(const j of [passage[routeIndex-1],passage[routeIndex+1]]){
      if(j===undefined)continue;
      const marker=document.createElement('i');marker.className='segment '+direction(i,j);
      marker.setAttribute('aria-hidden','true');b.prepend(marker);
    }
  }
 }
}
function drawLog(){
 const node=$('log');node.replaceChildren();
 if(history.length===1){const p=document.createElement('div');p.className='empty';p.textContent='首步落子后，棋谱将从这里开始。';node.append(p);}
 for(let i=1;i<history.length;i++){
  const h=history[i],r=document.createElement('button'),s=opposite(h.side);
  const agreed=h.event==='agreement';
  r.className='entry'+(cursor===i?' active':'');
  r.title=agreed?'回看双方和局协议':'回看第 '+h.ply+' 手';
  const number=document.createElement('small');number.textContent=agreed?'终':String(h.ply).padStart(2,'0');
  const piece=document.createElement('i');
  if(!agreed){piece.className='disc '+s.toLowerCase();piece.setAttribute('aria-label',labels[s]);}
  const path=document.createElement('b');path.textContent=agreed?'双方同意和局':coord(h.from)+' → '+coord(h.to);
  const tag=document.createElement('em');
  const resultTag={ring:'围城',escape:'入堡',king:'擒王',immobile:'无步',repeat:'三复',agreed:'议和'}[h.result?.reason];
  tag.textContent=[h.captures.length?'夹吃 '+h.captures.length:'',resultTag].filter(Boolean).join(' · ');
  r.append(number,piece,path,tag);r.addEventListener('click',()=>view(i));node.append(r);
 }
 const active=node.querySelector('.active');if(active)node.scrollTop=active.offsetTop-node.firstElementChild.offsetTop-40;
 $('position').textContent=history[cursor].event==='agreement'?'终局 · '+last().ply+' 手':history[cursor].ply+' / '+last().ply;$('back').disabled=cursor===0;$('forward').disabled=cursor===history.length-1;
}
function render(){
 const h=history[cursor],review=cursor!==history.length-1,legal=selected===null?[]:targets(h.board,selected),result=h.result;
 $('scenario').textContent=puzzles[start].name;$('modeTag').textContent=modes[mode];
 $('turnsub').textContent=review?'棋谱回放':result?'终局裁定':seat(h.side)+'行棋';$('ply').textContent=h.event==='agreement'?'共 '+h.ply+' 手':review&&h.ply===0?'初始局面':'第 '+(result||review?h.ply:h.ply+1)+' 手';
 $('turnpiece').className='token '+(result?.winner==='='?'draw':(result?.winner??h.side)==='A'?'A':'K');
 $('status').textContent=result?(result.winner==='='?'双方和局':sideName(result.winner)+'胜利'):sideName(h.side)+'行棋';
 let cue;
 if(result)cue=reasons[result.reason];
 else if(selected!==null)cue=coord(selected)+' · '+pieces[h.board[selected]]+'。'+(legal.length?'可走 '+legal.length+' 格，点选空心圆落子。':'此子无合法步，请选择其他棋子。');
 else if(review)cue=(h.ply?'回放至第 '+h.ply+' 手。':'回放至初始局面。')+'可用下一步查看后续记录。';
 else if(!isHuman())cue='本地陪练正在选择一步棋。';
 else if(cursor===0)cue=puzzles[start].cue;
 else cue='选中'+labels[h.side]+'棋子，再点选标记的落点。';
 if(h.captures.length && selected===null)cue+=' 夹吃 '+h.captures.map(c=>coord(c.at)+'（支点 '+coord(c.support)+'）').join('、')+'。';
 if(selected!==null&&legal.some(i=>corners.includes(i)))cue+=' 金星标出可立即获胜的角堡。';
 const proof=explanation(start,h);
 $('cue').hidden=Boolean(result&&proof&&!h.captures.length);
 $('witness').hidden=!proof;
 if(proof){$('witnessTitle').textContent=proof.title;$('witnessText').textContent=proof.text;}
 $('cue').textContent=cue;$('acount').textContent=h.board.filter(p=>p==='A').length;$('dcount').textContent=h.board.filter(p=>owner(p)==='D').length;
 $('drawbtn').disabled=mode!=='duo'||Boolean(last().result)||review;
 $('drawbtn').title=mode!=='duo'?'协议和局限同机双人，单人可三次重复和棋':'双方同意后和棋';
 drawBoard(h,legal,proof?.path??[]);drawLog();
}
function ask(title,msg,action,fn){$('confirmTitle').textContent=title;$('confirmMsg').textContent=msg;$('confirmAction').textContent=action;confirmFn=fn;$('confirm').showModal();}
for(const b of document.querySelectorAll('.close'))b.onclick=()=>b.closest('dialog').close();
$('confirmAction').onclick=()=>{$('confirm').close();confirmFn();};
for(const [id,p] of Object.entries(puzzles))$('start').add(new Option(p.name,id));
$('start').onchange=()=>{$('desc').textContent=puzzles[$('start').value].cue;};
$('setupbtn').onclick=()=>{$('start').value=start;$('opponent').value=mode;$('start').onchange();$('setup').showModal();};
$('config').onsubmit=e=>{e.preventDefault();$('setup').close();fresh($('start').value,$('opponent').value);};
$('rulesbtn').onclick=()=>$('rulebook').showModal();
$('back').onclick=()=>view(cursor-1);$('forward').onclick=()=>view(cursor+1);
$('switchbtn').onclick=()=>ask('换边重玩','回到「'+puzzles[start].name+'」起点，'+(mode==='duo'?'两位玩家交换攻守。':'改执'+labels[opposite(humanSide())]+'。')+'当前棋谱可先导出。','换边开始',()=>fresh(start,mode==='duo'?mode:mode==='soloD'?'soloA':'soloD',!swapped));
$('drawbtn').onclick=()=>ask('对手同意和局吗？',seat(last().side)+'提出和局。请将设备交给对手确认。','同意和局',()=>{
 history.push(agreement(last(),mode));cursor=history.length-1;selected=null;persist();render();
});
$('savebtn').onclick=()=>{
 const url=URL.createObjectURL(new Blob([JSON.stringify(serial(),null,2)],{type:'application/json'}));
 const a=document.createElement('a');a.href=url;a.download='corner-king-'+start+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1200);
 $('notice').textContent='已导出整局棋谱，共 '+last().ply+' 手。';
};
$('loadbtn').onclick=()=>$('file').click();
$('file').onchange=async e=>{
 const file=e.target.files[0];e.target.value='';if(!file)return;
 try{if(file.size>300000)throw Error('文件过大');const data=JSON.parse(await file.text());restore(data);persist();render();maybeAI();$('notice').textContent='已载入并逐手校验棋谱。';}
 catch(err){$('notice').textContent='载入失败：'+err.message+'。当前棋局已保留。';}
};
buildBoard();
try{const saved=localStorage.getItem(key);if(saved)restore(JSON.parse(saved));}catch{$('notice').textContent='本机棋谱无法读取，已打开标准局。';}
render();maybeAI();
