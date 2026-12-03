'use strict';
const P=PinFilm, $=id=>document.getElementById(id);
const plate=$('plate'), ctx=plate.getContext('2d');
let scene, frame=0, playing=false, epoch=0, request=0;
let mode='exposure', tool='raise', active=false, last=null, key=null;
let cursorX=96,cursorY=54;
const fmt=n=>String(n).padStart(3,'0');
function setStatus(message){$('status').textContent=message;}
function pixelsAt(f,view='exposure'){
  const {pins,tilt}=P.sample(scene,f);
  return new ImageData(P.render(pins,tilt,view),P.WIDTH,P.HEIGHT);
}
function redraw(){
  const {tilt,shot,pins}=P.sample(scene,frame);
  ctx.putImageData(new ImageData(P.render(pins,tilt,mode),P.WIDTH,P.HEIGHT),0,0);
  $('scrub').value=frame;
  $('lamp').value=Math.round(tilt);
  $('degrees').value=(tilt>0?'+':'')+Math.round(tilt)+'°';
  $('time').value=fmt(frame+1)+' / '+fmt(scene.frames);
  const index=scene.shots.indexOf(shot);
  $('shotCount').textContent='SHOT '+String(index+1).padStart(2,'0');
  $('shotName').textContent=shot.title;
  $('shotNote').textContent=shot.note;
  [...$('shots').children].forEach((el,i)=>el.setAttribute('aria-current',String(i===index)));
}
function pauseFilm(){
  cancelAnimationFrame(request);playing=false;$('play').textContent='▶ Play';$('play').setAttribute('aria-pressed','false');
}
function seek(f){pauseFilm();frame=Math.max(0,Math.min(scene.frames-1,Math.round(f)));redraw();}
function tick(now){
  if(!playing)return;
  const elapsed=Math.floor((now-epoch)*scene.fps/1000);
  if(elapsed>=scene.frames){seek(scene.frames-1);return;}
  if(frame!==elapsed){frame=elapsed;redraw();}
  request=requestAnimationFrame(tick);
}
function toggle(){
  if(playing){pauseFilm();return;}
  if(frame===scene.frames-1) frame=0;
  playing=true;epoch=performance.now()-frame*1000/scene.fps;$('play').textContent='Ⅱ Pause';
  $('play').setAttribute('aria-pressed','true');request=requestAnimationFrame(tick);
}
function install(newScene){
  pauseFilm();active=false;scene=newScene;frame=0;
  $('filmTitle').textContent=scene.title;$('scrub').max=scene.frames-1;
  $('format').textContent='Silent film · '+scene.fps+' fps · '+(scene.frames/scene.fps).toFixed(1)+' s';
  $('shots').replaceChildren(...scene.shots.map((shot,i)=>{
    const b=document.createElement('button');b.textContent=(i+1)+'  '+shot.title;
    b.onclick=()=>seek(shot.frame);return b;
  }));
  redraw();setStatus('Scene open · '+scene.relief.length+' relief keys');
}
function setMode(value){
  mode=value;
  ['height','exposure'].forEach(m=>$(m).setAttribute('aria-pressed',String(m===value)));
  redraw();
}
function reliefKey(){
  const existing=scene.relief.find(k=>k.frame===frame);
  if(existing)return existing;
  const [a]=P.interval(scene.relief,frame);
  const k={frame,blend:a.blend,pins:P.sample(scene,frame).pins.slice()};
  P.setKey(scene.relief,k);return k;
}
function point(event){
  const b=plate.getBoundingClientRect();
  return [Math.max(0,Math.min(P.WIDTH-1,Math.floor((event.clientX-b.left)/b.width*P.WIDTH))),
    Math.max(0,Math.min(P.HEIGHT-1,Math.floor((event.clientY-b.top)/b.height*P.HEIGHT)))];
}
function apply(x,y,previous){
  const [a,b]=previous||[x,y],steps=Math.max(1,Math.ceil(Math.hypot(x-a,y-b)/Math.max(1,Number($('size').value)/2)));
  for(let i=1;i<=steps;i++)P.stroke(key.pins,Math.round(a+(x-a)*i/steps),Math.round(b+(y-b)*i/steps),+$('size').value,tool);
  redraw();
}
function positionCursor(){
  const b=plate.getBoundingClientRect(),p=plate.parentElement.getBoundingClientRect();
  const c=$('cursor');c.hidden=false;c.style.left=(b.left-p.left+(cursorX+.5)/P.WIDTH*b.width)+'px';
  c.style.top=(b.top-p.top+(cursorY+.5)/P.HEIGHT*b.height)+'px';
}
function saveBlob(blob,name){
  const a=document.createElement('a'),url=URL.createObjectURL(blob);
  a.download=name;a.href=url;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
}
function samples(){
  const frames=new Set();
  const ordered=scene.shots.map(s=>s.frame).concat(scene.frames);
  for(let i=0;i<ordered.length-1;i++){
    frames.add(ordered[i]);frames.add(Math.floor((ordered[i]+ordered[i+1]-1)/2));
  }
  return [...frames].sort((a,b)=>a-b);
}
async function exportSheet(){
  const frames=samples(),cols=Math.min(3,frames.length),rows=Math.ceil(frames.length/cols);
  const c=document.createElement('canvas');c.width=cols*P.WIDTH;c.height=rows*(P.HEIGHT+22);
  const g=c.getContext('2d');g.fillStyle='#211d23';g.fillRect(0,0,c.width,c.height);g.font='11px monospace';g.fillStyle='#f6dfbd';
  frames.forEach((f,i)=>{
    const x=i%cols*P.WIDTH,y=Math.floor(i/cols)*(P.HEIGHT+22);
    g.putImageData(pixelsAt(f),x,y);g.fillText(fmt(f+1)+' · '+P.sample(scene,f).shot.title,x+5,y+P.HEIGHT+15,P.WIDTH-10);
  });
  const blob=await new Promise(resolve=>c.toBlob(resolve,'image/png'));
  if(!blob){setStatus('Contact sheet could not be encoded.');return;}
  saveBlob(blob,'dusk-pins-contact.png');setStatus('Exported '+frames.length+' exposures.');
}
async function start(){
  const bytes=Uint8Array.from(atob(originalSceneGzip),c=>c.charCodeAt(0));
  const response=new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip')));
  if(!response.ok)throw Error('Could not load the original scene.');
  install(P.loadScene(await response.json()));
  $('play').onclick=toggle;$('prev').onclick=()=>seek(frame-1);$('next').onclick=()=>seek(frame+1);
  $('scrub').oninput=e=>seek(+e.target.value);$('height').onclick=()=>setMode('height');$('exposure').onclick=()=>setMode('exposure');
  $('size').oninput=e=>{$('radius').value=e.target.value+' pins';};
  $('lamp').oninput=e=>{pauseFilm();P.setKey(scene.lights,{frame,tilt:+e.target.value});redraw();setStatus('Light cue set · frame '+fmt(frame+1));};
  document.querySelectorAll('[data-tool]').forEach(b=>b.onclick=()=>{
    tool=b.dataset.tool;document.querySelectorAll('[data-tool]').forEach(other=>other.setAttribute('aria-pressed',String(other===b)));
  });
  plate.onpointerdown=e=>{if(!e.isPrimary||e.button!==0)return;pauseFilm();active=true;plate.setPointerCapture(e.pointerId);
    key=reliefKey();last=point(e);[cursorX,cursorY]=last;apply(...last,null);setStatus('Relief key set · frame '+fmt(frame+1));};
  plate.onpointermove=e=>{if(!active||!e.isPrimary)return;const pt=point(e);apply(...pt,last);last=pt;[cursorX,cursorY]=pt;};
  plate.onpointercancel=plate.onlostpointercapture=plate.onpointerup=()=>{active=false;last=null;};
  plate.onfocus=positionCursor;
  plate.onkeydown=e=>{
    const arrows={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]};
    if(arrows[e.key]){e.preventDefault();const [x,y]=arrows[e.key];cursorX=Math.max(0,Math.min(191,cursorX+x));cursorY=Math.max(0,Math.min(107,cursorY+y));positionCursor();}
    if(e.key==='Enter'){e.preventDefault();pauseFilm();key=reliefKey();apply(cursorX,cursorY,null);positionCursor();setStatus('Relief key set · frame '+fmt(frame+1));}
  };
  $('save').onclick=()=>{saveBlob(new Blob([P.saveScene(scene)],{type:'application/json'}),'dusk-pins-scene.json');setStatus('Saved editable scene.');};
  $('open').onclick=()=>$('file').click();
  $('file').onchange=async e=>{const f=e.target.files[0];if(!f)return;
    try{if(f.size>32*1024*1024)throw Error('Scene exceeds 32 MiB.');install(P.loadScene(JSON.parse(await f.text())));}
    catch(err){setStatus('Open failed · '+err.message);}finally{e.target.value='';}
  };
  $('sheet').onclick=exportSheet;
}
start().catch(err=>setStatus('Load failed · '+err.message+' Start the local HTTP server in README.'));
