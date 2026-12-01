import {PRESETS,LIMITS,normalizeTitle,readScore,compile,DURATION,BEATS} from './model.mjs';
import {render} from './plate.mjs';
const $=id=>document.getElementById(id);
const KEY='pendulum-letters:score-v1';
let score=readScore(PRESETS[0]), paths, elapsed=DURATION, playing=false, frame=0, startTime=0;
const PLAY_SPEED=6;
const params=new Map();
function report(line,error=false) { $('status').textContent=line; $('status').dataset.error=String(error); }
try {
  const saved=localStorage.getItem(KEY);
  if(saved) {
    const previous=JSON.parse(saved);
    score=readScore(previous);
    if(previous.title!==score.title) persist();
  }
} catch {report('本机谱本无法读取，已载入初始样本。',true);}
function persist() {
  try { localStorage.setItem(KEY,JSON.stringify(score)); report('已留存在此浏览器 · PNG 3000 × 2100'); }
  catch {report('本机留存不可用，请用「保存谱本」下载。',true);}
}
function renderTime() {
  render($('paper'),score,paths,elapsed,elapsed<DURATION);
  $('time').value=elapsed;
  $('clock').textContent=elapsed.toFixed(1)+' / 72 s';
  const beat=Math.min(BEATS-1,Math.floor(elapsed*BEATS/DURATION));
  const finished=elapsed>=DURATION;
  $('transport-state').textContent=finished?'全稿已呈现':('第 '+String(beat+1).padStart(2,'0')+' 段 · '+(score.gate[beat]?'触纸书写':'抬笔经过'));
  $('ink-state').textContent=score.gate.filter(Boolean).length*DURATION/BEATS+' 秒触纸 / '+DURATION+' 秒';
  [...$('beats').children].forEach((b,i)=>b.classList.toggle('is-current',!finished && i===beat));
  $('play').textContent=playing?'Ⅱ 暂停':elapsed>0 && elapsed<DURATION?'▷ 继续':'▷ 复演';
}
function stop() { playing=false;cancelAnimationFrame(frame); }
function playFrame(now) {
  elapsed=Math.min(DURATION,(now-startTime)*PLAY_SPEED/1000);
  if(elapsed>=DURATION) stop();
  renderTime();
  if(playing) frame=requestAnimationFrame(playFrame);
}
$('play').onclick=()=>{
  if(playing) { stop();renderTime();return; }
  if(elapsed>=DURATION) elapsed=0;
  playing=true;startTime=performance.now()-elapsed*1000/PLAY_SPEED;
  renderTime();frame=requestAnimationFrame(playFrame);
};
$('time').oninput=()=>{stop();elapsed=Number($('time').value);renderTime();};
function format(key,value) {
  if(key==='fx' || key==='fy') return value.toFixed(3)+' Hz';
  if(key==='dx' || key==='dy') return value.toFixed(3)+' /s';
  return value+'°';
}
function addRange(parent,key,name) {
  const row=document.createElement('div');row.className='param';
  const head=document.createElement('div');head.className='param-head';
  const label=document.createElement('label');label.htmlFor=key;label.textContent=name;
  const output=document.createElement('output');output.htmlFor=key;
  head.append(label,output);
  const slider=document.createElement('input'),[min,max,step]=LIMITS[key];
  Object.assign(slider,{type:'range',min,max,step,id:key});
  slider.oninput=()=>{score[key]=Number(slider.value);commit();};
  row.append(head,slider);$(parent).append(row);params.set(key,{slider,output});
}
for(const [parent,key,name] of [
  ['waves','fx','横摆 X'],['waves','fy','纵摆 Y'],['decay','dx','横摆阻尼'],['decay','dy','纵摆阻尼'],
  ['decay','phase','纵摆初相位'],['offset-control','offset','版间相差']
]) addRange(parent,key,name);
for(let i=0;i<BEATS;i++) {
  const b=document.createElement('button');b.textContent=String(i+1).padStart(2,'0');
  b.onclick=()=>{score.gate[i]=1-score.gate[i];commit();};$('beats').append(b);
}
for(const [i,name] of ['单色','双色','三色'].entries()) {
  const b=document.createElement('button');b.textContent=name;
  b.onclick=()=>{score.plates=i+1;commit();};document.querySelector('.editions').append(b);
}
function describePaper() {
  $('paper').setAttribute('aria-label',score.title+'，'+$('ink-caption').textContent+'，'+score.gate.filter(Boolean).length+' 段触纸');
}
function refresh() {
  $('title').value=score.title;
  for(const [key,{slider,output}] of params) {
    slider.value=score[key];output.value=format(key,score[key]);
    if(key==='offset') slider.disabled=score.plates===1;
  }
  [...$('beats').children].forEach((b,i)=>{
    const down=Boolean(score.gate[i]);
    b.setAttribute('aria-pressed',down);b.setAttribute('aria-label','第 '+(i+1)+' 段，'+(down?'触纸':'抬笔'));
  });
  [...document.querySelector('.editions').children].forEach((b,i)=>b.setAttribute('aria-pressed',i+1===score.plates));
  $('ink-caption').textContent=['普鲁士蓝','普鲁士蓝 × 朱砂','普鲁士蓝 × 朱砂 × 赭石'][score.plates-1];
  describePaper();
  paths=compile(score);renderTime();
}
function commit() {stop();elapsed=DURATION;$('presets').value='';refresh();persist();}
function updateTitle(finish) {
  const field=$('title');
  let title;
  try {
    title=normalizeTitle(field.value);
  } catch(e) {
    if(finish) {field.value=score.title;report('已保留上次有效信题。'+e.message,true);}
    return;
  }
  if(title!==score.title) {
    score.title=title;
    $('presets').value='';
    describePaper();
    renderTime();
    persist();
  }
  if(finish) field.value=title;
}
$('title').oninput=e=>{if(!e.isComposing) updateTitle(false);};
$('title').oncompositionend=()=>updateTitle(false);
$('title').onchange=()=>updateTitle(true);
PRESETS.forEach((s,i)=>{const opt=new Option(s.title,String(i));$('presets').add(opt);});
$('presets').onchange=()=>{
  if($('presets').value==='') return;
  const val=$('presets').value;
  score=readScore(PRESETS[Number(val)]);commit();$('presets').value=val;
};
function download(blob,name) {
  const url=URL.createObjectURL(blob),link=document.createElement('a');
  link.href=url;link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function filename(title,ext) { return title.replace(/[\\/:*?"<>|]/g,'_')+ext; }
$('save').onclick=()=>{download(new Blob([JSON.stringify(score,null,2)+'\n'],{type:'application/json'}),filename(score.title,'.score.json'));report('谱本已导出 · 可用「打开谱本」复演');};
$('png').onclick=()=>{
  const canvas=document.createElement('canvas');canvas.width=3000;canvas.height=2100;
  const name=filename(score.title,'.png');render(canvas,score,paths);
  canvas.toBlob(blob=>{
    if(blob) {download(blob,name);report('完整图版已导出 · PNG 3000 × 2100');}
    else report('图版生成失败，请重试。',true);
  },'image/png');
};
$('open').onclick=()=>$('file').click();
$('file').onchange=async()=>{
  const file=$('file').files?.[0];if(!file) return;
  try {
    if(file.size>32*1024) throw Error('谱本超过 32 KiB');
    const imported=readScore(JSON.parse(await file.text()));
    score=imported;commit();report('已打开「'+score.title+'」· 可开始复演');
  } catch(e) {report('打开失败 · '+(e instanceof SyntaxError?'JSON 格式错误':e.message),true);}
  finally {$('file').value='';}
};
refresh();
