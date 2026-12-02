'use strict';
const $ = id => document.getElementById(id);
const roman = ['I','II','III'];
const palette = ['#235c4c','#a23c29'];
const key = 'absent-bass.performance.v1';
let score = [], chapter = 0, position = 0, playing = false, origin = 0;
let context, sources = [], gains = [], reference, request = 0;
let cues = [{t:0,mask:3}];
const decoded = new Map();
const track = () => score[chapter];
const clock = n => Math.floor(n / 60) + ':' + String(Math.floor(n % 60)).padStart(2,'0');
const stamp = () => playing ? Math.min(track().seconds, Math.max(0,context.currentTime-origin)) : position;
const stateAt = time => cues.reduce((mask,cue) => cue.t <= time + .00001 ? cue.mask : mask,3);
function report(message){ $('status').textContent=message; }
function offReference(){
  if(reference){reference.onended=null;try{reference.stop()}catch{}reference=null;}
}
function halt(){
  position = stamp(); playing = false; request++;
  for(const source of sources){source.stop();source.disconnect();}
  for(const gain of gains) gain.disconnect();
  sources=[]; gains=[]; offReference();
  if(score.length) update();
}
function audioContext(){
  if(!context) context = new AudioContext();
  return context;
}
async function buffers(m){
  if(!decoded.has(m)){
    const load = Promise.all(m.files.map(async path => {
      const response=await fetch(path);
      if(!response.ok) throw new Error('声轨载入失败');
      return context.decodeAudioData(await response.arrayBuffer());
    }));
    decoded.set(m,load);
    load.catch(()=>decoded.delete(m));
  }
  return decoded.get(m);
}
function schedule(){
  const now=context.currentTime, time=stamp();
  gains.forEach((gain,v)=>{
    const param=gain.gain, bit=1<<v;
    param.cancelScheduledValues(now);
    param.setTargetAtTime((stateAt(time)&bit)?1:0,now,.004);
    for(const cue of cues){
      if(cue.t>time) param.setTargetAtTime((cue.mask&bit)?1:0,origin+cue.t,.004);
    }
  });
}
async function start(){
  halt();
  if(position>=track().seconds-.005) position=0;
  const job=request, m=track();
  $('play').textContent='载入声轨…';
  try{
    await audioContext().resume();
    const pair=await buffers(m);
    if(job!==request) return;
    const onset=context.currentTime+.025;
    origin=onset-position;
    for(let v=0;v<2;v++){
      const src=context.createBufferSource(), gain=context.createGain();
      src.buffer=pair[v];gain.gain.value=(stateAt(position)&(1<<v))?1:0;
      src.connect(gain);gain.connect(context.destination);src.start(onset,position);
      gains.push(gain);sources.push(src);
    }
    playing=true; schedule();report('正在演奏第 '+roman[chapter]+' 乐章。'); update();
  }catch{if(job===request){halt();report('声轨未能读取。请重试播放，或使用页首的全曲下载。');}}
}
function mix(v){
  if(position>=track().seconds && !playing)position=0;
  const t=Math.round(stamp()*1000)/1000, mask=stateAt(t)^(1<<v);
  cues=cues.filter(c=>Math.abs(c.t-t)>.00001);
  cues.push({t,mask});cues.sort((a,b)=>a.t-b.t);
  if(playing)schedule();
  update();
  report(mask===0?'两个声部均已移走。时间轴仍可继续。':'声部组合已写入本乐章的演出。');
}
function choose(n){
  halt();chapter=n;position=0;cues=[{t:0,mask:3}];
  const m=track();
  document.querySelectorAll('nav button').forEach((b,i)=>b.setAttribute('aria-current',String(i===n)));
  $('movementCount').textContent='第 '+roman[n]+' 乐章  /  '+m.zh;
  $('cueName').textContent=m.title;$('program').textContent=m.description;
  $('end').textContent=clock(m.seconds);$('seek').max=m.seconds;
  report('已翻至第 '+roman[n]+' 乐章。');update();
}
function saved(){
  try{
    const x=JSON.parse(localStorage.getItem(key));
    if(!x || x.v!==1 || !Number.isInteger(x.chapter) || !score[x.chapter] || !Array.isArray(x.cues) || !x.cues.length || x.cues.length>20000 || x.cues[0].t!==0)return null;
    if(x.cues.some((c,i)=>!c || !Number.isFinite(c.t) || c.t<0 || c.t>score[x.chapter].seconds || (i && c.t<=x.cues[i-1].t) || !Number.isInteger(c.mask) || c.mask<0 || c.mask>3))return null;
    return x;
  }catch{return null;}
}
async function solo(){
  const note=noteAt(stamp());halt();
  if(!note?.hz){report('当前位置为休止。请将进度移动到一个有音符的位置。');return;}
  const job=request;
  try{
    await audioContext().resume();if(job!==request)return;
    const at=context.currentTime, osc=context.createOscillator(),gain=context.createGain();
    osc.frequency.value=note.hz;gain.gain.setValueAtTime(0,at);gain.gain.linearRampToValueAtTime(.19,at+.04);gain.gain.setValueAtTime(.19,at+.64);gain.gain.linearRampToValueAtTime(0,at+.77);
    osc.connect(gain);gain.connect(context.destination);osc.start();osc.stop(at+.78);
    reference=osc;osc.onended=()=>{osc.disconnect();gain.disconnect();if(reference===osc)reference=null;};
    report('单听参照音 '+note.name+' · '+note.hz.toFixed(1)+' Hz。合奏已暂停。');
  }catch{report('设备未能播放参照音。');}
}
function noteAt(t){
  const m=track();
  if(t<m.notes[0].start)return m.notes[0];
  return m.notes.find(n=>n.start<=t && t<n.end);
}
function draw(time,mask){
  const canvas=$('roll'),box=canvas.getBoundingClientRect(),s=window.devicePixelRatio || 1;
  const w=Math.round(box.width*s),h=Math.round(box.height*s);
  if(canvas.width!==w || canvas.height!==h){canvas.width=w;canvas.height=h;}
  const g=canvas.getContext('2d');g.clearRect(0,0,w,h);g.save();g.scale(s,s);
  const width=w/s,height=h/s,m=track(),x=t=>t/m.seconds*(width-4)+2;
  const y=f=>height-5-(Math.log2(f)-Math.log2(80))/(Math.log2(1600)-Math.log2(80))*(height-9);
  for(const f of [100,200,400,800]){
    g.strokeStyle='#d7cdb6';g.lineWidth=.7;g.beginPath();g.moveTo(0,y(f));g.lineTo(width,y(f));g.stroke();
  }
  function line(start,end,f,color,wide){
    g.strokeStyle=color;g.lineWidth=wide;g.beginPath();g.moveTo(x(start),y(f));g.lineTo(x(end),y(f));g.stroke();
  }
  g.setLineDash([2,3]);for(const note of m.notes){if(note.hz)line(note.start,note.end,note.hz,'#6e6655',1.4);}
  g.setLineDash([]);
  for(const e of m.events){
    g.globalAlpha=(mask&(1<<e.voice)) ? 1 : .17;
    const f=m.notes[e.note].hz;
    for(const n of (e.voice?[3,5,7]:[2,4,6]))line(e.start,e.end,f*n,palette[e.voice],n<4?2.6:1.5);
  }
  g.globalAlpha=1;g.strokeStyle='#29261f';g.lineWidth=1.4;
  g.beginPath();g.moveTo(x(time),0);g.lineTo(x(time),height);g.stroke();g.restore();
}
let previousPaint='';
function update(){
  if(!score.length)return;
  const t=stamp(),mask=stateAt(t),note=noteAt(t);
  $('play').textContent=playing?'Ⅱ 暂停':(position>=track().seconds?'↺ 重新演奏':'▶ 播放');
  $('elapsed').textContent=clock(t);$('seek').value=t;
  $('noteLabel').textContent=note?.hz?'推定 '+note.name+' · '+note.hz.toFixed(1)+' Hz':'休止';
  [$('felt'),$('reed')].forEach((b,v)=>{
    const on=!!(mask&(1<<v));b.setAttribute('aria-pressed',on);b.querySelector('i').textContent=on?'●':'○';
  });
  const id=[chapter,Math.round(t*28),mask,$('roll').clientWidth,devicePixelRatio].join('/');
  if(previousPaint!==id){draw(t,mask);previousPaint=id;}
}
function tick(){
  if(playing && stamp()>=track().seconds){halt();report('第 '+roman[chapter]+' 乐章结束。可重放或选择其他乐章。');}
  else if(playing)update();
  requestAnimationFrame(tick);
}
async function init(){
  try{
    const response=await fetch('score.json');if(!response.ok)throw Error();
    score=await response.json();
    for(const [i,m] of score.entries()){
      const b=document.createElement('button'),num=document.createElement('b'),label=document.createElement('span');
      num.textContent=roman[i];label.textContent=m.zh;b.append(num,label);b.onclick=()=>choose(i);$('movements').append(b);
    }
    choose(0);$('play').disabled=false;$('replay').disabled=!saved();
    $('play').onclick=()=>{if(playing){halt();report('演奏暂停。');}else start();};
    // The input value changes before halt() refreshes the controls.
    $('seek').oninput=e=>{const dest=e.target.valueAsNumber,was=playing;halt();position=dest;update();if(was)start();};
    $('felt').onclick=()=>mix(0);$('reed').onclick=()=>mix(1);$('ref').onclick=solo;
    $('save').onclick=()=>{
      try{localStorage.setItem(key,JSON.stringify({v:1,chapter,cues}));$('replay').disabled=false;report('已保存第 '+roman[chapter]+' 乐章的 '+cues.length+' 个声部状态。');}
      catch{report('设备存储不可用，这次演奏仍可继续。');}
    };
    $('replay').onclick=()=>{const x=saved();if(!x){$('replay').disabled=true;report('存档无法读取。');return;}choose(x.chapter);cues=x.cues;update();start();};
    window.addEventListener('resize',update);requestAnimationFrame(tick);
  }catch{report('乐谱未能读取。请通过本地网页服务器打开此页，或下载页首的全曲。');}
}
init();
