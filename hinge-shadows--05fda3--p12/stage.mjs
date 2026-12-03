import {acts,stops} from './playbill.mjs';
import {pose,collision,shadows,compare,turn} from './geometry.mjs';
const $=id=>document.getElementById(id);
const labels=["一","二","三","四"];
const angle=d=>d>0?'+'+d+'°':d+'°';
const path=(ring,fn)=>ring.map((p,i)=>(i?'L':'M')+fn(p).map(n=>n.toFixed(2)).join(',')).join('')+'Z';
const faces=(polys,fn)=>polys.map(rings=>'<path fill-rule="evenodd" d="'+rings.map(r=>path(r,fn)).join('')+'"/>').join('');
const makeButton=(label,props,fn)=>{
  const b=document.createElement('button'); b.textContent=label;
  for(const [key,val] of Object.entries(props))b.setAttribute(key,val);
  b.addEventListener('click',fn); return b;
};
const storeKey='tide-mail-play-v1';
const compact=matchMedia("(max-width:590px)");
let index=0,joint=0,notes='',selectedHint=false;
const game=acts.map(a=>({angles:[...a.start],history:[],completed:false,moves:0}));
try{
  const stored=JSON.parse(localStorage.getItem(storeKey));
  if(stored && Array.isArray(stored.games)){
    if(Number.isInteger(stored.index)&&acts[stored.index])index=stored.index;
    acts.forEach((a,i)=>{
      const s=stored.games[i];
      if(!s || !Array.isArray(s.angles) || s.angles.length!==a.start.length ||
         !s.angles.every(n=>stops.includes(n)) || collision(pose(a.panels,s.angles)))return;
      game[i].angles=s.angles;game[i].completed=s.completed===true;
      game[i].moves=Number.isSafeInteger(s.moves)&&s.moves>=0?s.moves:0;
    });
  }
}catch{}
function save(){try{localStorage.setItem(storeKey,JSON.stringify({index,games:game.map(({angles,completed,moves})=>({angles,completed,moves}))}));}catch{}}
const targets=acts.map(a=>shadows(a.panels,a.target));
function screen(current,target,score,side,act){
  const all=[...current,...target].flat(2);
  const minX=Math.min(0,...all.map(p=>p[0])),maxX=Math.max(1,...all.map(p=>p[0]));
  const width=compact.matches?234:420;
  const scale=Math.min(5.1,(width-(compact.matches?24:85))/(maxX-minX),129/Math.max(26,...all.map(p=>p[1])));
  const origin=width/2-(maxX+minX)*scale/2, ground=163;
  const project=([x,z])=>[origin+x*scale,ground-z*scale];
  const id='s'+side;
  const bars=Array.from({length:42},(_,i)=>'<path d="M'+(i*11)+' 164v'+(i%5===0?'5':'2')+'"/>').join('');
  const title=(side?'乙灯 · 侧幕':'甲灯 · 正幕');
  const rating=score.equal?'吻合 100%':'吻合 '+Math.floor(score.iou*100)+'%';
  return `<article class="screen"><div class="screen-head"><strong>${title}</strong><small class="screen-meta">${side?'LAMP B':'LAMP A'}</small></div>
  <svg viewBox="0 0 ${width} ${compact.matches?178:208}" role="img" aria-label="${act.views[side]}，${rating}"><defs>
  <radialGradient id="light${id}" cx="50%" cy="45%" r="76%"><stop stop-color="${side?'#f8daad':'#f9edca'}"/><stop offset=".85" stop-color="${side?'#e4b47c':'#e6d29e'}"/><stop offset="1" stop-color="${side?'#d6a675':'#d9c58f'}"/></radialGradient>
  <pattern id="grain${id}" width="7" height="7" patternUnits="userSpaceOnUse"><path d="M0 2h1M4 5h.7" stroke="#564e38" opacity=".18" stroke-width=".6"/></pattern>
  <mask id="edges${id}" maskUnits="userSpaceOnUse" x="0" y="0" width="${width}" height="208"><rect width="${width}" height="208" fill="white"/><g fill="black">${faces(target,project)}</g></mask></defs><path fill="url(#light${id})" d="M0 0h420v208H0z"/><path fill="url(#grain${id})" d="M0 0h420v208H0z"/>
  <g fill="none" stroke="#665e49" opacity=".30" stroke-width=".8"><path d="M12 40v-4h5m386 0h5v4M12 157v4h5m386 0h5v-4M0 163.5h420"/>${bars}</g>
  <g fill="#344541" fill-opacity=".08">${faces(target,project)}</g><g fill="#183436">${faces(current,project)}</g><g stroke="#a65e35" stroke-dasharray="4 2.5" stroke-width="3.0" mask="url(#edges${id})" fill="none" stroke-linejoin="round">${faces(target,project)}</g>
  <path d="M${origin-3} 171l3 -5 3 5z" fill="#846a4c"/></svg><div class="screen-foot"><em>${act.views[side]}</em><span>${rating}</span></div></article>`;
}
function model(frames){
  const iso=([x,y,z])=>[.88*x+.42*y,.2*x-.43*y-z];
  const polygons=frames.map(f=>f.rings);
  const all=polygons.flat(2).map(iso),xx=all.map(p=>p[0]),yy=all.map(p=>p[1]);
  const loX=Math.min(...xx),hiX=Math.max(...xx),loY=Math.min(...yy),hiY=Math.max(...yy);
  const k=Math.min(365/(hiX-loX||1),103/(hiY-loY||1));
  const transform=p=>{const [x,y]=iso(p);return [205+(x-(loX+hiX)/2)*k,69+(y-(loY+hiY)/2)*k];};
  const colors=['#e3c790','#e1a673','#b1c3ad','#dbbfa9','#e3c98a'];
  const drawn=frames.map((f,i)=>({i,depth:(f.start[0]+f.end[0])*.42-(f.start[1]+f.end[1])*.88}))
    .sort((a,b)=>a.depth-b.depth).map(({i})=>'<g fill="'+colors[i]+'" stroke="#193737" stroke-width="1.25" stroke-linejoin="round">'+faces([polygons[i]],transform)+'</g>').join('');
  const folds=frames.slice(1).map((f,i)=>{
    const [x,y]=transform([...f.start,0]),active=i===joint;
    return `<g stroke="${active?'#f5bb6e':'#bcc9b5'}" fill="none"><path d="M${x} ${y}v13"/></g><circle cx="${x}" cy="${y+19}" r="7.5" fill="${active?'#ecc481':'#244448'}" stroke="#b7b699"/><text x="${x}" y="${y+22}" text-anchor="middle" font-size="8" fill="${active?'#173335':'#f8e7c6'}">${i+1}</text>`;
  }).join('');
  return `<svg viewBox="0 0 410 153" role="img" aria-label="轴测折屏，当前选择折线${joint+1}"><defs><pattern id="grid" width="28" height="13" patternUnits="userSpaceOnUse"><path d="M-14 0l28 13 28-13M0-6.5l28 13L14 13" fill="none" stroke="#7f9c86" opacity=".22" stroke-width=".6"/></pattern></defs><path d="M5 91l128-65h142l127 65-128 54H137z" fill="url(#grid)"/>${drawn}${folds}</svg>`;
}
function switchAct(i){index=i;joint=0;notes='';selectedHint=false;save();render();}
function setAngle(value){
  const s=game[index],a=acts[index]; if(value===s.angles[joint])return;
  const {hit,next}=turn(a.panels,s.angles,joint,value);
  if(hit){notes='这次转动会让「'+a.panels[hit[0]].name+'」碰到「'+a.panels[hit[1]].name+'」。先挪开另一折。';render();return;}
  s.history.push([...s.angles]);s.angles=next;s.moves++;
  notes='';selectedHint=false;save();render();
}
function restart(){const s=game[index];s.angles=[...acts[index].start];s.history=[];s.moves=0;joint=0;notes='已回到本场开头。';selectedHint=false;save();render();}
function render(){
  const a=acts[index],s=game[index],frames=pose(a.panels,s.angles);
  const actual=shadows(a.panels,s.angles),goal=targets[index];
  const scores=actual.map((p,i)=>compare(p.ink,goal[i].ink)),won=scores.every(v=>v.equal);
  if(won && !s.completed){s.completed=true;save();}
  $('acts').replaceChildren(...acts.map((item,i)=>makeButton((game[i].completed?'✓ ':'')+['启航','过潮','归信'][i],{'aria-current':i===index},()=>switchAct(i))));
  $('actno').textContent='第'+labels[index]+'场';$('acttitle').textContent=a.title;$('story').textContent=a.line;
  $('screens').innerHTML=actual.map((p,i)=>screen(p.polygons,goal[i].polygons,scores[i],i,a)).join('');
  $('model').innerHTML=model(frames);
  $('moves').textContent=s.moves+' 次折动';
  $('joints').replaceChildren(...s.angles.map((d,i)=>makeButton('折 '+(i+1)+' · '+angle(d),{'aria-pressed':i===joint},()=>{joint=i;selectedHint=false;notes='';render();$('joints').children[i].focus({preventScroll:true});})));
  $('angles').replaceChildren(...stops.map(d=>makeButton(angle(d),{'aria-pressed':d===s.angles[joint]},()=>{setAngle(d);$('angles').children[stops.indexOf(d)].focus({preventScroll:true});})));
  $('hintline').textContent=selectedHint?'剧本提示：折 '+(joint+1)+' 可调到 '+angle(a.target[joint])+'。':'折 '+(joint+1)+' 连接「'+a.panels[joint].name+'」与「'+a.panels[joint+1].name+'」。选折线，再定折角。';
  $('undo').disabled=!s.history.length;
  $('status').textContent=notes||(won?'两幕同时吻合。':'');
  $('finish').hidden=!won;
  if(won){
    $('finish').innerHTML='<h2>'+(index===2?'潮汐邮路 · 剧终':'双幕合影')+'</h2><p>'+a.after+'</p>';
    const next=makeButton(index===2?'再演第一场':'续演 · '+acts[index+1].title,{},()=>{if(index===2){switchAct(0);restart();}else switchAct(index+1); document.querySelector('.theatre').scrollIntoView({block:'start'});});
    $('finish').append(next);
  }
  $('paperlink').href='patterns/act-'+(index+1)+'.svg';$('paperlink').download='潮汐邮路-'+a.title+'.svg';
}
$('undo').addEventListener('click',()=>{const s=game[index];if(s.history.length){s.angles=s.history.pop();s.moves=Math.max(0,s.moves-1);notes='已撤回一折。';selectedHint=false;save();render();}});
$('restart').addEventListener('click',restart);
$('hint').addEventListener('click',()=>{selectedHint=!selectedHint;render();});
$('guide').addEventListener('click',()=>$('guideDialog').showModal());
render();
compact.addEventListener('change',render);
