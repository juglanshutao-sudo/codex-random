'use strict';
const {frames,load,choose}=RelayMatch;
const $=id=>document.getElementById(id);
const KEY='relay-hex.match.v1';
const colors=['','#f3a268','#9bd9bc'];
const names=['','Copper','Mint'];
const example={version:1,mode:'local',moves:[24,'swap',8,17,15,10,22,3,29,30,36,37,0,44]};
const fresh=mode=>({version:1,mode,moves:[]});
let record=fresh('solo-first'), savedNotice='';
try {const saved=localStorage.getItem(KEY);if(saved) record=load(JSON.parse(saved));}
catch {savedNotice='Saved match could not be opened. A fresh table is ready.';}
let states=frames(record), cursor=record.moves.length, focusCell=24, cpuTimer;
const format=i=>String.fromCharCode(65+i%7)+String(Math.floor(i/7)+1);
const xy=i=>[44*(i%7)+22*Math.floor(i/7),38.105*Math.floor(i/7)];
function ownerName(seat) {
  if (record.mode==='local') return 'Player '+(seat+1);
  return seat===(record.mode==='solo-first'?0:1)?'You':'Computer';
}
function tell(msg) {$('notice').textContent=msg;}
function persist() {
  try {localStorage.setItem(KEY,JSON.stringify(record));}
  catch {tell('Storage unavailable. Export the record to keep this match.');}
}
function setTable(next) {
  record=load(next);states=frames(record);cursor=record.moves.length;focusCell=24;
  $('moves').replaceChildren();
  tell('');persist();render();
}
function act(action) {
  const state=Relay.play(states.at(-1),action);
  record.moves.push(action);states.push(state);cursor=record.moves.length;
  tell('');persist();render();
}
function inspect(at) {
  cursor=Math.max(0,Math.min(record.moves.length,at));render();
}
function isLive(s) {return cursor===record.moves.length && !s.winner;}
function mayPlace(s) {return isLive(s) && ownerName(s.owners[s.turn-1])!=='Computer';}
function svg(name,attrs,parent) {
  const tag=document.createElementNS('http://www.w3.org/2000/svg',name);
  for(const [key,val] of Object.entries(attrs)) tag.setAttribute(key,String(val));
  if(parent) parent.append(tag);
  return tag;
}
function draw(s) {
  const board=$('board'),hadFocus=board.contains(document.activeElement);
  board.replaceChildren();
  const rails=[[[-10,-29],[261,-29],1],[[135,257],[406,257],1],[[-36.5,-13],[107.8,237],2],[[285.5,-13],[429.8,237],2]];
  for(const [[x1,y1],[x2,y2],color] of rails) {
    svg('line',{x1,y1,x2,y2,stroke:colors[color],'stroke-width':3.8,'stroke-linecap':'round'},board);
    for(const [cx,cy] of [[x1,y1],[x2,y2]]) svg('circle',{cx,cy,r:2.8,fill:colors[color]},board);
  }
  const coords=svg('g',{class:'coord','aria-hidden':'true'},board);
  for(let i=0;i<7;i++) {
    svg('text',{x:i*44,y:-37},coords).textContent=String.fromCharCode(65+i);
    svg('text',{x:-40+i*22,y:i*38.105},coords).textContent=i+1;
  }
  const cells=svg('g',{},board),traces=svg('g',{class:'trace','aria-hidden':'true'},board);
  const chips=svg('g',{class:'chip','aria-hidden':'true'},board);
  const canPlace=mayPlace(s);
  const last=record.moves[cursor-1];
  for(let i=0;i<49;i++) {
    const [x,y]=xy(i),color=s.board[i],active=canPlace && !color;
    const cell=svg('g',{class:'cell',role:'button','aria-label':format(i)+', '+(color?names[color]:'empty'),
      'aria-disabled':!active,tabindex:i===focusCell?0:-1,'data-i':i,'data-active':active,transform:'translate('+x+' '+y+')'},cells);
    svg('polygon',{class:'tile',points:'0,-24 21,-12 21,12 0,24 -21,12 -21,-12'},cell);
    if(!color) {svg('circle',{cx:x,cy:y,r:1.15,fill:'#78978a'},traces);continue;}
    for(const j of Relay.neighbors(7)[i]) if(j<i && s.board[j]===color) {
      const [x2,y2]=xy(j);
      svg('line',{x1:x,y1:y,x2,y2,stroke:colors[color],'stroke-width':4.4,opacity:.75},traces);
    }
    svg('circle',{cx:x,cy:y,r:15.5,fill:'#19352f',stroke:colors[color],'stroke-width':1.5},chips);
    svg('circle',{cx:x,cy:y,r:12.6,fill:colors[color]},chips);
    if(color===1) svg('circle',{cx:x,cy:y,r:3.7,fill:'none',stroke:'#563a29','stroke-width':2},chips);
    else svg('line',{x1:x-3.2,y1:y+3.2,x2:x+3.2,y2:y-3.2,stroke:'#245141','stroke-width':2.6,'stroke-linecap':'round'},chips);
    if(i===last) svg('circle',{cx:x,cy:y,r:18.5,fill:'none',stroke:'#fff6dc','stroke-width':1.4,'stroke-dasharray':'3 3'},chips);
  }
  if(s.winner) {
    const chain=svg('g',{class:'win-trace','aria-hidden':'true'},board);
    const points=s.chain.map(xy);
    const [ax,ay]=points[0], [bx,by]=points.at(-1);
    points.unshift(s.winner===1?[ax,-29]:[ax-29,ay]);
    points.push(s.winner===1?[bx,257]:[bx+29,by]);
    svg('polyline',{points:points.map(p=>p.join(',')).join(' '),fill:'none',stroke:'#fff8d9','stroke-width':3,'stroke-linejoin':'round','stroke-linecap':'round'},chain);
    for(const [cx,cy] of points.slice(1,-1)) svg('circle',{cx,cy,r:3,fill:'#fff8d9'},chain);
  }
  if(hadFocus) board.querySelector('[data-i="'+focusCell+'"]').focus({preventScroll:true});
}
function render() {
  clearTimeout(cpuTimer);
  const s=states[cursor], history=cursor!==record.moves.length;
  const owner=ownerName(s.owners[(s.winner||s.turn)-1]),color=names[s.winner||s.turn];
  $('phase').textContent=history?'Replay':s.winner?'Connected':'Live board';
  $('mode').textContent=record.mode==='local'?'Two players':'Solo match';
  $('seat1').textContent=ownerName(s.owners[0]);$('seat2').textContent=ownerName(s.owners[1]);
  $('status').textContent=history?'Turn '+cursor:s.winner?color+' wins.':owner==='You'?'Your move.':owner==='Computer'?'Computer’s move.':owner+'’s move.';
  let statement=owner+' · '+color+' · '+(s.turn===1?'Connect top to bottom.':'Connect left to right.');
  if(history) statement=cursor===0?'The opening board.':record.moves[cursor-1]==='swap'?'The second player took Copper.':format(record.moves[cursor-1])+' was played. Return to Latest to continue.';
  else if(s.winner) statement=(owner==='You'?'You connected':owner+' connected')+' the '+color+' rails in '+s.chain.length+' relays.';
  else if(s.ply===1) statement=owner==='Computer'?'The computer may take Copper or place Mint.':'Place Mint to keep sides, or take the opening Copper relay.';
  $('instruction').textContent=statement;
  $('swap').hidden=!(s.ply===1 && mayPlace(s));$('swap').onclick=()=>act('swap');
  draw(s);
  const moves=$('moves');
  // Retain existing nodes so a keyboard user can keep reviewing the move list.
  for(let index=moves.children.length;index<record.moves.length;index++){
    const action=record.moves[index], before=states[index], side=action==='swap'?1:before.turn;
    const li=document.createElement('li'),button=document.createElement('button');
    const number=document.createElement('span'),dot=document.createElement('i'),label=document.createElement('span'),by=document.createElement('em');
    number.textContent=String(index+1).padStart(2,'0');dot.style.background=colors[side];
    label.textContent=action==='swap'?'Exchange':format(action);by.textContent=ownerName(before.owners[before.turn-1]);
    button.dataset.turn=index+1;
    button.setAttribute('aria-label','Review turn '+(index+1)+', '+label.textContent);
    button.append(number,dot,label,by);button.onclick=()=>inspect(index+1);li.append(button);moves.prepend(li);
  }
  for(const button of moves.querySelectorAll('button')) {
    button.setAttribute('aria-current',String(Number(button.dataset.turn)===cursor));
  }
  $('log-count').textContent=record.moves.length+' turns';$('no-moves').hidden=record.moves.length>0;
  $('at').textContent=cursor+' / '+record.moves.length;
  $('scrub').max=record.moves.length;$('scrub').value=cursor;$('scrub').disabled=!record.moves.length;
  $('prev').disabled=cursor===0;$('next').disabled=cursor===record.moves.length;
  $('live').disabled=cursor===record.moves.length;
  if(isLive(s) && owner==='Computer') cpuTimer=setTimeout(()=>act(choose(s)),320);
}
$('board').onpointerdown=e=>{
  if(e.target.closest('.cell[data-active="false"]')) e.preventDefault();
};
$('board').onclick=e=>{
  const cell=e.target.closest('.cell');if(!cell)return;
  if(cell.dataset.active!=='true')return;
  focusCell=Number(cell.dataset.i);act(focusCell);
};
$('board').onkeydown=e=>{
  const cell=e.target.closest('.cell');if(!cell)return;
  if(e.key==='Enter'||e.key===' ') {e.preventDefault();if(cell.dataset.active==='true')act(Number(cell.dataset.i));return;}
  const delta={ArrowUp:[-1,0],ArrowDown:[1,0],ArrowLeft:[0,-1],ArrowRight:[0,1]}[e.key];
  if(!delta)return;e.preventDefault();
  const i=Number(cell.dataset.i),row=Math.max(0,Math.min(6,Math.floor(i/7)+delta[0])),col=Math.max(0,Math.min(6,i%7+delta[1]));
  cell.setAttribute('tabindex',-1);focusCell=row*7+col;
  const next=$('board').querySelector('[data-i="'+focusCell+'"]');next.setAttribute('tabindex',0);next.focus();
};
$('prev').onclick=()=>inspect(cursor-1);$('next').onclick=()=>inspect(cursor+1);
$('live').onclick=()=>inspect(record.moves.length);$('scrub').oninput=e=>inspect(Number(e.target.value));
$('rules').onclick=()=>$('help-dialog').showModal();
$('new').onclick=()=>$('new-dialog').showModal();
$('new-dialog').onclose=()=>{if($('new-dialog').returnValue==='begin')setTable(fresh(document.querySelector('[name=format]:checked').value));$('new-dialog').returnValue='';};
$('example').onclick=()=>$('replace-dialog').showModal();
$('replace-dialog').onclose=()=>{if($('replace-dialog').returnValue==='example')setTable(example);$('replace-dialog').returnValue='';};
$('open').onclick=()=>$('upload').click();
$('upload').onchange=async e=>{
  const file=e.target.files[0];e.target.value='';if(!file)return;
  try {if(file.size>10000)throw new Error('Record exceeds 10 KB.');setTable(load(JSON.parse(await file.text())));tell('Record opened.');}
  catch(err){tell('Record could not be opened. '+err.message);}
};
$('save').onclick=()=>{
  const url=URL.createObjectURL(new Blob([JSON.stringify(record,null,2)+'\n'],{type:'application/json'}));
  const link=document.createElement('a');link.href=url;link.download='relay-hex-match.json';link.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);tell('Match record exported.');
};
render();if(savedNotice)tell(savedNotice);
