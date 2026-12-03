'use strict';
const el = id => document.getElementById(id);
const cuts = {
  all:{begin:0,end:78.142,cue:'两行从相邻的音高开始，在回信时拉开，最后一起敲下署名。'},
  window:{begin:8.973,end:16.637,cue:'甲敲「请把窗留一线」，乙在空格间写「我看见灯了」。先跟较重的「请」与「留」。'},
  reply:{begin:30.937,end:38.489,cue:'同一句回信重现四遍。甲桌句尾向下落，乙桌从高处回答。播放中切换声部，击点沿原时间线前行。'},
  sign:{begin:69.031,end:77.162,cue:'两桌同时签下「留一盏灯」。此时单听一桌与听合奏的击点相同，最后留下「留」与「灯」。'}
};
const soundFiles={mix:'night-shift.wav',A:'desk-A.flac',B:'desk-B.flac'};
const notice = el('notice'), seek = el('seek'), play = el('play'), save = el('save');
let cut='all', voice='mix', notes=[], sound, pending, buffers, gainNodes={}, sources={};
let running=false, position=0, anchor=0, startTime=0, frame;
const pcmScales={};
const selected=()=>cuts[cut];
function timeLabel(t){return Math.floor(t/60)+':'+(t%60).toFixed(1).padStart(4,'0')}
function here(){
  if(!running) return position;
  const c=selected(), t=anchor+Math.max(0,sound.currentTime-startTime);
  return el('loop').checked ? c.begin+((t-c.begin)%(c.end-c.begin)) : Math.min(t,c.end);
}
async function read(url){
  const response=await fetch(url);
  if(!response.ok) throw Error(response.status+' '+url);
  return response;
}
async function prepare(){
  if(!sound) sound=new AudioContext({sampleRate:24000});
  if(buffers) return;
  if(!pending) pending=(async()=>{
    const references=await (await read('score/pcm-reference.json')).json();
    const pairs=await Promise.all(Object.entries(soundFiles).map(async ([name,file])=>{
    const response=await read('recording/'+file);
    const buffer=await sound.decodeAudioData(await response.arrayBuffer());
    if(buffer.numberOfChannels!==1 || buffer.sampleRate!==24000 || buffer.length!==1875408)
      throw Error('声部格式或长度不匹配');
    // Native decoders may map positive S16 to either 32767 or 32768.
    // Identify both polarities from two lossless extrema before re-encoding.
    pcmScales[name]=references[name].map(([index,original])=>{
      const value=buffer.getChannelData(0)[index];
      const scale=Math.abs(value*32767-original)<Math.abs(value*32768-original) ? 32767 : 32768;
      if(Math.abs(value*scale-original)>.05)throw Error('无法校准解码幅值');
      return scale;
    });
    return [name,buffer];
    }));
    buffers=Object.fromEntries(pairs);
  })().finally(()=>{pending=null});
  await pending;
}
function halt(){
  running=false;
  for(const source of Object.values(sources)){source.onended=null;source.stop();source.disconnect()}
  for(const gain of Object.values(gainNodes)) gain.disconnect();
  sources={};gainNodes={};
}
function start(offset){
  halt();
  const range=selected();
  position=(offset>=range.end-.00005 || offset<range.begin) ? range.begin : offset;
  anchor=position; startTime=sound.currentTime+.014;
  for(const [name,buffer] of Object.entries(buffers)){
    const source=sound.createBufferSource(), gain=sound.createGain();
    source.buffer=buffer; source.loop=el('loop').checked;
    source.loopStart=range.begin; source.loopEnd=range.end;
    gain.gain.value=name===voice ? 1 : 0;
    source.connect(gain).connect(sound.destination);
    sources[name]=source;gainNodes[name]=gain;
    if(source.loop) source.start(startTime,position);
    else source.start(startTime,position,range.end-position);
  }
  running=true;
  if(!el('loop').checked) sources.mix.onended=()=>{position=range.end;halt();paint()};
  paint();
}
function pause(){position=here();halt();paint()}
function move(t){
  const bounded=Math.min(selected().end,Math.max(t,selected().begin));
  if(running && bounded<selected().end) start(bounded);
  else {halt();position=bounded;paint()}
}
play.onclick=async()=>{
  if(running){pause();return}
  play.disabled=true;
  notice.textContent='正在准备三个同步声部…';
  try{
    const ready=prepare();
    await Promise.all([ready,sound.resume()]);
    start(position);notice.textContent='';
  }catch(error){
    notice.textContent='音频未载入。检查 recording 目录后再次按播放，或从页首打开全曲 MP3。';
  }finally{play.disabled=false}
};
seek.oninput=()=>move(Number(seek.value));
seek.onkeydown=event=>{
  const steps={ArrowLeft:-1,ArrowDown:-1,ArrowRight:1,ArrowUp:1,PageDown:-5,PageUp:5};
  if(!(event.key in steps))return;
  event.preventDefault();
  move(here()+steps[event.key]*(event.shiftKey ? .1 : 1));
};
el('loop').onchange=()=>{
  // The clock position belongs to the original running sources; capture it
  // before restarting them with the new loop flag.
  if(running){
    const c=selected(),t=anchor+Math.max(0,sound.currentTime-startTime);
    start(c.begin+(t-c.begin)%(c.end-c.begin));
  }
};
document.querySelectorAll('[data-cut]').forEach(button=>button.onclick=()=>{
  const resume=running;halt();cut=button.dataset.cut;position=selected().begin;
  document.querySelectorAll('[data-cut]').forEach(b=>b.setAttribute('aria-pressed',b===button));
  seek.min=selected().begin;seek.max=selected().end;
  el('cue').textContent=selected().cue;
  if(resume)start(position);else paint();
});
document.querySelectorAll('[data-voice]').forEach(button=>button.onclick=()=>{
  voice=button.dataset.voice;
  document.querySelectorAll('[data-voice]').forEach(b=>b.setAttribute('aria-pressed',b===button));
  if(running) for(const [name,node] of Object.entries(gainNodes)){
    const now=sound.currentTime;
    node.gain.cancelAndHoldAtTime(now);
    node.gain.linearRampToValueAtTime(name===voice ? 1 : 0,now+.014);
  }
  paint();
});
function waveBlob(samples,rate,scales){
  const out=new ArrayBuffer(44+2*samples.length), bytes=new DataView(out);
  function word(at,text){for(let i=0;i<text.length;i++)bytes.setUint8(at+i,text.charCodeAt(i))}
  function u16(at,n){bytes.setUint16(at,n,true)}
  function u32(at,n){bytes.setUint32(at,n,true)}
  word(0,'RIFF');u32(4,out.byteLength-8);word(8,'WAVE');word(12,'fmt ');u32(16,16);
  u16(20,1);u16(22,1);u32(24,rate);u32(28,2*rate);u16(32,2);u16(34,16);
  word(36,'data');u32(40,2*samples.length);
  for(let i=0;i<samples.length;i++)bytes.setInt16(44+i*2,Math.min(32767,Math.max(-32768,Math.round(samples[i]*(samples[i]>=0 ? scales[0] : scales[1])))),true);
  return new Blob([out],{type:'audio/wav'});
}
save.onclick=async()=>{
  const chosen=cut, part=voice;save.disabled=true;
  try{
    await prepare();
    const b=buffers[part], range=cuts[chosen];
    const samples=b.getChannelData(0).subarray(Math.round(range.begin*b.sampleRate),Math.round(range.end*b.sampleRate));
    const url=URL.createObjectURL(waveBlob(samples,b.sampleRate,pcmScales[part])),a=document.createElement('a');
    a.href=url;a.download='night-shift-'+chosen+'-'+part+'.wav';a.click();
    setTimeout(()=>URL.revokeObjectURL(url),15000);notice.textContent='已生成 '+a.download+'。';
  }catch(error){notice.textContent='导出失败。检查音频文件后可重试。'}
  finally{save.disabled=false}
};
const canvas=el('roll'),ctx=canvas.getContext('2d');
function draw(now){
  const width=canvas.clientWidth,height=canvas.clientHeight, dpr=window.devicePixelRatio||1;
  if(!width || !height)return;
  if(canvas.width!==Math.round(width*dpr)||canvas.height!==Math.round(height*dpr)){
    canvas.width=Math.round(width*dpr);canvas.height=Math.round(height*dpr);
  }
  ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,width,height);
  const left=29,right=width-9,top=24,bottom=height-25;
  const x=t=>left+(right-left)*t/cuts.all.end;
  const y=m=>bottom-(m-43)/40*(bottom-top);
  ctx.font='10px monospace';
  if(cut!=='all'){ctx.fillStyle='#eee2ca';ctx.fillRect(x(selected().begin),top,x(selected().end)-x(selected().begin),bottom-top)}
  ctx.fillStyle='#49625b';ctx.strokeStyle='#d6d6c7';ctx.lineWidth=1;
  for(const [tone,label] of [[48,'C3'],[60,'C4'],[72,'C5']]){
    ctx.fillText(label,1,y(tone)+3);ctx.beginPath();ctx.moveTo(left,y(tone));ctx.lineTo(right,y(tone));ctx.stroke();
  }
  for(const [t,label] of [[0,'留窗'],[24.012,'回信'],[53.37,'署名']]){
    ctx.fillStyle='#52645b';ctx.font='11px sans-serif';ctx.fillText(label,x(t)+4,14);
    ctx.strokeStyle='#d6d6c7';ctx.beginPath();ctx.moveTo(x(t),top-5);ctx.lineTo(x(t),bottom+4);ctx.stroke();
  }
  ctx.font='10px monospace';ctx.fillStyle='#52645b';
  for(const t of [0,15,30,45,60,75])ctx.fillText(String(t)+'s',x(t)-3,height-7);
  for(const n of notes){
    const active=voice==='mix'||n.hand===voice;
    ctx.globalAlpha=active ? .96 : .13;
    ctx.strokeStyle=n.hand==='A' ? '#24473d' : '#ab482b';
    ctx.lineWidth=n.hand==='A'?3.2:2.5;
    const px=x(n.t),py=y(n.m)+(n.hand==='A'?1.8:-1.8);
    const len=Math.max(1.8,Math.min(5,(right-left)*.0045))*(.73+n.touch*.35);
    ctx.beginPath();ctx.moveTo(px,py);ctx.lineTo(px+len,py);ctx.stroke();
  }
  ctx.globalAlpha=1;ctx.strokeStyle='#773b1d';ctx.lineWidth=1;
  ctx.beginPath();ctx.moveTo(x(now),top-3);ctx.lineTo(x(now),bottom+5);ctx.stroke();
}
function paint(){
  cancelAnimationFrame(frame);
  const t=here();seek.value=t;el('clock').textContent=timeLabel(t);
  play.querySelector('b').textContent=running?'Ⅱ':'▶';play.querySelector('span').textContent=running?'暂停':'播放';
  draw(t);
  if(running)frame=requestAnimationFrame(paint);
}
new ResizeObserver(()=>paint()).observe(canvas);
(async()=>{
  try{
    const content=await (await read('score/events.csv')).text(),rows=content.trim().split(/\r?\n/).slice(1);
    notes=rows.map(line=>line.split(',')).filter(r=>r[5]==='key').map(r=>({t:+r[0],hand:r[4],m:+r[7],touch:+r[8]}));
    if(notes.length!==269) throw Error('谱面不完整');
    play.disabled=save.disabled=seek.disabled=false;notice.textContent='';
    paint();
  }catch(error){notice.textContent='从项目目录运行 python3 -m http.server 8000，再在浏览器打开 localhost:8000；也可直接播放页首 MP3。'}
})();
