import {locateDrops,atEvent,tryCorrection} from './rehearsal.mjs';
import {COURSES,HAND,LABELS,geometry,home,active,act,setup,replay,tactic,count} from './engine.mjs';
const $=id=>document.getElementById(id),mode=$('mode'),mat=$('mat'),manual=$('manual');
const fmt=t=>`${String(Math.floor(t/60000)).padStart(2,'0')}:${String(Math.floor(t/1000)%60).padStart(2,'0')}.${String(Math.floor(t)%1000).padStart(3,'0')}`;
const key=(m,h)=>'cupyard.v1.'+m+'.'+h;
function read(m,h){
  try{
    const r=JSON.parse(localStorage.getItem(key(m,h)));
    if(r?.mode===m&&r.lead===h&&Array.isArray(r.events)&&Number.isFinite(replay(r).finish))return r;
  }catch{}
  return null;
}
let state=setup(),selected=state.lead,qty=1,view=active(state),record,last,origin=0,play=null,drill=null,saveWarning=false;
const clock=()=>Math.max(0,Math.floor(performance.now()-origin));
function prepare(m=mode.value,h=state.lead){
  state=setup(m,h);selected=h;view=active(state);qty=1;origin=0;play=null;drill=null;saveWarning=false;
  record={mode:m,lead:h,events:[]};last=read(m,h);mode.value=m;render();
}
function push(e){
  if(play)return;
  if(drill){
    if(drill.done||!['touch','recover'].includes(e.type))return;
    const event={...e,t:drill.offset+clock()};
    drill.done=tryCorrection(state,event,drill.mark);
    if(drill.done)drill.elapsed=clock();
    if(drill.done)state.message=HAND[drill.mark.event.hand]+'已在稳定位置放杯，原回放保留。';
    render();return;
  }
  if(e.type==='start'&&state.phase==='ready')origin=performance.now();
  if(state.phase==='ready'&&e.type!=='start')return;
  if(state.phase==='done')return;
  const event={...e,t:e.type==='start'?0:Math.max(state.last,clock())},before=active(state),phase=state.phase;
  record.events.push(event);act(state,event);
  if(active(state)!==before||phase!==state.phase)view=active(state);
  if(state.phase==='done'){
    record.previous=last?.events.at(-1)?.t??null;
    try{localStorage.setItem(key(state.mode,state.lead),JSON.stringify(record));}catch{saveWarning=true;}
    last=record;
  }
  render();
}
function move(station,slot,off=false){
  if(!['up','down'].includes(state.phase)||play)return;
  view=station;push({type:'touch',hand:selected,station,slot,qty,off});
}
function selectHand(h){if(!play){selected=h;render();}}
function selectQty(n){if(!play){qty=n;render();}}
function choose(i){view=Math.max(0,Math.min(i,state.piles.length-1));render();}
function trigger(){if(play||drill)return;if(state.phase==='ready')push({type:'start'});else if(state.phase==='stop')push({type:'stop'});else if(state.phase==='done')prepare();}
function setSelected(container,attr,val){for(const b of $(container).querySelectorAll('button')){const on=b.dataset[attr]===String(val);b.classList.toggle('selected',on);b.setAttribute('aria-pressed',String(on));}}
function nextText(){
  if(drill?.done)return '可以再试另一种放杯方式，也可回到原回放。';
  if(play)return '按录下的时刻还原左右手触点。下方可暂停或定位掉杯。';
  const n=tactic(state);
  if(!n)return '查看赛段记录，或重新摆桌挑战上次成绩。';
  if(n.type==='start')return `松开起跑键后，用${HAND[state.lead]}在 ${active(state)+1} 号站按 ${home(state.piles[active(state)].length)+1}，抓第一组杯。`;
  if(n.type==='stop')return '所有杯都已收齐。现在可以停表。';
  if(n.type==='recover')return '点回收键或按 R，将垫外的杯找回原手。';
  const p=state.piles[n.station],verb=state.phase==='up'?(state.hands[n.hand]?(p[n.slot]>1?'退回整组，重新分杯':'放 1 只'):'抓 '+n.qty+' 只'):(n.slot===home(p.length)?'套回手中整组':'收起杯子');
  return `可用${HAND[n.hand]}在 ${n.station+1} 号站 · ${n.slot+1} 位${verb}。`;
}
const wire='<svg class="wire" aria-hidden="true" viewBox="0 0 80 72" preserveAspectRatio="none"><path d="M18 9 Q39 3 62 9 L74 64 Q43 75 6 64 Z M18 9 Q38 15 62 9"/></svg>';
function stationMarkup(p,station){
  const n=p.length,cols=n===3?2:3;
  const slots=geometry(n).map(([x,y],slot)=>{
    const v=p[slot],isHome=slot===home(n),name=station+1+'号站 '+(slot+1)+'号位 '+(v?v+'只杯':'空位')+(isHome?' 收杯位':'');
    const layers=Array.from({length:v},(_,i)=>`<img draggable="false" alt="" src="assets/cup.png" style="--layer:${i}">`).join('');
    const marks=Object.entries(state.trace).filter(([,pos])=>pos?.station===station&&pos.slot===slot).map(([hand])=>`<span class="hand-dot ${hand}">${hand}</span>`).join('');
    return `<button type="button" class="slot ${v?'filled':''}" aria-label="${name}" data-station="${station}" data-slot="${slot}" style="--x:${x+y/2-(cols-1)/2};--y:${y}"><i class="silhouette"></i>${wire}${layers}<span class="key">${slot+1}${isHome?'·收':''}</span>${v>1?`<span class="quantity">×${v}</span>`:''}${marks}</button>`;
  }).join('');
  return `<div class="station ${station===view?'chosen':''} ${station===active(state)?'active':''}"><label><b>0${station+1}</b><span>${n} 杯<span class="substation"> / STACK</span></span></label><div class="field">${slots}</div></div>`;
}
function render(){
  const focus=document.activeElement?.closest?.('[data-slot],[data-hand],[data-tab]'),attrs=focus?Object.entries(focus.dataset):[];
  const timer=['ready','done'].includes(state.phase),inPlay=!!play,reviewing=inPlay||!!drill,phase={ready:'就位',up:'搭叠',down:'收叠',stop:'待停表',done:'完成'}[state.phase];
  $('clock-label').textContent=play?'回放计时':drill?'复练计时':'赛道计时';
  const prev=state.phase==='done'?record.previous:last?.events.at(-1)?.t;
  $('previous').textContent=drill?'原失误　'+fmt(drill.mark.event.t):'同赛道上次　'+(Number.isFinite(prev)?fmt(prev):'—');
  $('matstatus').textContent=(play?'回放 · ':drill?'复练 · ':'')+phase+(timer?'':' · '+(active(state)+1)+' 号站');
  $('direction').textContent=(state.lead==='L'?'左手领 →':'← 右手领')+'　'+LABELS[state.mode];
  $('inventory').textContent='桌 '+state.piles.flat().reduce((a,b)=>a+b,0)+' / 手 '+(state.hands.L+state.hands.R)+' / 落 '+(state.fall?1:0);
  $('stations').innerHTML=state.piles.map(stationMarkup).join('');
  $('mobile-tabs').innerHTML=state.piles.map((p,i)=>`<button data-tab="${i}" class="${view===i?'selected':''}" aria-pressed="${view===i}">0${i+1} 站</button>`).join('');
  $('feedback').textContent=(state.phase==='ready'?'':state.message)+(saveWarning?' 此浏览器未能保存，当前页面仍可回放。':'');
  mode.disabled=!timer||reviewing;
  for(const b of $('leads').children)b.disabled=!timer||reviewing;
  setSelected('leads','lead',state.lead);setSelected('qty','qty',qty);
  for(const b of $('qty').children)b.disabled=inPlay||state.phase==='down';
  $('hands').innerHTML=Object.entries(HAND).map(([h,name])=>`<button data-hand="${h}" ${inPlay?'disabled':''}><span>${name}<small>${state.hands[h]?'持 '+state.hands[h]+' 只':'空手'}</small></span><kbd>${h==='L'?'Q':'E'}</kbd></button>`).join('');
  setSelected('hands','hand',selected);
  $('fall').hidden=!state.fall;$('fall').disabled=inPlay;
  if(state.fall)$('fall').textContent=`↺ 回收落杯 · ${state.fall.station+1}站${state.fall.slot+1}位`;
  $('trigger').hidden=reviewing||['up','down'].includes(state.phase);$('trigger').disabled=inPlay||['up','down'].includes(state.phase);
  $('trigger').innerHTML=({ready:'松手起跑',stop:'双手停表',done:'再跑一次',up:'搭叠中',down:'收叠中'}[state.phase])+' <strong>'+({ready:'→',done:'↺',stop:'■',up:'↑',down:'↓'}[state.phase])+'</strong>';
  if(state.phase==='ready')$('trigger').setAttribute('title','空格松开起跑');
  $('reset').disabled=reviewing;$('next').textContent=nextText();
  $('replay').disabled=!last||!timer||reviewing;
  const order=state.order,passes=['up','down'].flatMap(ph=>order.map(st=>({ph,st})));
  $('splits').innerHTML='<div class="records">'+passes.map(({ph,st})=>{
    const idx=state.splits.findIndex(a=>a.station===st&&a.phase===ph),sp=state.splits[idx];
    return `<div class="split ${sp?'passed':''}">${ph==='up'?'搭':'收'} · 0${st+1}<b>${sp?((sp.t-(state.splits[idx-1]?.t||0))/1000).toFixed(2)+'s':'—'}</b></div>`;
  }).join('')+'</div>';
  if(state.phase==='done'||state.drops.length){
    const lost=state.drops.reduce((total,f)=>total+((f.recovered??state.last)-f.t),0);
    const delta=Number.isFinite(record.previous)&&state.finish!==null?(state.finish-record.previous)/1000:null;
    const line=document.createElement('div');line.className='score';line.textContent=`掉杯 ${state.drops.length} 次 · 回收耗时 ${(lost/1000).toFixed(2)} 秒`+(delta===null?'':` · 较上次${delta===0?'持平':(delta>0?'慢 ':'快 ')+Math.abs(delta).toFixed(3)+' 秒'}`);$('splits').append(line);
  }
  $('playback').hidden=!play;
  if(play){$('pause').textContent=play.paused?(state.phase==='done'?'从头播放':'继续'):'暂停';$('skip').disabled=play.marks.length===0;$('skip').textContent='定位掉杯 ('+play.marks.length+')';}
  const mark=drill?.mark??(state.fall&&play?.marks.find(m=>m.index===play.index-1));
  $('drillbar').hidden=!mark;
  if(mark){
    const f=mark.fall,elapsed=f.recovered===null?'待回收':((f.recovered-f.t)/1000).toFixed(3)+' 秒后回收';
    $('drilltitle').textContent=drill?(drill.done?'复练完成':'重练这一步'):'落杯现场 · '+fmt(f.t);
    $('drillnote').textContent=HAND[f.hand]+' · '+(f.station+1)+' 站 '+(f.slot+1)+' 位 · '+f.reason+' · '+elapsed;
    $('train').hidden=!!drill;$('again').hidden=!drill;$('return').hidden=!drill;
  }
  drawTrails();
  const selector=attrs.map(([k,v])=>'[data-'+k+'="'+v+'"]').join('');if(selector)document.querySelector(selector)?.focus({preventScroll:true});
  syncClock();
}
function syncClock(){const t=drill?(drill.done?drill.elapsed:clock()):play?play.cursor:state.finish??(state.phase==='ready'?0:clock());$('clock').textContent=fmt(t);}
function playback(){
  if(!last||play)return;record=last;state=setup(last.mode,last.lead);mode.value=state.mode;
  play={cursor:0,index:0,anchor:performance.now(),paused:false,marks:locateDrops(last)};view=active(state);seek(0);
}
function seek(t){if(!play)return;state=setup(record.mode,record.lead);play.index=0;play.cursor=t;play.anchor=performance.now()-t;applyUntil(t);render();}
function applyUntil(t){
  let changed=false;const events=record.events;
  while(play.index<events.length&&events[play.index].t<=t){const e=events[play.index++];act(state,e);if(e.type==='touch'){selected=e.hand;qty=e.qty;view=e.station;}changed=true;}
  if(play.index===events.length){play.cursor=events.at(-1).t;play.paused=true;}
  return changed;
}
function showMark(mark){
  play.paused=true;play.cursor=mark.event.t;play.index=mark.index+1;
  state=atEvent(record,mark.index);selected=mark.event.hand;qty=mark.event.qty;view=mark.event.station;render();
}
function startDrill(mark){
  play=null;state=atEvent(record,mark.index-1);drill={mark,offset:state.last,done:false,elapsed:0};
  selected=mark.event.hand;qty=mark.event.qty;view=active(state);origin=performance.now();
  state.message='已还原失误前一刻。用'+HAND[selected]+'完成一次合法落杯。';render();
}
function drawTrails(){
  const svg=$('trail');svg.replaceChildren();if(!play)return;
  const box=mat.getBoundingClientRect();svg.setAttribute('viewBox',`0 0 ${box.width} ${box.height}`);
  for(const h of ['L','R']){
    const recent=record.events.slice(0,play.index).filter(e=>e.type==='touch'&&e.hand===h).slice(-4);
    let points=[];
    function stroke(){
      if(points.length>1){const line=document.createElementNS('http://www.w3.org/2000/svg','polyline');
        line.setAttribute('points',points.join(' '));line.setAttribute('class','trail-'+h);svg.append(line);}
      points=[];
    }
    for(const e of recent){
      const target=mat.querySelector(`[data-station="${e.station}"][data-slot="${e.slot}"]`)?.getBoundingClientRect();
      if(!target?.width){stroke();continue;}
      points.push((target.x+target.width*.5-box.x)+','+(target.y+target.height*.45-box.y));
    }
    stroke();
  }
}
window.addEventListener('resize',drawTrails);
function frame(){if(play&&!play.paused){play.cursor=Math.min(Math.floor(performance.now()-play.anchor),record.events.at(-1).t);if(applyUntil(play.cursor))render();}syncClock();requestAnimationFrame(frame);}
mode.onchange=()=>prepare(mode.value,state.lead);
$('leads').onclick=e=>{const b=e.target.closest('[data-lead]');if(b&&!b.disabled)prepare(mode.value,b.dataset.lead);};
$('qty').onclick=e=>{const b=e.target.closest('[data-qty]');if(b&&!b.disabled)selectQty(+b.dataset.qty);};
$('hands').onclick=e=>{const b=e.target.closest('[data-hand]');if(b)selectHand(b.dataset.hand);};
$('mobile-tabs').onclick=e=>{const b=e.target.closest('[data-tab]');if(b)choose(+b.dataset.tab);};
let pressed=null;
$('stations').onpointerdown=e=>{const b=e.target.closest('[data-slot]');if(b&&!play){const r=b.getBoundingClientRect();pressed={id:e.pointerId,station:+b.dataset.station,slot:+b.dataset.slot,rect:r};b.setPointerCapture(e.pointerId);}};
$('stations').onpointercancel=()=>{pressed=null;};
$('stations').onpointerup=e=>{if(!pressed||e.pointerId!==pressed.id)return;const {station,slot,rect}=pressed;pressed=null;const off=e.clientX<rect.left||e.clientX>rect.right||e.clientY<rect.top||e.clientY>rect.bottom;move(station,slot,off);};
$('stations').onclick=e=>{const b=e.target.closest('[data-slot]');if(b&&e.detail===0)move(+b.dataset.station,+b.dataset.slot);};
$('trigger').onclick=trigger;$('fall').onclick=()=>push({type:'recover'});$('reset').onclick=()=>prepare();$('replay').onclick=playback;
$('pause').onclick=()=>{if(!play)return;if(state.phase==='done'){play.paused=false;seek(0);return;}play.paused=!play.paused;play.anchor=performance.now()-play.cursor;render();};
$('skip').onclick=()=>{if(play?.marks.length)showMark(play.marks.find(m=>m.index>=play.index)??play.marks[0]);};
$('train').onclick=()=>{const mark=play?.marks.find(m=>m.index===play.index-1);if(mark)startDrill(mark);};
$('again').onclick=()=>{if(drill)startDrill(drill.mark);};
$('return').onclick=()=>{if(!drill)return;const mark=drill.mark;drill=null;playback();showMark(mark);};
$('exit').onclick=()=>prepare(record.mode,record.lead);
$('guide').onclick=()=>manual.showModal();$('close').onclick=$('dismiss').onclick=()=>manual.close();
document.addEventListener('keydown',e=>{
  if(e.repeat||e.ctrlKey||e.metaKey||e.altKey||manual.open||play||e.target.tagName==='SELECT')return;
  const key=e.key.toLowerCase();
  if(key===' '){if(e.target.closest('button'))return;e.preventDefault();return;}
  if(key==='q'||key==='e')selectHand(key==='q'?'L':'R');
  else if('zxc'.includes(key)&&key.length===1&&state.phase!=='down')selectQty('zxc'.indexOf(key)+1);
  else if(/^[1-6]$/.test(key)&&+key<=state.piles[view].length)move(view,+key-1);
  else if(key==='arrowleft'||key==='arrowright'){e.preventDefault();choose(view+(key==='arrowleft'?-1:1));}
  else if(key==='r'&&state.fall)push({type:'recover'});
});
document.addEventListener('keyup',e=>{if(e.code==='Space'&&!manual.open&&!play&&!['SELECT','BUTTON','A'].includes(e.target.tagName)){e.preventDefault();trigger();}});
prepare();requestAnimationFrame(frame);
