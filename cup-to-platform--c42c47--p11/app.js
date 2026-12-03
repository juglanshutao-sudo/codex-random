'use strict';
const $=id=>document.getElementById(id),E=TeaSim,levels=E.levels;
const saveKey='night-tea.workbook.v1',labels={'1':'前推','0':'滑行','-1':'反推'},symbols={'1':'→','0':'—','-1':'←'};
const decode=code=>[...code].map(k=>({'+':1,'-':-1,'.':0})[k]);
const valid=(seq,l)=>Array.isArray(seq)&&seq.length===l.beats&&seq.every(n=>[null,-1,0,1].includes(n));
let book={};try{book=JSON.parse(localStorage.getItem(saveKey))||{};}catch{}
let li=Number.isInteger(book.level)&&levels[book.level]?book.level:0;
let drafts=Array.isArray(book.drafts)?book.drafts:[];
let best=levels.map((_,i)=>[1,2,3].includes(book.best?.[i])?book.best[i]:0);
let seq=[],cursor=0,trace=[],tick=0,playing=false,raf=0,base=0,history=[],last=null,comparison=null,completed=false;
const l=()=>levels[li],state=()=>trace[tick],pct=x=>(100*x).toFixed(1)+'%',unit=x=>(Math.abs(x)<.00001?0:x).toFixed(2);
function save(){drafts[li]=seq.slice();try{localStorage.setItem(saveKey,JSON.stringify({level:li,drafts,best}));}catch{}}
function halt(){playing=false;cancelAnimationFrame(raf);}
function rewind(){logPanel.hidden=true;halt();tick=0;completed=false;trace=E.replay(l(),seq);$('report').replaceChildren();$('report').className='report';}
function edit(next,at){
  if(seq.some((v,i)=>v!==next[i])){history.push({seq:seq.slice(),cursor});if(history.length>80)history.shift();}
  seq=next;cursor=at;rewind();save();render();
}
function levelsUI(){
  $('levels').replaceChildren(...levels.map((v,i)=>{const b=document.createElement('button');b.textContent=String(i+1).padStart(2,'0')+' '+v.name;b.classList.toggle('active',i===li);b.setAttribute('aria-pressed',String(i===li));b.onclick=()=>load(i);return b;}));
  $('progress').textContent='已送达 '+best.filter(Boolean).length+' / 3 杯　'+best.reduce((a,b)=>a+b,0)+' / 9 ★';
}
function load(i){
  halt();li=i;seq=valid(drafts[i],l())?drafts[i].slice():i===0?decode(TeaRoutes[i].fail):Array(l().beats).fill(null);
  cursor=0;history=[];last=null;comparison=null;rewind();save();
  $('table').textContent=l().table;$('tea').textContent=l().tea;$('cup').textContent=l().cup;
  $('sceneSerial').textContent='夜行线　／　'+String(li+1).padStart(2,'0');$('sceneName').textContent=l().name;
  $('railLabel').textContent=l().table+' 桌 · '+l().target+' m';
  $('strip').style.setProperty('--beats',l().beats);
  $('strip').replaceChildren(...seq.map((v,k)=>{const b=document.createElement('button');b.className='beat';b.innerHTML='<small></small><b></b>';b.onclick=()=>{if(playing)return;cursor=k;render();};return b;}));
  levelsUI();render();
}
function wave(){
  const c=$('wave'),r=c.getBoundingClientRect(),w=c.width=Math.max(10,Math.round(r.width*2)),h=c.height=Math.max(10,Math.round(r.height*2)),g=c.getContext('2d');
  const span=180,start=Math.max(0,tick-span),level=l();
  const top=Math.max(.25,...trace.slice(start,tick+1).map(sample=>sample.amp*1.1));
  const ordinate=value=>h-3-(h-6)*value/top,edge=ordinate(level.limit);
  g.fillStyle='#dfe9d4';g.fillRect(0,edge,w,h-edge);
  g.strokeStyle='#5a775f';g.lineWidth=1.5;g.setLineDash([5,4]);g.beginPath();g.moveTo(0,edge);g.lineTo(w,edge);g.stroke();g.setLineDash([]);
  g.strokeStyle='#963d29';g.lineWidth=2.5;g.beginPath();
  for(let i=start;i<=tick;i++){
    const x=3+(w-6)*(i-start)/span,y=ordinate(trace[i].amp);
    if(i===start)g.moveTo(x,y);else g.lineTo(x,y);
  }
  g.stroke();g.fillStyle=g.strokeStyle;g.beginPath();g.arc(3+(w-6)*(tick-start)/span,ordinate(state().amp),2.8,0,Math.PI*2);g.fill();
  c.setAttribute('aria-label','非负液面摆幅 '+pct(state().amp)+'，允许上限 '+pct(level.limit)+'，'+(state().amp>level.limit?'超限':'限内'));

}
function render(){
  const level=l(),s=state(),drive=level.beats*E.BEAT,p=Math.floor(tick/E.BEAT),done=tick===trace.length-1;
  if(!s)return;
  $('phase').textContent=done?'已结算':playing||tick?(tick>=drive?'停车观察 '+((tick-drive)/E.HZ).toFixed(1)+' s':(playing?'运行 · '+(p+1):'已走 '+Math.floor(tick/E.BEAT)+' 拍')+(playing?' / '+level.beats:'')):'待发车';
  [...$('strip').children].forEach((b,i)=>{const val=seq[i];b.className='beat '+(val===1?'forward':val===-1?'reverse':val===null?'blank':'')+(i===cursor?' selected':'')+(i===(playing?p:Math.ceil(tick/E.BEAT)-1)&&tick>0?' playing':'');
    b.children[0].textContent=String(i+1).padStart(2,'0');b.children[1].textContent=val===null?'·':symbols[val];b.setAttribute('aria-label','第'+(i+1)+'拍 '+(val===null?'空格':labels[val]));b.setAttribute('aria-pressed',String(i===cursor));b.disabled=playing;});
  $('run').textContent=playing?'Ⅱ 暂停':done?'↻ 再跑一次':tick?'▶ 继续运行':'▶ 发车试跑';
  $('step').disabled=playing||done;$('undo').disabled=!history.length||playing;$('clear').disabled=playing||seq.every(x=>x===null);
  document.querySelectorAll('[data-cmd]').forEach(b=>b.disabled=playing);
  $('spill').textContent='已洒 '+pct(s.lost);
  $('instructions').textContent=li===0&&seq.join()===decode(TeaRoutes[0].fail).join()&&!completed?'先试跑这张练习谱。车停准后，看看茶是否稳住。点拍格再选指令即可改谱。':'点选拍格，再选指令。键盘用 ← → 选拍，1 / 2 / 3 填入前推、滑行、反推。';
  const checks=E.judge(level,s).checks;
  const rows=[
    ['桌边 '+level.target.toFixed(2)+' ±0.16 m',unit(s.x)+' m',checks.position,'未到位'],
    ['速率 ≤0.04 m/s',unit(Math.abs(s.v))+' m/s',checks.speed,s.v<0?'后退 · 超限':'前进 · 超限'],
    ['余茶 ≥'+pct(level.min),pct(s.fill),checks.tea,'不足'],
    ['稳住 ≥0.30 s',(s.quiet/E.HZ).toFixed(2)+' s',checks.rest,'待稳']
  ];
  $('targets').innerHTML=rows.map(([a,b,ok,fail])=>'<li><span>'+a+'</span><b>'+b+'</b><small class="'+(ok?'within':'outside')+'">'+(ok?'达标':fail)+'</small></li>').join('');
  const ok=s.amp<=level.limit;
  $('amp').textContent=pct(s.amp)+' · '+(ok?'限内':'超限');
  $('amp').className=ok?'within':'outside';
  $('waveLimit').textContent='限值 '+pct(level.limit);
  $('marker').style.left=Math.max(0,Math.min(100,5+85*s.x/level.target))+'%';$('destination').style.left='90%';
  paintTeaScene($('art'),level,s);wave();
}
function finish(){
  if(completed)return;halt();completed=true;
  const level=l(),s=state(),r=E.judge(level,s);comparison=last;last=summarizeTeaRun(level,seq,trace);
  if(r.win){best[li]=Math.max(best[li],r.stars);save();levelsUI();}
  const report=$('report');report.className='report '+(r.win?'success':'fail');
  const title=document.createElement('strong');title.textContent=r.win?'送达 '+('★'.repeat(r.stars))+'☆'.repeat(3-r.stars):'暂未送达';report.replaceChildren(title);
  const problems=[];
  if(!r.checks.speed)problems.push('车仍在滑行，调整正反推总数');
  if(!r.checks.position)problems.push(s.x>level.target?'越过桌位，提早刹车':'离桌位过远，延长前推后的滑行');
  if(!r.checks.tea)problems.push('杯中余量不足，错开相邻的反向激励');
  if(!r.checks.rest)problems.push(r.checks.position&&r.checks.speed?'车已停准，茶仍在晃。让最后几拍滑行，提前收住推力':'稳住时间不足');
  report.append(r.win?'余茶 '+pct(s.fill)+'，已洒 '+pct(s.lost)+'，在桌边稳住 '+(s.quiet/E.HZ).toFixed(2)+' 秒。':problems.join('。')+'。');
  if(comparison){const p=document.createElement('p');p.textContent='与上趟比较　摆幅 '+pct(comparison.amp)+' → '+pct(s.amp)+'　余茶 '+pct(comparison.fill)+' → '+pct(s.fill);report.append(p);}
  if(r.win){const b=document.createElement('button');b.className='next';b.textContent=li<2?'下一杯 →':'返回首站 ↺';b.onclick=()=>load((li+1)%3);report.append(b);}
  showRunLog(level,last,comparison);
}
function frame(now){if(!playing)return;const t=Math.min(trace.length-1,Math.floor((now-base)*E.HZ/1000));if(t!==tick){tick=t;render();}
  if(tick===trace.length-1){finish();render();return;}raf=requestAnimationFrame(frame);}
function run(){if(playing){halt();render();return;}if(tick===trace.length-1)rewind();base=performance.now()-tick*1000/E.HZ;playing=true;render();raf=requestAnimationFrame(frame);}
function step(){if(playing||tick>=trace.length-1)return;tick=Math.min(trace.length-1,(Math.floor(tick/E.BEAT)+1)*E.BEAT);if(tick===trace.length-1)finish();render();}
function fill(v){if(playing)return;const next=seq.slice();next[cursor]=v;edit(next,Math.min(cursor+1,l().beats-1));}
$('run').onclick=run;$('step').onclick=step;$('clear').onclick=()=>edit(Array(l().beats).fill(null),0);
$('undo').onclick=()=>{const h=history.pop();if(!h)return;seq=h.seq;cursor=h.cursor;rewind();save();render();};
document.querySelectorAll('[data-cmd]').forEach(b=>b.onclick=()=>fill(Number(b.dataset.cmd)));
document.addEventListener('keydown',e=>{if(e.ctrlKey||e.metaKey||e.altKey||$('guide').open)return;
  if(e.key===' '&&(e.target===document.body||e.target.closest('#strip')||e.target===$('run'))){e.preventDefault();run();return;}
  if(playing)return;
  if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();cursor=Math.max(0,Math.min(l().beats-1,cursor+(e.key==='ArrowRight'?1:-1)));render();$('strip').children[cursor].focus();}
  if(['1','2','3'].includes(e.key)){e.preventDefault();fill([1,0,-1][Number(e.key)-1]);$('strip').children[cursor].focus();}
});
$('help').onclick=()=>{if(playing){halt();render();}$('fileMsg').textContent='';$('guide').showModal();};$('closeHelp').onclick=()=>$('guide').close();
for(const [id,key] of [['good','pass'],['bad','fail']])$(id).onclick=()=>{edit(decode(TeaRoutes[li][key]),0);$('guide').close();};
$('export').onclick=()=>{const data=JSON.stringify({format:'night-tea/1',level:li+1,beats:seq},null,2);const u=URL.createObjectURL(new Blob([data],{type:'application/json'})),a=document.createElement('a');a.href=u;a.download='night-tea-'+l().table+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);$('fileMsg').textContent='已生成本关车谱。';};
$('import').onchange=async e=>{const f=e.target.files[0];if(!f)return;try{if(f.size>8192)throw Error();const d=JSON.parse(await f.text());if(d.format!=='night-tea/1'||!Number.isInteger(d.level)||!levels[d.level-1]||!valid(d.beats,levels[d.level-1]))throw Error();load(d.level-1);edit(d.beats,0);$('guide').close();}catch{$('fileMsg').textContent='无法读取。请使用游戏导出的有效车谱 JSON。';}finally{e.target.value='';}};
new ResizeObserver(()=>{if(state())render();}).observe($('art'));
load(li);
