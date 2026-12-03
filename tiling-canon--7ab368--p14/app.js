'use strict';
const $ = id=>document.getElementById(id);
const C = Canon;
const RAM = 'pulse-press/interlock/1';
const sheen=['#ffa17e','#a8d4a6','#f2ca77','#aac7f1','#edacd7','#92d9df'];
let state = C.preset(0), solutionSet, picked=0, live=-1;
let context, source, elapsed=0, clock=0, animation=0, request=0, statusTimer=0;
try{const stored=localStorage.getItem(RAM);if(stored)state=C.project(JSON.parse(stored));}catch{}
function notify(message){$('status').className='notice';$('status').textContent=message;clearTimeout(statusTimer);statusTimer=setTimeout(()=>{$('status').textContent='';},6000);}
function archive(){try{localStorage.setItem(RAM,JSON.stringify(state));}catch{}}
function make(tag,cls,txt){const el=document.createElement(tag);if(cls)el.className=cls;if(txt!==undefined)el.textContent=txt;return el;}
function option(select,value,label){const o=make('option','',label);o.value=value;select.append(o);}
for(let i=1;i<=8;i++)option($('loops'),i,String(i));
function drawCover(){
  const cv=$('cover'), ctx=cv.getContext('2d'), w=cv.width,h=cv.height;
  const bg=['#d45d3e','#9bb7a4','#c49762'][state.kit], fg='#282c20';
  ctx.fillStyle=bg;ctx.fillRect(0,0,w,h);
  const cx=w*.55,cy=h*.54;
  const count=Math.min(8,state.phases.length);
  for(let v=0;v<count;v++){
    const b=state.phases[v],radius=40+v*(108/Math.max(1,count-1));
    ctx.lineWidth=1.5;ctx.strokeStyle=fg;
    ctx.beginPath();ctx.arc(cx,cy,radius,0,Math.PI*2);ctx.stroke();
    for(const a of state.motif){
      const angle=((b+a)/state.n-.25)*2*Math.PI;
      ctx.lineWidth=11;ctx.beginPath();ctx.arc(cx,cy,radius,angle,angle+Math.PI*1.6/state.n);ctx.stroke();
    }
  }
  ctx.fillStyle=fg;ctx.beginPath();ctx.arc(cx,cy,10,0,Math.PI*2);ctx.fill();
  ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(0,cy);ctx.lineTo(w,cy);ctx.moveTo(cx,0);ctx.lineTo(cx,h);ctx.stroke();
  $('coverTitle').textContent=C.kits[state.kit].en;$('coverN').textContent=state.n+' PULSES';
}
function inspect(beat){
  picked=beat;
  const xs=C.sourceMap(state)[beat];
  const audible=xs.filter(hit=>!state.muted[hit.voice]).length;
  $('readout').textContent='格 '+beat+'  /  '+(xs.length?xs.map(x=>'声部 '+(x.voice+1)+'（动机 '+x.a+' + 入场 '+x.b+'）').join('、'):'总谱空拍')+' · 当前可听 '+audible+' 击';
  document.querySelectorAll('.beat').forEach((el,i)=>{el.classList.toggle('picked',i===beat);el.setAttribute('aria-pressed',String(i===beat));});
}
function displayBeat(i){
  if(i===live)return;
  if(live>=0)document.querySelectorAll('[data-beat="'+live+'"]').forEach(el=>el.classList.remove('live'));
  live=i;
  if(i>=0)document.querySelectorAll('[data-beat="'+i+'"]').forEach(el=>el.classList.add('live'));
}
function stop(keep=false){
  request++;
  if(source){if(keep)elapsed=context.currentTime-clock;source.onended=null;source.stop();source.disconnect();source=null;}
  cancelAnimationFrame(animation);
  if(!keep){elapsed=0;displayBeat(-1);}
  $('play').textContent=keep?'▶ 继续':'▶ 试听';
}
async function start(reset=false){
  if(reset)stop();
  if(source){stop(true);return;}
  const nonce=++request;
  try{
    context ||= new AudioContext();
    await context.resume();if(nonce!==request)return;
    const mix=C.synth(state),buffer=context.createBuffer(2,mix.left.length,mix.rate);
    buffer.copyToChannel(mix.left,0);buffer.copyToChannel(mix.right,1);
    source=context.createBufferSource();source.buffer=buffer;source.loop=true;source.connect(context.destination);
    elapsed%=buffer.duration;clock=context.currentTime-elapsed;source.start(0,elapsed);
    $('play').textContent='Ⅱ 暂停';
    function update(){if(!source)return;const f=Math.floor(((context.currentTime-clock)%buffer.duration)*mix.rate);displayBeat(Math.min(state.loops*state.n-1,Math.floor((f+.5)/(mix.rate*30/state.bpm)))%state.n);animation=requestAnimationFrame(update);}
    update();
  }catch(error){stop();notify('试听失败：'+error.message);}
}
function toggleMute(voice){
  const muted=state.muted.slice();
  muted[voice]=!muted[voice];
  state=C.project({...state,muted});
  if(source){
    const mix=C.synth(state);
    const buffer=context.createBuffer(2,mix.left.length,mix.rate);
    buffer.copyToChannel(mix.left,0);buffer.copyToChannel(mix.right,1);
    const previous=source, next=context.createBufferSource();
    next.buffer=buffer;next.loop=true;next.connect(context.destination);
    const at=context.currentTime+.015;
    next.start(at,(at-clock)%buffer.duration);
    previous.onended=()=>previous.disconnect();
    previous.stop(at);
    source=next;
  }
  archive();makeGrid();live=-1;
}
function update(s, rescan=true){
  const valid=C.project(s);
  stop();state=valid;picked=Math.min(picked,state.n-1);archive();
  if(rescan)solutionSet=C.solve(state.n,state.motif);
  paint();
}
function change(fields,rescan=false){try{update({...state,...fields},rescan);}catch(error){notify(error.message);paint();}}
function makeGrid(){
  const grid=$('grid'),beats=C.sourceMap(state);
  grid.replaceChildren();grid.style.setProperty('--n',state.n);
  const head=make('div','gridrow');
  head.append(make('div','cellhead','声部 / 入场'));
  beats.forEach((xs,i)=>{
    const b=make('button','beat'+(xs.length===1?'':' bad'),String(i));b.dataset.beat=i;b.title='格 '+i+'：'+xs.length+' 击';b.onclick=()=>inspect(i);head.append(b);
  });grid.append(head);
  state.phases.forEach((phase,v)=>{
    const row=make('div','gridrow'),label=make('div','track'),inst=C.instrument(state,v);
    const mute=make('button');mute.setAttribute('aria-pressed',String(state.muted[v]));mute.setAttribute('aria-label','静音声部 '+(v+1)+' '+C.drums[inst]);
    mute.title='切换静音：'+C.drums[inst];mute.append(make('small','',String(v+1).padStart(2,'0')),document.createTextNode(C.drums[inst]));
    mute.onclick=()=>toggleMute(v);label.append(mute);
    const phaseSelect=make('select');phaseSelect.setAttribute('aria-label','声部 '+(v+1)+' 入场');
    for(let i=0;i<state.n;i++)option(phaseSelect,i,'+'+i);
    phaseSelect.value=phase;phaseSelect.onchange=()=>{const phases=[...state.phases];phases[v]=Number(phaseSelect.value);change({phases});};
    label.append(phaseSelect);row.append(label);
    beats.forEach((xs,i)=>{const hit=xs.some(x=>x.voice===v),c=make('span','cell'+(hit?'':' empty'),hit?C.symbols[inst]:'·');
      if(hit){c.style.color=sheen[inst];if(state.muted[v])c.style.opacity='.35';}c.dataset.beat=i;row.append(c);});
    grid.append(row);
  });
  const gaps=beats.filter(xs=>!xs.length).length,clash=beats.filter(xs=>xs.length>1).length;
  const sounding=beats.map(xs=>xs.filter(x=>!state.muted[x.voice]).length);
  const written=gaps||clash?'空拍 '+gaps+' 格 · 合击 '+clash+' 格':state.n+' / '+state.n+' 格各一击';
  $('coverage').textContent='总谱 '+written+' ｜ 可听 '+sounding.filter(x=>x>0).length+' / '+state.n+' 格';
  inspect(picked);
}
let suggested=null;
function clearRepair(){
  suggested=null;
  $('repairResult').textContent='';
  $('applyRepair').hidden=true;
}
$('locked').onchange=clearRepair;
$('findRepair').onclick=()=>{
  suggested=C.repair(state,solutionSet.solutions,Number($('locked').value));
  $('applyRepair').hidden=!suggested||!suggested.moved.length;
  $('repairResult').textContent=!suggested?'在相同声部数与固定入场下找不到精确解。':
    !suggested.moved.length?'当前总谱已完整覆盖，可以保留全部声部。':
    '最少移动 '+suggested.moved.length+' 个声部。'+suggested.moved.map(v=>'声部 '+(v+1)+'：+'+state.phases[v]+' → +'+suggested.phases[v]).join('，');
};
$('applyRepair').onclick=()=>{if(suggested){change({phases:suggested.phases});notify('已采用修复，其余声部与静音设置保留。');}};
function paint(){
  const {n,motif,phases}=state,k=C.kits[state.kit],sol=solutionSet,groups=Object.values(sol.groups);
  $('scoreTitle').textContent=state.title;$('title').value=state.title;$('piece').value=state.kit;
  $('n').value=n;$('motif').value=motif.join(', ');$('bpm').value=state.bpm;$('loops').value=state.loops;
  $('result').textContent=sol.solutions.length?'固定 0 后有 '+sol.solutions.length+' 组入场，合并全组平移后有 '+groups.length+' 类。'+(sol.period<n?'动机每 '+sol.period+' 格重复，部分不同入场会敲同一组格。':'动机的最小平移周期为 '+n+' 格。'):
    n%motif.length?'无解。每声部敲 '+motif.length+' 下，不能整数等分 '+n+' 格。':'无解。已穷尽含 0 的入场组合；每种完整尝试都会出现重叠或空拍。';
  const select=$('solution');select.replaceChildren();option(select,'manual','当前手动入场');
  let selected='manual';
  groups.forEach((group,g)=>group.forEach(row=>{
    const key=row.join(',');option(select,key,'类 '+(g+1)+' · '+row.map(v=>'+'+v).join(' '));
    if(key===phases.join(','))selected=key;
  }));select.value=selected;select.disabled=!sol.solutions.length;
  $('note').textContent=JSON.stringify(phases)===JSON.stringify(k.phases)&&JSON.stringify(motif)===JSON.stringify(k.motif)&&n===k.n?k.note:'演出时各声部从格 0 同时读谱，各自只敲本行的图形。';
  const locked=$('locked'),prior=locked.value;
  locked.replaceChildren();option(locked,-1,'无');
  phases.forEach((b,v)=>option(locked,v,'声部 '+(v+1)+' · +'+b));
  if(prior && Number(prior)<phases.length)locked.value=prior;
  clearRepair();makeGrid();drawCover();
}
$('motifForm').onsubmit=e=>{
  e.preventDefault();
  try{
    const n=Number($('n').value),raw=$('motif').value.trim();
    if(!/^\d+(?:[\s,，]+\d+)*$/.test(raw)) throw Error('动机请填写非负整数，以逗号或空格分隔。');
    const motif=raw.split(/[\s,，]+/).map(Number),sol=C.solve(n,motif),phases=sol.solutions[0]||[0];
    update({...state,n,motif,phases,muted:phases.map(()=>false)});
    notify(sol.solutions.length?'已把第一组入场写入总谱。':'无解。保留声部一，点格号检查空拍。');
  }catch(error){notify(error.message);}
};
$('solution').onchange=e=>{if(e.target.value!=='manual'){const phases=e.target.value.split(',').map(Number);change({phases,muted:phases.map(()=>false)});}};
$('piece').onchange=e=>{picked=0;update(C.preset(Number(e.target.value)));};
$('bpm').onchange=e=>change({bpm:Number(e.target.value)});
$('loops').onchange=e=>change({loops:Number(e.target.value)});
$('title').onchange=e=>change({title:e.target.value});
$('play').onclick=()=>start();$('restart').onclick=()=>start(true);
function download(data,type,extension){
  const url=URL.createObjectURL(new Blob([data],{type})),link=make('a');
  link.href=url;link.download=state.title.replace(/[^\p{L}\p{N} _-]/gu,'_')+'.'+extension;
  document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),4000);
}
$('audio').onclick=()=>download(C.wav(C.synth(state)),'audio/wav','wav');
$('print').onclick=()=>download(C.score(state),'image/svg+xml','svg');
$('save').onclick=()=>download(JSON.stringify(state,null,2),'application/json','interlock.json');
$('proof').onclick=()=>download(JSON.stringify(C.certificate(state),null,2),'application/json','cover.json');
$('open').onclick=()=>$('file').click();
$('file').onchange=async e=>{
  const file=e.target.files[0];e.target.value='';if(!file)return;
  try{if(file.size>65536)throw Error('方案文件须小于 64 KiB。');const s=C.project(JSON.parse(await file.text()));update(s);notify('已打开 '+s.title+'。');}catch(err){notify('无法打开：'+err.message);}
};
solutionSet=C.solve(state.n,state.motif);paint();
