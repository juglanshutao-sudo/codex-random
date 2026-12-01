'use strict';
const C=globalThis.SpectralVoid, $=id=>document.getElementById(id);
const rate=16000, maxSamples=12*rate, fileCap=20*1024**2, projectCap=10*1024**2;
const canvas=$('spectrum'),ctx=canvas.getContext('2d');
let audio, source, spectrum, title, backdrop, active, cursor, stroke, history, mask, generation=0;
const reducedMotion=matchMedia('(prefers-reduced-motion: reduce)');
let playing=false, positionTimer;
function announce(message,error=false) { $('status').textContent=message; $('status').toggleAttribute('data-error',error); }
function replace(samples,name,newMask=new Map()) {
  stop();source=samples;title=name;spectrum=C.analysis(source);mask=newMask;history=[];stroke=null;cursor=null;
  $('source').textContent=title;renderPosition(0,false);$('duration').textContent=(source.length/rate).toFixed(2)+' s';
  $('ticks').replaceChildren(...Array.from({length:5},(_,i)=>{
    const label=document.createElement('span');label.textContent=(i*source.length/rate/4).toFixed(2)+' s';return label;
  }));
  backdrop=document.createElement('canvas'); backdrop.width=canvas.width;backdrop.height=canvas.height;
  const bc=backdrop.getContext('2d'), p=bc.createImageData(canvas.width,canvas.height);
  for(let y=0;y<canvas.height;y++) for(let x=0;x<canvas.width;x++) {
    const frame=Math.min(spectrum.frames.length-1,Math.floor(x*spectrum.frames.length/canvas.width));
    const bin=Math.round((1-y/(canvas.height-1))*(C.bins-1));
    const {re,im}=spectrum.frames[frame];
    const t=Math.max(0,Math.min(1,(20*Math.log10(Math.hypot(re[bin],im[bin])/128+1e-9)+84)/80));
    const i=(y*canvas.width+x)*4;
    p.data.set([15+240*t**1.6,17+177*t**1.85,29+112*t**.9,255],i);
  }
  bc.putImageData(p,0,0);
  draw();
}
function draw() {
  ctx.drawImage(backdrop,0,0);
  const w=canvas.width/spectrum.frames.length,h=canvas.height/C.bins;
  for(const [id,gain] of mask) {
    const f=Math.floor(id/C.bins),b=id%C.bins;
    ctx.fillStyle='rgba(151, 247, 223,'+(0.48*(1-gain))+')';
    ctx.fillRect(f*w,(C.bins-1-b)*h,Math.ceil(w),Math.ceil(h));
  }
  if(cursor) {
    const x=(cursor.f+.5)*w,y=(C.bins-.5-cursor.b)*h;
    const [rF,rB]=radii();
    ctx.beginPath();ctx.ellipse(x,y,Math.max(4,w*rF),Math.max(4,h*rB),0,0,2*Math.PI);
    ctx.lineWidth=2;ctx.strokeStyle='#f6fffb';ctx.stroke();
    const seconds=Math.max(0,(spectrum.frames[cursor.f].start+C.size/2)/rate);
    $('cursor').textContent=seconds.toFixed(2)+' s · '+Math.round(cursor.b*rate/C.size)+' Hz';
  } else $('cursor').textContent='';
  $('undo').disabled=!history.length;
}
function radii() {
  const sizes={narrow:[.025,5],medium:[.05,12],wide:[.09,24]};
  const [fraction,bins]=sizes[$('brush').value];
  return [Math.max(2,Math.round(spectrum.frames.length*fraction)),bins];
}
function point(event) {
  const r=canvas.getBoundingClientRect();
  return {f:Math.min(spectrum.frames.length-1,Math.max(0,Math.floor((event.clientX-r.left)/r.width*spectrum.frames.length))),
    b:Math.min(C.bins-1,Math.max(0,Math.floor((1-(event.clientY-r.top)/r.height)*C.bins)))};
}
function stamp(f,b) {
  const [rF,rB]=radii(),restore=document.querySelector('input[name="tool"]:checked').value==='restore';
  for(let j=Math.max(0,f-rF);j<=Math.min(spectrum.frames.length-1,f+rF);j++) {
    for(let k=Math.max(0,b-rB);k<=Math.min(C.bins-1,b+rB);k++) {
      if(((j-f)/rF)**2+((k-b)/rB)**2>1) continue;
      const id=j*C.bins+k,prev=mask.get(id)??1,next=restore?1:0;
      if(prev===next) continue;
      if(!stroke.has(id)) stroke.set(id,prev);
      if(restore) mask.delete(id);else mask.set(id,next);
    }
  }
}
function finish() {
  if(stroke?.size) {history.push(stroke);if(history.length>32) history.shift();announce(mask.size+' edited spectral cells.');}
  stroke=null;draw();
}
canvas.addEventListener('pointerdown',e=>{
  if(!e.isPrimary || e.button!==0) return;
  stop(true);canvas.setPointerCapture(e.pointerId);stroke=new Map();cursor=point(e);stamp(cursor.f,cursor.b);draw();
});
canvas.addEventListener('pointermove',e=>{
  if(!e.isPrimary) return;
  const next=point(e);
  if(stroke) {
    const steps=Math.max(Math.abs(next.f-cursor.f),Math.abs(next.b-cursor.b),1);
    for(let i=1;i<=steps;i++) stamp(Math.round(cursor.f+(next.f-cursor.f)*i/steps),Math.round(cursor.b+(next.b-cursor.b)*i/steps));
  }
  cursor=next;draw();
});
canvas.addEventListener('pointerleave',()=>{if(!stroke){cursor=null;draw();}});
canvas.addEventListener('pointerup',finish);canvas.addEventListener('pointercancel',finish);
canvas.addEventListener('keydown',e=>{
  const moves={ArrowLeft:[-4,0],ArrowRight:[4,0],ArrowUp:[0,4],ArrowDown:[0,-4]};
  if(!moves[e.key] && e.key!=='Enter') return;
  e.preventDefault();cursor??={f:Math.floor(spectrum.frames.length/2),b:Math.floor(C.bins/2)};
  if(e.key==='Enter'){stop(true);stroke=new Map();stamp(cursor.f,cursor.b);finish();return;}
  const [df,db]=moves[e.key];
  cursor={f:Math.max(0,Math.min(spectrum.frames.length-1,cursor.f+df)),b:Math.max(0,Math.min(C.bins-1,cursor.b+db))};draw();
});
$('brush').onchange=draw;
$('undo').onclick=()=>{
  stop(true);const changes=history.pop();if(!changes) return;
  for(const [id,gain] of changes) {if(gain===1) mask.delete(id);else mask.set(id,gain);}
  draw();announce('Stroke undone.');
};
function renderPosition(seconds,showLine) {
  $('position').textContent=seconds.toFixed(2)+' s elapsed';
  $('playhead').style.left=(100*seconds*rate/source.length)+'%';
  $('playhead').hidden=!showLine;
}
function clearPositionTimer() {
  cancelAnimationFrame(positionTimer);
  clearTimeout(positionTimer);
}
function stop(report=false) {
  const interrupted=playing;
  generation++;
  playing=false;clearPositionTimer();
  if(active) {active.onended=null;active.stop();active.disconnect();active=null;}
  $('play').textContent='Play';
  if(source) renderPosition(0,false);
  if(report && interrupted) announce('Playback stopped.');
}
function edited() {return C.synthesize(spectrum,mask);}
async function startPlayback() {
  stop();
  const expected=generation;
  playing=true;$('play').textContent='Stop';
  try {
    audio??=new AudioContext();await audio.resume();
    if(expected!==generation) return;
    const mode=document.querySelector('input[name="mix"]:checked').value;
    let data=mode==='original'?source:edited();
    if(mode==='difference') data=Float32Array.from(source,(v,i)=>v-data[i]);
    const buffer=audio.createBuffer(1,data.length,rate);buffer.copyToChannel(data,0);
    const node=audio.createBufferSource();node.buffer=buffer;node.connect(audio.destination);
    const start=audio.currentTime;
    node.onended=()=>{
      if(active!==node || expected!==generation) return;
      node.disconnect();active=null;playing=false;
      clearPositionTimer();renderPosition(buffer.duration,false);
      $('play').textContent='Play';
      announce('Finished playing '+mode+'.');
    };
    node.start(start);active=node;announce('Playing '+mode+'.');
    function updatePosition() {
      if(active!==node || expected!==generation) return;
      renderPosition(Math.min(buffer.duration,audio.currentTime-start),!reducedMotion.matches);
      positionTimer=reducedMotion.matches?setTimeout(updatePosition,250):requestAnimationFrame(updatePosition);
    }
    updatePosition();
  } catch(e) {
    if(expected===generation) {stop();announce(e.message,true);}
  }
}
$('play').onclick=()=>{if(playing){stop();announce('Playback stopped.');}else startPlayback();};
document.querySelectorAll('input[name="mix"]').forEach(el=>el.onchange=()=>{if(playing) startPlayback();});
function download(data,type,name) {
  const url=URL.createObjectURL(new Blob([data],{type})), link=document.createElement('a');
  link.href=url;link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
$('project').onclick=()=>{
  download(JSON.stringify({version:1,title,rate,samples:Array.from(source),removed:[...mask.keys()]}),'application/json','spectral-void.json');
  announce('Project saved.');
};
$('export').onclick=()=>{download(C.wav(edited(),rate),'audio/wav','spectral-void.wav');announce('Edited WAV exported.');};
function restore(data) {
  if(data?.version!==1 || data.rate!==rate || typeof data.title!=='string' ||
     !Array.isArray(data.samples) || data.samples.length<1 || data.samples.length>maxSamples ||
     !data.samples.every(x=>Number.isFinite(x)&&Math.abs(x)<=1) || !Array.isArray(data.removed)) throw Error('Invalid project data.');
  const max=(Math.ceil(data.samples.length/C.hop)+3)*C.bins;
  if(data.removed.length>max || !data.removed.every(x=>Number.isInteger(x)&&x>=0&&x<max)) throw Error('Invalid spectral mask.');
  replace(Float32Array.from(data.samples),data.title.slice(0,180),new Map(data.removed.map(x=>[x,0])));
}
let importId=0;
$('file').onchange=async e=>{
  const file=e.target.files[0];e.target.value='';if(!file) return;
  const expected=++importId;
  try {
    if(file.name.toLowerCase().endsWith('.json')) {
      if(file.size>projectCap) throw Error('Project exceeds 10 MiB.');
      const data=JSON.parse(await file.text());
      if(importId!==expected) return;
      restore(data);
    } else {
      if(file.size>fileCap) throw Error('Audio file exceeds 20 MiB.');
      const offline=new OfflineAudioContext(1,rate,rate);
      const data=await offline.decodeAudioData(await file.arrayBuffer());
      if(importId!==expected) return;
      if(data.length>maxSamples) throw Error('Use a sound at most 12 seconds long.');
      const samples=Float32Array.from(data.getChannelData(0));
      for(let c=1;c<data.numberOfChannels;c++) data.getChannelData(c).forEach((v,i)=>samples[i]+=v);
      samples.forEach((v,i)=>samples[i]=Math.max(-1,Math.min(1,v/data.numberOfChannels)));
      replace(samples,file.name.slice(0,180));
    }
    announce('Opened '+file.name+'.');
  } catch(e){if(importId===expected) announce(e.message,true);}
};
$('open').onclick=()=>$('file').click();
$('demo').onclick=()=>{importId++;replace(C.demo(),'Four rising tones');announce('Demo restored.');};
replace(C.demo(),'Four rising tones');
