'use strict';
const E=Tide,G=Harbor,$=id=>document.getElementById(id),names=['','靛方','朱方'],directions=['横线','竖线','↘ 斜线','↗ 斜线'];
let game=G.session(),cursor=0,selected=null,target=null,axis=null,focus=1,mode='local',clock=Date.now(),timer,notice='';
function resetSelection(){selected=null;target=null;axis=null;notice=''}
function store(){try{localStorage.setItem('tidetable-muster-v1',JSON.stringify({mode,file:G.pack(game)}))}catch{}}
function go(n){if(n<0||n>game.actions.length)return;cursor=n;resetSelection();paint();aiTurn()}
function newGame(id){clearTimeout(timer);game=G.session(id);clock=Date.now();go(0);store()}
function update(m,shift){
 G.apply(game,m.from,m.to,shift,Math.max(0,Date.now()-clock));clock=Date.now();go(game.actions.length);store();
}
function aiTurn(){
 clearTimeout(timer);if(mode!=='ai'||cursor!==game.actions.length||game.results[cursor]||game.positions[cursor].turn!==2)return;
 timer=setTimeout(()=>{let m=G.choose(game);if(m)update(m,m.shift)},75);
}
function button(label,fn,cls=''){let b=document.createElement('button');b.textContent=label;b.className=cls;b.onclick=fn;return b}
function offeredMoves(s){
 if(selected===null)return [];
 const moves=E.moves(s,selected);
 return axis===null?moves:moves.filter(move=>move.axis===axis);
}
function cellAction(p){
 let s=game.positions[cursor];if(game.results[cursor]||cursor!==game.actions.length||mode==='ai'&&s.turn===2)return;
 focus=p;notice='';
 if(s.board[p]===s.turn){selected=p;target=null;axis=null}
 else if(selected!==null){let m=offeredMoves(s).find(m=>m.to===p);
  if(m){target=m;axis=m.axis}else{notice=axis===null?'该格不能落子，请选带圆环的格子。':'当前只显示'+directions[axis]+'落点。再点该方向可恢复全部落点。';target=null}}
 paint();
}
function board(s){
 const g=$('grid');g.replaceChildren();const legal=new Set(offeredMoves(s).map(m=>m.to));
 for(let p=0;p<64;p++){
  const c=E.coord(p),occupied=s.board[p],mark=p===s.mark;
  const b=button('',()=>cellAction(p),'cell'+((p%8+Math.floor(p/8))%2?' alt':''));
  if(selected===p)b.classList.add('sel');if(target?.to===p)b.classList.add('foc');
  if(selected!==null&&axis!==null&&E.lines[selected][axis].includes(p))b.classList.add('line');
  if(legal.has(p))b.classList.add('landing');
  b.dataset.pos=c;b.tabIndex=focus===p?0:-1;b.setAttribute('aria-label',c+' '+(names[occupied]||(mark?'潮标':'空格'))+(legal.has(p)?' 可落':''));
  b.innerHTML=(occupied?'<i class="piece '+(occupied===2?'coral':'')+'"></i>':mark?'<i class="buoy"></i>':'')+(p%8===0?'<small class="label rank">'+c[1]+'</small>':'')+(p>=56?'<small class="label">'+c[0]+'</small>':'');
  b.onkeydown=ev=>{let d={ArrowRight:[1,0],ArrowLeft:[-1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[ev.key];if(d){ev.preventDefault();let q=E.at(p,...d);if(q>=0){focus=q;b.tabIndex=-1;g.children[q].tabIndex=0;g.children[q].focus()}}};
  g.append(b);
 }
}
function forecast(s,move){
 const details=document.createElement('details');
 details.id='forecast';
 const title=document.createElement('summary');
 title.textContent='推演对方下一手';
 details.append(title);
 details.ontoggle=()=>{
  if(!details.open||details.children.length>1)return;
  const branches=[G.analyzeChoice(game,move,false)];
  if(s.rights[s.turn-1])branches.push(G.analyzeChoice(game,move,true));
  const cards=document.createElement('div');cards.className='forecast-cards';
  const other=names[3-s.turn];
  for(const [i,branch] of branches.entries()){
   const card=document.createElement('section'),label=document.createElement('b'),body=document.createElement('p');
   label.textContent=(i?'移标至 ':'留标于 ')+E.coord(branch.next.mark);
   if(branch.end){
    body.textContent=(branch.end.winner?names[branch.end.winner]+'胜':'和棋')+' · '+branch.end.why+'，此手即终局。';
   }else{
    const verdict=branch.wins.length?other+'有 '+branch.wins.length+' 条一手胜路':other+'无一手胜路';
    body.textContent=verdict+'（已查 '+branch.tested+' 种回应）';
   }
   card.append(label,body);
   for(const r of branch.wins){
    const witness=document.createElement('div');witness.className='witness';
    const options=r.choices.map(c=>(c.shift?'移标':'守标')+'·'+c.why);
    witness.textContent=G.moveKey(r)+'　'+options.join(' / ');card.append(witness);
   }
   cards.append(card);
  }details.append(cards);
  if(branches.length===2){
   const witnesses=new Map();
   for(const branch of branches)for(const r of branch.wins)witnesses.set(G.moveKey(r),r);
   for(const [key,r] of witnesses){
    const a=E.count(branches[0].next,r.from,r.axis),b=E.count(branches[1].next,r.from,r.axis);
    if(a===b)continue;
    const line=document.createElement('p');line.className='line-proof';
    line.textContent=key+' 相隔 '+r.n+' 格。该整线步长：留标 '+a+' 格，移标 '+b+' 格。';details.append(line);
   }
  }
 };
 return details;
}
function panel(s,end,past){
 const a=$('action');a.replaceChildren();
 $('turn').textContent=past?'回看第 '+cursor+' 手':end?(end.winner?names[end.winner]+'合局胜':'双方和棋'):names[s.turn]+'行棋';
 $('help').textContent=notice||(past?'浏览历史局面。返回末手即可继续对局。':end?end.why+'。可逐手回看本局，或重开再试。':mode==='ai'&&s.turn===2?'对手正在计算下一手。':target?'确认落点，决定是否把潮标移到出发格。':selected!==null?'选择圆环落点，或点方向查整线计数。':G.scenarios[game.id].goal+' 请选择一枚'+names[s.turn]+'棋子。');
 $('stats').innerHTML=[1,2].map(q=>'<div><b>'+names[q]+' · '+E.groups(s,q).length+' 队</b><small>移标权'+(s.rights[q-1]?'可用':'已用')+'</small></div>').join('');
 if(past){a.append(button('返回末手',()=>go(game.actions.length),'primary'));return}
 if(end){a.append(button('再开一局',()=>newGame(game.id),'primary'));return}
 if(selected===null)return;
 const chips=document.createElement('div');chips.className='chips';
 directions.forEach((d,i)=>{
  const chip=button(d+' '+E.count(s,selected,i),()=>{axis=axis===i?null:i;target=null;notice='';paint();$('action').querySelectorAll('.chips button')[i].focus({preventScroll:true})},axis===i?'active':'');
  chip.setAttribute('aria-pressed',String(axis===i));chips.append(chip);
 });a.append(chips);
 if(!target)return;
 const m=target,cap=s.board[m.to]?'（吃子）':'',p=document.createElement('p');p.className='delta';p.textContent=G.moveKey(m)+' · '+m.n+' 格'+cap;a.append(p);
 const opts=document.createElement('div');opts.className='chips';opts.append(button('落子 · 保留潮标',()=>update(m,false),'primary'));if(s.rights[s.turn-1])opts.append(button('落子 · 移标至 '+E.coord(m.from),()=>update(m,true)));a.append(opts);
 if(s.rights[s.turn-1]){
  const d=G.compare(s,m),summary=document.createElement('details');
  const info=document.createElement('summary');info.textContent='移标前后对方行棋路线 '+d.stay+' → '+d.change;
  let note=document.createElement('div');note.textContent='新增 '+(d.add.join('、')||'无')+'。消失 '+(d.loss.join('、')||'无')+'。此处仅比较几何路线，终局不再行棋。';
  summary.append(info,note);a.append(summary);
 }
 a.append(forecast(s,m));
}
function paint(){
 const focusBoard=document.activeElement?.classList.contains('cell'),s=game.positions[cursor],end=game.results[cursor],past=cursor<game.actions.length;
 $('scene').value=game.id;$('mode').value=mode;$('position').textContent=G.scenarios[game.id].name+' / '+(past?'回看':end?'终局':names[s.turn]+'执手');
 board(s);panel(s,end,past);if(focusBoard)$('grid').children[focus].focus({preventScroll:true});
 $('step').textContent=cursor+' / '+game.actions.length+' 手';$('prev').disabled=cursor===0;$('next').disabled=!past;$('undo').disabled=!game.actions.length||past;
 const h=$('history');h.replaceChildren();game.actions.forEach((m,i)=>{let li=document.createElement('li');li.append(button(String(i+1).padStart(2,'0')+'　'+names[game.positions[i].turn]+'　'+G.moveKey(m)+(m.shift?'　移标':'　守标'),()=>go(i+1),i+1===cursor?'current':''));h.append(li)});
 if(!past)h.scrollTop=h.scrollHeight;
}
for(const [id,sc] of Object.entries(G.scenarios))$('scene').add(new Option(sc.name,id));
$('scene').onchange=()=>newGame($('scene').value);$('mode').onchange=()=>{mode=$('mode').value;resetSelection();paint();store();aiTurn()};
$('restart').onclick=()=>newGame(game.id);$('undo').onclick=()=>{let n=game.actions.length-1;if(mode==='ai'&&n>0&&game.positions[n].turn===2)n--;G.truncate(game,n);clock=Date.now();go(n);store()};
$('prev').onclick=()=>go(cursor-1);$('next').onclick=()=>go(cursor+1);$('rules').onclick=()=>$('manual').showModal();$('close').onclick=()=>$('manual').close();
$('save').onclick=()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(G.pack(game),null,2)],{type:'application/json'})),a=document.createElement('a');a.href=url;a.download='潮标合队棋.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)};
$('load').onclick=()=>$('file').click();$('file').onchange=async ev=>{const f=ev.target.files[0];if(!f)return;try{if(f.size>3000000)throw Error('文件过大');let loaded=G.unpack(JSON.parse(await f.text()));game=loaded;mode='local';clock=Date.now();go(game.actions.length);store()}catch(err){notice='载入失败：'+err.message;paint()}ev.target.value=''};
try{let data=JSON.parse(localStorage.getItem('tidetable-muster-v1'));if(data){game=G.unpack(data.file);mode=data.mode==='ai'?'ai':'local';cursor=game.actions.length}}catch{}
paint();aiTurn();
