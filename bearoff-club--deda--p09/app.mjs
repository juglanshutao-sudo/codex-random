import {routes,expanded,play,pips,count} from './engine.mjs'
import {EXACT_LIMIT,expectedRolls,strategy} from './strategy.mjs'
const $=id=>document.getElementById(id)
const KEY='bearoff.club.match.v1'
const sides=['Ivory','Red']
const setups=[[1,2,1,2,1,2],[0,2,2,1,3,1],[2,0,3,1,1,2]]
const copy=x=>JSON.parse(JSON.stringify(x))
const label=m=>m.from+' → '+(m.to||'off')+' ('+m.die+')'
let match,selected=null,hint='',view=0,archiveIndex=0,saveOk=true
function game(round,seed) {
  const start=setups[(round-1)%setups.length]
  return {seed,rng:seed,round,boards:[start.slice(),start.slice()],turn:(round-1)%2,remaining:[],rolled:[],history:[],winner:null}
}
function rand(g){g.rng=(Math.imul(g.rng,1664525)+1013904223)>>>0;return Math.floor(g.rng/4294967296*6)+1}
function snapshot(g,description) {g.history.push({boards:copy(g.boards),rolled:g.rolled.slice(),side:g.turn,description})}
function roll(g) {g.rolled=[rand(g),rand(g)];g.remaining=expanded(g.rolled);snapshot(g,sides[g.turn]+' rolled '+g.rolled.join(' · '))}
function initial(round,seed){const g=game(round,seed);snapshot(g,'Opening position');if(g.turn===0) roll(g);return g}
function validate(m){
  function board(b){return Array.isArray(b)&&b.length===6&&b.every(n=>Number.isInteger(n)&&n>=0)&&count(b)<=15}
  function dice(d){return Array.isArray(d)&&d.length<=4&&d.every(n=>Number.isInteger(n)&&n>=1&&n<=6)}
  function good(g) {
    if(!g || !Array.isArray(g.boards) || g.boards.length!==2 || !g.boards.every(board)
      || !dice(g.rolled) || ![0,2].includes(g.rolled.length) || !dice(g.remaining)
      || ![0,1].includes(g.turn) || ![null,0,1].includes(g.winner)
      || !Number.isInteger(g.round) || !Number.isInteger(g.seed) || !Number.isInteger(g.rng)
      || !Array.isArray(g.history) || !g.history.length) return false
    const validHistory=g.history.every(e=>e && Array.isArray(e.boards) && e.boards.length===2
      && e.boards.every(board) && dice(e.rolled) && [0,1].includes(e.side) && typeof e.description==='string')
    if(!validHistory) return false
    const last=g.history.at(-1)
    if(JSON.stringify(last.boards)!==JSON.stringify(g.boards) || String(last.rolled)!==String(g.rolled)) return false
    for(let side=0;side<2;side++) if((count(g.boards[side])===0)!==(g.winner===side)) return false
    if(g.winner!==null) return g.turn===g.winner && g.remaining.length===0
    if(!g.remaining.length) return true
    if(g.turn!==0 || last.side!==0 || g.rolled.length!==2) return false
    const available=expanded(g.rolled)
    for(const die of g.remaining){
      const idx=available.indexOf(die)
      if(idx<0) return false
      available.splice(idx,1)
    }
    return true
  }
  if(m?.v!==1 || !Array.isArray(m.archive) || !good(m.g)
    || !Array.isArray(m.score) || m.score.length!==2 || m.g.round!==m.archive.length+1) return false
  const wins=[0,0]
  for(const [i,g] of m.archive.entries()){
    if(!good(g) || g.round!==i+1 || g.winner===null) return false
    wins[g.winner]++
  }
  if(m.g.winner!==null) wins[m.g.winner]++
  return wins.every((n,i)=>n===m.score[i])
}
let recovered=false
try {const raw=localStorage.getItem(KEY);if(raw){const obj=JSON.parse(raw);if(validate(obj))match=obj;else recovered=true}}catch{recovered=true}
if(!match)match={v:1,g:initial(1,901),score:[0,0],archive:[]}
function save(){try{localStorage.setItem(KEY,JSON.stringify(match));saveOk=true}catch{saveOk=false}}
function choices(g){const paths=routes(g.boards[g.turn],g.remaining);return [...new Map(paths.filter(p=>p.length).map(p=>[p[0].from+'-'+p[0].die,p[0]])).values()]}
function step(g,m) {
  const side=g.turn
  g.boards[side]=play(g.boards[side],m);g.remaining.splice(g.remaining.indexOf(m.die),1)
  snapshot(g,sides[side]+' · '+label(m))
  if(!count(g.boards[side])) {g.winner=side;match.score[side]++;g.remaining=[];snapshot(g,sides[side]+' won the game')}
  else if(!g.remaining.length)g.turn=1-side
}
function cpu(g) {
  roll(g)
  for(const m of strategy(g.boards[1],g.remaining))step(g,m)
}
function dieFace(n){
  const dots=[[],[4],[0,8],[0,4,8],[0,2,6,8],[0,2,4,6,8],[0,2,3,5,6,8]][n]
  return '<span class="die" role="img" aria-label="Die '+n+'">'+Array.from({length:9},(_,i)=>'<i class="'+(dots.includes(i)?'on':'')+'"></i>').join('')+'</span>'
}
function point(n,b,side,available){
  const total=b[n-1],legal=available.some(m=>m.from===n)
  return '<button '+(legal?'data-from="'+n+'"':'disabled')+' aria-label="'+sides[side]+' point '+n+', '+total+' checkers" class="point '+(legal?'legal ':'')+(side===0&&selected===n?'selected':'')+'">'+('<i class="checker"></i>'.repeat(Math.min(3,total)))+(total>3?'<b class="qty">×'+total+'</b>':'')+'</button>'
}
function boardHTML(boards,dice,available=[],word='LAST ROLL'){
  const nums=[1,2,3,4,5,6],caps=(arr)=>'<div class="cap">'+arr.map(n=>'<span>'+n+'</span>').join('')+'</div>'
  return caps(nums)+'<div class="row top">'+nums.map(n=>point(n,boards[1],1,[])).join('')+'</div><div class="centerline"><small>BEAROFF CLUB</small><div class="dice">'+dice.map(dieFace).join('')+'</div><small>'+word+'</small></div><div class="row bottom">'+nums.map(n=>point(n,boards[0],0,available)).join('')+'</div>'+caps(nums.slice().reverse())
}
function render() {
  const g=match.g,win=g.winner!==null,active=!win&&g.turn===0&&g.remaining.length>0
  const moves=active?choices(g):[]
  $('board').innerHTML=boardHTML(g.boards,g.rolled,moves,active?'YOUR ROLL':'LAST ROLL')
  for(const [id,side] of [['myStats',0],['aiStats',1]])$(id).textContent=(15-count(g.boards[side]))+'/15 OFF  ·  '+pips(g.boards[side])+' PIPS'
  $('score').innerHTML='<em>IVORY</em><strong>'+match.score.join(' : ')+'</strong><em>RED</em>'
  $('round').textContent='GAME '+String(g.round).padStart(2,'0')+'  /  '+(win?'FINAL':g.turn?'OPPONENT':'YOUR TURN')
  $('phase').textContent=win?(g.winner?'Red wins.':'You win!'):active?'Play your roll.':g.turn?'Red to play.':'Roll the dice.'
  $('instruction').textContent=win?'First to bear off all fifteen. Start the next game to continue the match.':active?(selected?'Choose a destination for point '+selected+'.':'Select an ivory point, then its destination.')+' Dice left: '+g.remaining.join(' · ')+'.':g.turn?'The club opponent will roll and choose its route.':'Roll two dice to begin your next turn.'
  $('options').replaceChildren()
  for(const m of moves.filter(m=>m.from===selected)){
    const btn=document.createElement('button');btn.textContent=label(m);btn.onclick=()=>{step(g,m);selected=null;hint='';save();render()};$('options').append(btn)
  }
  $('action').classList.toggle('hidden',Boolean(active))
  $('action').textContent=win?'Next game →':g.turn?'Play opponent turn →':'Roll dice →'
  $('hint').classList.toggle('hidden',!active);$('advice').textContent=hint
  $('journal').replaceChildren()
  for(const e of g.history.slice(-3).reverse()){const div=document.createElement('div');div.textContent=e.description;$('journal').append(div)}
  $('storage').textContent=!saveOk?'Browser storage unavailable. Keep this tab open to retain the match.':recovered?'An unreadable save was replaced with a fresh match.':'Saved on this device · Table seed '+g.seed
}
$('board').onclick=e=>{const btn=e.target.closest('[data-from]');if(btn){selected=Number(btn.dataset.from);render();$('options').querySelector('button')?.focus({preventScroll:true})}}
$('action').onclick=()=>{const g=match.g;if(g.winner!==null){match.archive.push(g);match.g=initial(g.round+1,(g.rng+1)>>>0)}else if(g.turn)cpu(g);else roll(g);selected=null;hint='';save();render()}
$('hint').onclick=()=>{
  const g=match.g,board=g.boards[0],path=strategy(board,g.remaining)
  const explanation=count(board)<=EXACT_LIMIT?
    'Exact finish: '+expectedRolls(path.reduce(play,board)).toFixed(2)+' expected further rolls after this route.':
    'Balances distance, pieces left and gaps.'
  hint='Suggested route: '+path.map(label).join(' / ')+'. '+explanation
  render()
}
$('close').onclick=()=>$('modal').close()
$('rules').onclick=()=>{$('inside').innerHTML='<small>CLUB RULEBOOK</small><h2>The bear-off race</h2><p>Each side has six numbered home points and fifteen checkers. Six have already borne off in these positions. You play ivory. Be the first to remove the rest.</p><p>Each die moves one checker toward zero. An exact roll takes a checker off. An oversized roll can only take a checker off the highest occupied point.</p><p>Use as many dice as possible. If only one die can be played and either works, use the higher die. Doubles give four moves. The highlighted points start legal routes.</p><p>Each win earns one match point. The starting player alternates. In the opening ivory turn the dice are already rolled. Each red turn runs when you press Play opponent turn.</p>';$('modal').showModal()}
function replay(){
  const games=[...match.archive,match.g],g=games[archiveIndex],e=g.history[view]
  $('inside').innerHTML='<small>MATCH ARCHIVE</small><h2>Position replay</h2><label>Game <select id="gameChoice">'+games.map((g,i)=>'<option value="'+i+'" '+(i===archiveIndex?'selected':'')+'>'+g.round+'</option>').join('')+'</select></label><p id="caption"></p><div class="felt replayBoard">'+boardHTML(e.boards,e.rolled,[],'REPLAY')+'</div><p><button id="prev">← Previous</button> <span id="pager"></span> <button id="next">Next →</button></p>'
  $('caption').textContent=e.description;$('pager').textContent=(view+1)+' / '+g.history.length
  $('prev').disabled=view===0;$('next').disabled=view===g.history.length-1
  function turnPage(delta){
    view+=delta;replay()
    const forward=$('next'),back=$('prev')
    const preferred=delta>0?forward:back
    ;(preferred.disabled?(delta>0?back:forward):preferred).focus()
  }
  $('prev').onclick=()=>turnPage(-1);$('next').onclick=()=>turnPage(1)
  $('gameChoice').onchange=e=>{archiveIndex=Number(e.target.value);view=0;replay();$('gameChoice').focus()}
}
$('replay').onclick=()=>{archiveIndex=match.archive.length;view=0;replay();$('modal').showModal()}
save();render()
