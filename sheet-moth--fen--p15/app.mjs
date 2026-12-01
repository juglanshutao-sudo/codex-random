import {LIMIT,distance,example,lift,presets,readTrace,samplePolyline} from './root.mjs';
import {paintPad,paintSurface,toPlane} from './render.mjs';
const $=id=>document.getElementById(id), pad=$('pad'), surf=$('surface');
let trace=example('rosette'), result=lift(trace.points), progress=1000, dragging=false, activePointer=null;
let playRequest=0,drawRequest=0, extent=1.4, prior=null, currentStudy='rosette';
let samples=trace.points,padView=1.55,component=0;
const bearing=.55, storeKey='sheet-moth.trace.v1';
function say(s) {$('notice').textContent=s;}
function index() {return Math.round((samples.length-1)*progress/1000);}
function setProgress(value) {progress=value;$('position').value=String(value);render();}
function stop() {if(playRequest)cancelAnimationFrame(playRequest);playRequest=0;$('play').innerHTML='<span aria-hidden="true">▷</span> Replay';}
function render() {
  const i=index();
  paintPad(pad,samples,result,i,padView);paintSurface(surf,result,i,extent,bearing,component);
  const node=result.nodes[i], fmt=v=>(Math.abs(v)<.005?0:v).toFixed(2);
  $('reading').textContent=node ? 'Sheet '+(node.sheet===1?'I':'II')+'  ·  '+fmt(node.w[0])+(node.w[1]<-.005?' − ':' + ')+fmt(Math.abs(node.w[1]))+'i' : 'Lift interrupted';
  $('percent').textContent=Math.round(progress/10)+'%';
}
function redraw() {if(!drawRequest)drawRequest=requestAnimationFrame(()=>{drawRequest=0;render();});}
function update() {
  samples=samplePolyline(trace.points);result=lift(samples,trace.startSheet);
  extent=Math.max(1.4, ...trace.points.map(p=>Math.hypot(...p)*1.05));
  const invalid=result.invalidAt!==null, closed=result.closed;
  const last=result.nodes.at(-1), s=trace.startSheet===1?'I':'II';
  $('state').textContent=invalid?'BRANCH POINT REACHED':closed?'CLOSED PATH':'OPEN PATH';
  $('verdict').textContent=invalid?'The lift stops near zero.':closed?(result.winding%2?'The sheets exchange.':'Back on the starting sheet.'):'The path is still open.';
  $('winding').textContent=result.winding==null?'—':((result.winding>0?'+':'')+result.winding);
  $('endpoint').textContent=invalid?'Undefined':last?s+' → '+(last.sheet===1?'I':'II'):'—';
  document.querySelector('.result').dataset.invalid=invalid;
  for (const n of [1,2]) $('sheet'+n).setAttribute('aria-pressed',String(trace.startSheet===n));
  $('save').disabled=trace.points.length<2;
  $('play').disabled=trace.points.length<2;
  $('position').disabled=trace.points.length<2;
  redraw();
}
function persist() {try {localStorage.setItem(storeKey,JSON.stringify(trace));} catch {}}
function selectName(id,name) {
  const box=$('studies');box.querySelector('[value="custom"]')?.remove();
  if(!id){const opt=document.createElement('option');opt.value='custom';opt.textContent=name;box.append(opt);id='custom';}
  box.value=id;currentStudy=id;
}
function load(doc,id) {stop();dragging=false;activePointer=null;trace=doc;progress=1000;$('position').value='1000';selectName(id,doc.name);padView=Math.min(4,Math.max(1.55,...doc.points.flat().map(v=>Math.abs(v)*1.12)));update();}
try {const stored=localStorage.getItem(storeKey);if(stored){const doc=readTrace(JSON.parse(stored));const item=presets.find(p=>p.name===doc.name && JSON.stringify(example(p.id).points)===JSON.stringify(doc.points));load(doc,item?.id);}} catch {}
$('studies').onchange=e=>{if(e.target.value==='custom')return;load(example(e.target.value),e.target.value);persist();say('');};
for(const n of [1,2])$('sheet'+n).onclick=()=>{stop();trace.startSheet=n;update();persist();say('');};
$('position').oninput=e=>{stop();setProgress(Number(e.target.value));};
$('play').onclick=()=>{
  if(playRequest){stop();return;}
  const start=progress>=1000?0:progress, t0=performance.now();
  $('play').innerHTML='<span aria-hidden="true">Ⅱ</span> Pause';
  function step(now){setProgress(Math.min(1000,start+(now-t0)/4.5));if(progress<1000)playRequest=requestAnimationFrame(step);else stop();}
  playRequest=requestAnimationFrame(step);
};
pad.onpointerdown=e=>{
  if(dragging || !e.isPrimary || e.button!==0)return;
  stop();say('');prior={doc:trace,id:currentStudy};dragging=true;activePointer=e.pointerId;pad.setPointerCapture(e.pointerId);
  trace={format:'sheet-moth/1',name:'Hand-drawn path',startSheet:trace.startSheet,points:[toPlane(pad,e,padView)]};
  selectName(null,trace.name);progress=1000;$('position').value='1000';update();
};
function append(e,force=false){
  const q=toPlane(pad,e,padView),pts=trace.points;
  if(pts.length<LIMIT-1 && distance(q,pts.at(-1))>(force?1e-12:.016))pts.push(q);
}
pad.onpointermove=e=>{if(!dragging||e.pointerId!==activePointer)return;append(e);update();};
pad.onpointerup=e=>{
  if(!dragging||e.pointerId!==activePointer)return;append(e,true);dragging=false;activePointer=null;
  const pts=trace.points;
  if(pts.length<2) {load(prior.doc,prior.id==='custom'?null:prior.id);say('Drag to draw a path.');return;}
  const size=Math.min(pad.clientWidth,pad.clientHeight);
  if(pts.length>=4 && distance(pts[0],pts.at(-1))<2*padView*12/size)pts.push(pts[0].slice());
  update();persist();say(result.invalidAt!==null?'The path enters the exclusion disc. Redraw around the central dot.':pts.length===LIMIT-1?'Sample limit reached. The captured portion is saved.':'');
};
pad.onpointercancel=e=>{if(dragging&&e.pointerId===activePointer)load(prior.doc,prior.id==='custom'?null:prior.id);};
$('notes').onclick=()=>{$('fieldnotes').showModal();};
$('open').onclick=()=>$('file').click();
$('file').onchange=async e=>{
  const f=e.target.files[0];if(!f)return;
  try{if(f.size>256*1024)throw Error('Maximum file size is 256 KiB.');const doc=readTrace(JSON.parse(await f.text()));load(doc,null);persist();say('Opened '+doc.name+'.');}
  catch(error){say('Could not open trace. '+(error instanceof SyntaxError?'The file must contain JSON.':error.message));}
  finally{e.target.value='';}
};
$('save').onclick=()=>{
  const url=URL.createObjectURL(new Blob([JSON.stringify(trace,null,2)+'\n'],{type:'application/json'}));
  const a=document.createElement('a');a.href=url;a.download='sheet-moth-trace.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);say('Saved '+trace.name+' as JSON.');
};
$('height').onchange=e=>{component=Number(e.target.value);render();};
new ResizeObserver(redraw).observe(document.querySelector('.desk'));
window.addEventListener('resize',redraw);
update();
