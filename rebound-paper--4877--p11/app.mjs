import {DIRS,start,play,rebuild,xy,legal,pointName} from './engine.mjs';
import {setup,computer} from './strategy.mjs';
import {teams as names,effect,effectNames,describe} from './commentary.mjs';
import {compareMoves} from './tactics.mjs';
const $=id=>document.getElementById(id);
const C=['#9ad2ff','#ffaa71'];
const openings={midfield:'中场接力',finish:'门前残局',kickoff:'中圈开球'};
const storageKey='paper-soccer-p11-v1';
let game,frames,index,timer,notice='';
function fresh(kind='midfield',seed=208,mode='ai') {
  return {version:1,kind,seed,mode,dirs:setup(kind,seed)};
}
function restore() {
  try {
    const raw=localStorage.getItem(storageKey);
    if(!raw||raw.length>2200)return null;
    const g=JSON.parse(raw);
    if(g.version!==1||!Object.hasOwn(openings,g.kind)||!['local','ai'].includes(g.mode)||!Number.isInteger(g.seed)||g.seed<0||g.seed>4294967295||!Array.isArray(g.dirs)||g.dirs.length>400)return null;
    const pre=setup(g.kind,g.seed);
    if(!pre.every((d,i)=>g.dirs[i]===d))return null;
    rebuild(g.dirs);return g;
  } catch {return null;}
}
function save(){try{localStorage.setItem(storageKey,JSON.stringify(game));}catch{/* In-memory play remains available. */}}
function mount(g) {
  game=g;frames=[start()];
  for(const d of g.dirs)frames.push(play(frames.at(-1),d));
  index=g.dirs.length;notice='';save();render();schedule();
}
const pos=p=>{const [x,y]=xy(p);return [90+48*x,26+48*y];};
function renderField(s,options,canMove) {
  const [bx,by]=pos(s.p);
  let drawing='<defs><pattern id="grain" width="7" height="7" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r=".7" fill="#f2f4d9" opacity=".12"/></pattern><pattern id="mesh" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><path d="M0 0V6" stroke="#e0edcd" opacity=".35" stroke-width="1.1"/></pattern></defs><rect width="660" height="435" fill="url(#grain)"/>';
  for(let x=0;x<10;x+=2)drawing+='<rect x="'+(90+x*48)+'" y="26" width="48" height="384" fill="#c4df9a" opacity=".032"/>';
  drawing+='<g fill="url(#mesh)" stroke="#cddec5" stroke-width="2"><path d="M90 170H42V266H90" /><path d="M570 170H618V266H570"/></g>';
  drawing+='<g stroke="#d3e1b5" opacity=".38" fill="none"><path d="M330 26V410"/><circle cx="330" cy="218" r="58"/><path d="M90 122h69v192H90m480-192h-69v192h69"/></g>';
  for(let x=0;x<=10;x++)drawing+='<path d="M'+(90+48*x)+' 26v384" stroke="#d6e1c0" stroke-width="1" opacity=".15"/>';
  for(let y=0;y<=8;y++)drawing+='<path d="M90 '+(26+48*y)+'h480" stroke="#d6e1c0" stroke-width="1" opacity=".15"/>';
  drawing+='<g fill="none" stroke="#e0e8cf" stroke-width="2.5"><path d="M90 170V26H570V170 M90 266v144H570V266"/></g>';
  for(let y=0;y<=8;y++)for(let x=0;x<=10;x++)drawing+='<circle cx="'+(90+x*48)+'" cy="'+(26+y*48)+'" r="1.9" fill="#d9e7b9" opacity=".53"/>';
  drawing+='<g font-family="monospace" font-size="11" fill="#c4d9bf" text-anchor="middle">';
  for(let x=0;x<=10;x++)drawing+='<text x="'+(90+x*48)+'" y="16">'+String.fromCharCode(65+x)+'</text>';
  for(let y=0;y<=8;y++)drawing+='<text x="75" y="'+(30+y*48)+'">'+(y+1)+'</text>';
  drawing+='</g><g font-family="sans-serif" font-weight="700" font-size="13" letter-spacing="1.5" text-anchor="middle"><text transform="translate(27 218) rotate(-90)" fill="#ffc59d">西门 · WEST</text><text transform="translate(636 218) rotate(90)" fill="#b6ddff">东门 · EAST</text></g>';
  for(let i=1;i<=index;i++){
    const a=frames[i-1],b=frames[i],[x,y]=pos(a.p),[q,r]=pos(b.p);
    drawing+='<path d="M'+x+' '+y+'L'+q+' '+r+'" fill="none" stroke="'+C[a.turn]+'" stroke-linecap="round" stroke-width="'+(i===index?5:3.8)+'"/>';
  }
  for(let i=0;i<=index;i++){const [x,y]=pos(frames[i].p);drawing+='<circle cx="'+x+'" cy="'+y+'" r="3.1" fill="#ebedcc"/>';}
  if(canMove)for(const m of options){
    const [x,y]=pos(m.to), marker=effectNames[m.effect];
    drawing+='<path d="M'+bx+' '+by+'L'+x+' '+y+'" stroke="#f7f6c8" opacity=".4" stroke-dasharray="2 6" pointer-events="none"/><g class="target" data-effect="'+m.effect+'" role="button" tabindex="0" aria-label="'+DIRS[m.d][4]+'，'+pointName(m.to)+'，'+marker+'" data-d="'+m.d+'"><circle class="hit" cx="'+x+'" cy="'+y+'" r="19" fill="transparent"/>';
    if(m.effect==='goal')drawing+='<path class="marker" transform="translate('+x+' '+y+')" d="m0-10 3 6 7 1-5 5 1 7-6-3-6 3 1-7-5-5 7-1z" fill="#ffdf73" stroke="#173c30" stroke-width="1.5"/>';
    else if(m.effect==='own'||m.effect==='stuck')drawing+='<path class="marker" transform="translate('+x+' '+y+')" d="m-5-8 5 5 5-5 3 3-5 5 5 5-3 3-5-5-5 5-3-3 5-5-5-5z" fill="#ffaf93" stroke="#173c30" stroke-width="1.2"/>';
    else if(m.effect==='bounce')drawing+='<rect class="marker" x="'+(x-5)+'" y="'+(y-5)+'" width="10" height="10" transform="rotate(45 '+x+' '+y+')" fill="#254939" stroke="#f1f5d4" stroke-width="2.3"/>';
    else drawing+='<circle class="marker" cx="'+x+'" cy="'+y+'" r="6" fill="#254939" stroke="#f1f5d4" stroke-width="2.3"/>';
    drawing+='</g>';
  }
  drawing+='<g pointer-events="none" transform="translate('+bx+' '+by+')"><circle r="16" fill="none" stroke="#ffdf73" opacity=".55"/><circle r="11" fill="#ffdf73" stroke="#203e2c" stroke-width="2"/><path d="m0-5 5 3-2 6h-6l-2-6z" fill="#4b4b2b"/><path d="M0-5v-5m5 8 5-1m-7 7 3 5m-9-5-3 5m1-11-5-1" stroke="#4b4b2b" stroke-width="1.5"/></g>';
  $('pitch').innerHTML=drawing;
}
function render(){
  const s=frames[index],live=index===game.dirs.length;
  const canMove=live&&!s.result&&(s.turn===0||game.mode==='local');
  $('match-seed').textContent='#'+String(game.seed).padStart(4,'0');
  $('opening').textContent=openings[game.kind]+' / '+pointName(s.p);
  $('field-state').textContent=!live?'棋谱回放':s.result?'全场结束':'比赛进行中';
  $('mode-label').textContent=game.mode==='ai'?'人机对局 · 你执蓝队':'同屏双人 · 轮流出球';
  const side=s.result?s.result.winner:s.turn;
  $('shirt').className=side===1?'orange':'';
  $('turn').textContent=s.result?names[side]+'获胜':!live?names[side]+'待出球':canMove?names[side]+'出球':'电脑出球';
  const last=index>0?describe(frames[index-1],s):'中圈 F5 开球，蓝队先行。';
  const rebound=index>0&&!s.result&&frames[index-1].turn===s.turn;
  let msg=!live?'第 '+index+' 笔 · '+last:s.result?last:!canMove?'橙队正在选择线路。':rebound?'触及旧点，继续出球。':'选一枚标记，延伸球路。';
  if(live&&canMove)msg+=' 攻'+(side===0?'右侧东门。':'左侧西门。');
  $('status').textContent=notice||msg;
  const options=legal(s).map(m=>({...m,effect:effect(s,play(s,m.d))}));
  document.querySelectorAll('#pad button').forEach(b=>{
    const d=Number(b.dataset.d), choice=options.find(m=>m.d===d);
    const label=choice?effectNames[choice.effect]:'封闭';
    b.disabled=!canMove||!choice;
    b.dataset.effect=choice?.effect||'closed';
    b.querySelector('small').textContent=canMove&&choice?label:'';
    b.setAttribute('aria-label',DIRS[d][4]+'（'+DIRS[d][3]+'），'+label);
  });
  $('scrub').max=game.dirs.length;$('scrub').value=index;$('scrub').disabled=!game.dirs.length;
  $('prev').disabled=index===0;$('next').disabled=live;$('rejoin').disabled=live;
  $('count').textContent=index+' / '+game.dirs.length+' 步';
  $('analyze').disabled=Boolean(s.result);
  renderField(s,options,canMove);
}
function schedule(){
  clearTimeout(timer);
  const s=frames.at(-1);
  if(index!==game.dirs.length||s.result||s.turn!==1||game.mode!=='ai'||document.querySelector('dialog[open]'))return;
  timer=setTimeout(()=>append(computer(s,game.seed).d),430);
}
function append(d){
  const s=play(frames.at(-1),d);game.dirs.push(d);frames.push(s);index=game.dirs.length;notice='';
  save();render();schedule();
}
function attempt(d){
  const s=frames[index];
  if(index!==game.dirs.length||s.result||(game.mode==='ai'&&s.turn===1))return;
  if(!legal(s).some(m=>m.d===d)){notice='该方向无法出球，请选择亮起的方向。';render();return;}
  append(d);
}
function seek(n){index=Math.max(0,Math.min(game.dirs.length,n));notice='';render();schedule();}
const pad=$('pad');
for(let i=0;i<9;i++){
  if(i===4){const ball=document.createElement('span');ball.textContent='●';ball.setAttribute('aria-hidden','true');pad.append(ball);continue;}
  const d=i<4?i:i-1,b=document.createElement('button');b.dataset.d=d;b.innerHTML='<i>'+DIRS[d][2]+'</i><small></small>';b.title=DIRS[d][4]+' ('+DIRS[d][3]+')';b.setAttribute('aria-label',b.title);pad.append(b);
}
for(const element of [pad,$('pitch')])element.addEventListener('click',e=>{const t=e.target.closest('[data-d]');if(t)attempt(Number(t.dataset.d));});
$('scrub').oninput=e=>seek(Number(e.target.value));$('prev').onclick=()=>seek(index-1);$('next').onclick=()=>seek(index+1);$('rejoin').onclick=()=>seek(game.dirs.length);
function openAnalysis(){
  clearTimeout(timer);
  const base=frames[index], {moves}=compareMoves(base);
  if(!moves.length)return;
  const recorded=game.dirs[index];
  $('analysis-location').textContent='第 '+index+' 笔后 · '+pointName(base.p)+' · '+names[base.turn]+'出球';
  const list=$('candidates');
  list.replaceChildren();
  function display(choice){
    for(const button of list.children)button.setAttribute('aria-pressed',String(Number(button.dataset.d)===choice.d));
    $('line-heading').textContent=DIRS[choice.d][4]+' · 后续走法示例';
    const steps=$('line-steps');steps.replaceChildren();
    let current=base;
    for(const d of choice.line){
      const next=play(current,d), item=document.createElement('li');
      const arrow=document.createElement('b');
      arrow.textContent=DIRS[d][2]+' '+DIRS[d][4];
      const text=document.createElement('span');
      text.textContent=describe(current,next);
      item.append(arrow,text);steps.append(item);current=next;
    }
  }
  for(const choice of moves){
    const button=document.createElement('button');button.type='button';button.dataset.d=choice.d;
    const move=document.createElement('b'), verdict=document.createElement('span');
    move.textContent=DIRS[choice.d][2]+' '+DIRS[choice.d][4]+(recorded===choice.d?' · 实战':'');
    verdict.textContent=choice.value>0?names[base.turn]+'可锁胜':choice.value<0?names[1-base.turn]+'可锁胜':'三笔未定';
    button.append(move,verdict);button.onclick=()=>display(choice);list.append(button);
  }
  display(moves.find(choice=>choice.d===recorded)||moves[0]);
  $('tactics').showModal();
}
$('analyze').onclick=openAnalysis;
$('close-tactics').onclick=()=>$('tactics').close();
$('tactics').onclose=schedule;
$('help').onclick=()=>{clearTimeout(timer);$('rules').showModal();};
$('new').onclick=()=>{clearTimeout(timer);$('mode').value=game.mode;$('kind').value=game.kind;$('seed').value=game.seed;$('setup').showModal();};
$('rules').onclose=schedule;$('setup').onclose=schedule;$('cancel').onclick=()=>$('setup').close();
$('settings').onsubmit=e=>{e.preventDefault();const seed=Number($('seed').value);$('setup').close();mount(fresh($('kind').value,seed,$('mode').value));};
document.addEventListener('keydown',e=>{
  if(document.querySelector('dialog[open]')||e.metaKey||e.ctrlKey||e.altKey||e.repeat||e.target.matches('input,select,textarea')) return;
  const t=e.target.closest('#pitch [data-d]');
  if(t&&['Enter',' '].includes(e.key)){e.preventDefault();attempt(Number(t.dataset.d));return;}
  const map={ArrowUp:1,ArrowLeft:3,ArrowRight:4,ArrowDown:6,Numpad7:0,Numpad8:1,Numpad9:2,Numpad4:3,Numpad6:4,Numpad1:5,Numpad2:6,Numpad3:7};
  let d=map[e.code]??DIRS.findIndex(v=>v[3]===e.key.toUpperCase());if(d<0)return;e.preventDefault();attempt(d);
});
mount(restore()||fresh());
