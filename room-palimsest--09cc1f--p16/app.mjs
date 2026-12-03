import {RATE,ROOMS,STOPS} from './dsp.mjs';
import {programme,encodeWav} from './media.mjs';
import {drawRoom,drawSpectrum,frequencyY} from './drawing.mjs';

const $=selector=>document.querySelector(selector);
const genButtons=[...document.querySelectorAll('[data-gen]')];
let gen=0,series=new Map(),horizon=0,room='stair',local=null,worker=null;
let context=null,node=null,started=0,offset=0,playToken=0,frame=0;
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
function message(msg,error=false){$('#status').textContent=msg;$('#status').dataset.error=String(error);}
function busy(value){$('#play').disabled=value;$('#download').disabled=value;$('#stops').disabled=value;}
function timeLabel(){return (series.get(gen)?.samples.length/RATE||0).toFixed(2);}
function clock(){
  const t=node?Math.max(0,context.currentTime-started):offset;
  $('#elapsed').textContent=Math.min(Number(timeLabel()),t).toFixed(2);
  $('#cursor').hidden=(!node&&!offset)||reduced.matches;
  $('#cursor').style.left=(horizon?Math.min(100,t*RATE/horizon*100):0)+'%';
  if(node)frame=requestAnimationFrame(clock);
}
function stop(keep=false){
  playToken++;cancelAnimationFrame(frame);
  if(node){
    offset=keep?Math.max(0,context.currentTime-started):0;
    node.onended=null;node.stop();node.disconnect();node=null;
  }else if(!keep)offset=0;
  $('#play-icon').textContent='▶';$('#play-label').textContent=offset?'继续试听':'播放试听';
  $('#transport-state').textContent=offset?'已暂停':'就绪';clock();
}
async function play(){
  if(!series.size)return;
  const token=++playToken;
  try{
    context??=new AudioContext();await context.resume();
    if(token!==playToken)return;
    const data=series.get(gen).samples,buf=context.createBuffer(1,data.length,RATE);
    buf.copyToChannel(data,0);node=context.createBufferSource();node.buffer=buf;node.connect(context.destination);
    if(offset>=buf.duration)offset=0;
    started=context.currentTime-offset;
    node.onended=()=>{node.disconnect();node=null;offset=0;stop();$('#transport-state').textContent='播放结束';};
    node.start(0,offset);$('#play-icon').textContent='Ⅱ';$('#play-label').textContent='暂停试听';$('#transport-state').textContent='播放中';clock();
  }catch(error){stop();message('设备未能启动音频，可再次播放。'+error.message,true);}
}
function showGen(){
  for(const b of genButtons)b.setAttribute('aria-pressed',String(+b.dataset.gen===gen));
  $('#plot-title').textContent='第 '+gen+' 代 · '+(gen===0?'原声':ROOMS[room].title);
  $('#length').textContent=timeLabel();
  drawSpectrum($('#spectrum'),series.get(gen).plot);
  $('#spectrum').setAttribute('aria-label',ROOMS[room].title+'，第 '+gen+' 代声谱图，横轴 0 至 '+(horizon/RATE).toFixed(2)+' 秒，纵轴 65 至 7400 Hz。');
  $('#program').textContent=STOPS.filter(g=>g<=gen).map(g=>'第 '+g+' 代').join(' → ');
  clock();
}
function updateRoom(id){
  const data=ROOMS[id];drawRoom($('#room-art'),id);$('#room-code').textContent='ROOM '+data.code;
  $('#room-notes').textContent=data.description;
}
function render(wantedRoom,wantedLocal){
  const previousAvailable=series.size>0;
  if(worker)worker.terminate();stop();busy(true);
  updateRoom(wantedRoom);$('#transport-state').textContent='计算中';message('正在回录并生成四张声谱…');
  const job=new Worker('./worker.mjs',{type:'module'});worker=job;
  function reject(reason){
    if(worker!==job)return;job.terminate();worker=null;
    $('#room').value=room;updateRoom(room);busy(!previousAvailable);$('#transport-state').textContent=previousAvailable?'就绪':'读取失败';
    message(reason,true);
  }
  job.onerror=()=>reject('无法启动回录计算。请使用本地 HTTP 服务打开，并重新选择空间。');
  job.onmessage=({data})=>{
    if(worker!==job)return;
    if(data.error){reject(data.error);return;}
    worker=null;job.terminate();room=wantedRoom;local=wantedLocal;horizon=data.horizon;
    series=new Map(data.series.map(q=>[q.g,q]));
    $('#room').value=room;updateRoom(room);busy(false);$('#transport-state').textContent='就绪';
    $('#source-name').textContent=local?local.name:'《门里》';
    $('#source-desc').textContent=(local?'本地 WAV':'原创合成元音与敲击')+' · '+(series.get(0).samples.length/RATE).toFixed(2)+' 秒';
    $('#reset').hidden=!local;
    $('#times').replaceChildren(...[0,1,2,3,4].map(i=>{const el=document.createElement('span');el.textContent=(horizon/RATE*i/4).toFixed(1)+'s';return el;}));
    showGen();message(series.get(0).samples.some(s=>s!==0)?'回录完成，可逐代试听或导出演出。':'输入为静音，四代均保留静音。');
  };
  job.postMessage({room:wantedRoom,bytes:wantedLocal?.bytes});
}
$('#play').onclick=()=>node?stop(true):play();
for(const button of genButtons)button.onclick=()=>{
  const resume=Boolean(node);stop();gen=+button.dataset.gen;showGen();if(resume)play();
};
let inputEpoch=0;
$('#room').onchange=()=>{inputEpoch++;render($('#room').value,local);};
$('#local').onchange=async event=>{
  const file=event.target.files[0];event.target.value='';if(!file)return;
  const epoch=++inputEpoch;
  if(file.size>32*1024*1024){message('请选择小于 32 MiB 的 WAV。',true);return;}
  try{
    const bytes=await file.arrayBuffer();
    if(epoch===inputEpoch)render($('#room').value,{bytes,name:file.name});
  }catch{if(epoch===inputEpoch)message('无法读取选定文件。',true);}
};
$('#reset').onclick=()=>{inputEpoch++;render($('#room').value,null);};
$('#download').onclick=()=>{
  const gens=new Map([...series].map(([g,q])=>[g,q.samples])), audio=programme(gens,gen);
  const url=URL.createObjectURL(new Blob([encodeWav(audio)],{type:'audio/wav'}));
  const a=document.createElement('a');a.href=url;a.download='room-'+room+'-through-'+gen+'.wav';a.click();
  setTimeout(()=>URL.revokeObjectURL(url),2000);message('已导出 '+(audio.length/RATE).toFixed(2)+' 秒演出 · 16-bit PCM WAV');
};
for(const el of document.querySelectorAll('[data-hz]'))el.style.top=frequencyY(+el.dataset.hz)*100+'%';
render(room,null);
