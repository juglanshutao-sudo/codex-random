import {RATE,ROOMS,STOPS} from './dsp.mjs';
import {programme,encodeWav,pairedPassage,PASSAGE_SECONDS,PASSAGE_GAP} from './media.mjs';
import {drawRoom,drawSpectrum,frequencyY} from './drawing.mjs';

const $=selector=>document.querySelector(selector);
const genButtons=[...document.querySelectorAll('[data-gen]')];
let gen=0,series=new Map(),horizon=0,room='stair',local=null,worker=null;
let desiredSource=null,renderId=0;
let context=null,node=null,mode='listen',started=0,offset=0,playToken=0,frame=0;
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
function message(msg,error=false){$('#status').textContent=msg;$('#status').dataset.error=String(error);}
function busy(value){for(const id of ['play','download','stops','seek','compare'])$('#'+id).disabled=value;}
function duration(){return (series.get(gen)?.samples.length||0)/RATE;}
function position(){
  return node&&mode==='listen'?Math.min(duration(),Math.max(0,context.currentTime-started)):offset;
}
function comparedGen(){return gen||8;}
function clock(){
  cancelAnimationFrame(frame);
  const t=position();
  $('#elapsed').textContent=t.toFixed(2);
  $('#seek').value=t;
  $('#seek').setAttribute('aria-valuetext',t.toFixed(2)+' 秒');
  $('#cursor').hidden=(!node&&!offset)||reduced.matches;
  $('#cursor').style.left=(horizon?Math.min(100,t*RATE/horizon*100):0)+'%';
  if(node&&mode==='pair'){
    const passed=context.currentTime-started;
    $('#transport-state').textContent=passed<PASSAGE_SECONDS?'对听 · 原声':passed<PASSAGE_SECONDS+PASSAGE_GAP?'对听 · 间隔':'对听 · 第 '+comparedGen()+' 代';
  }
  if(node)frame=requestAnimationFrame(clock);
}
function compareLabel(){
  const active=node&&mode==='pair';
  $('#compare').textContent=active?'停止对听':'对听原声与第 '+comparedGen()+' 代';
  $('#compare').setAttribute('aria-pressed',String(Boolean(active)));
}
function stop(keep=false){
  playToken++;cancelAnimationFrame(frame);
  offset=keep?position():0;
  if(node){node.onended=null;node.stop();node.disconnect();node=null;}
  mode='listen';
  showIdle();
}
function showIdle(){
  $('#play-icon').textContent='▶';
  $('#play-label').textContent=offset>0&&offset<duration()?'继续试听':'播放试听';
  $('#transport-state').textContent=offset>=duration()&&offset>0?'到达本代末尾':offset?'已暂停':'就绪';
  compareLabel();clock();
}
async function play(kind='listen'){
  if(!series.size)return;
  const token=++playToken;
  try{
    context??=new AudioContext();await context.resume();
    if(token!==playToken)return;
    mode=kind;
    const pair=kind==='pair';
    const data=pair?pairedPassage(series.get(0).samples,series.get(comparedGen()).samples,offset):series.get(gen).samples;
    const buf=context.createBuffer(1,data.length,RATE);
    buf.copyToChannel(data,0);node=context.createBufferSource();node.buffer=buf;node.connect(context.destination);
    if(!pair&&offset>=buf.duration)offset=0;
    const from=pair?0:offset;
    started=context.currentTime-from;
    node.onended=()=>{
      node.disconnect();node=null;stop(pair);
      $('#transport-state').textContent=pair?'对听结束':'播放结束';
    };
    node.start(0,from);
    $('#play-icon').textContent=pair?'▶':'Ⅱ';$('#play-label').textContent=pair?'播放试听':'暂停试听';
    $('#transport-state').textContent='播放中';compareLabel();clock();
  }catch(error){stop();message('设备未能启动音频，可再次播放。'+error.message,true);}
}
function showGen(){
  for(const b of genButtons)b.setAttribute('aria-pressed',String(+b.dataset.gen===gen));
  $('#plot-title').textContent='第 '+gen+' 代 · '+(gen===0?'原声':ROOMS[room].title);
  $('#length').textContent=duration().toFixed(2);
  $('#seek').max=duration();
  const end=$('#ending');
  const endPercent=series.get(gen).samples.length/horizon*100;
  end.hidden=false;end.style.left=Math.min(99.85,endPercent)+'%';
  end.dataset.nearStart=String(endPercent<20);
  end.querySelector('span').textContent='止 '+duration().toFixed(2)+'s';
  compareLabel();
  drawSpectrum($('#spectrum'),series.get(gen).plot);
  $('#spectrum').setAttribute('aria-label',ROOMS[room].title+'，第 '+gen+' 代声谱图，横轴 0 至 '+(horizon/RATE).toFixed(2)+' 秒，纵轴 65 至 7400 Hz。');
  $('#program').textContent=STOPS.filter(g=>g<=gen).map(g=>'第 '+g+' 代').join(' → ');
  clock();
}
function updateRoom(id){
  const data=ROOMS[id];drawRoom($('#room-art'),id);$('#room-code').textContent='ROOM '+data.code;
  $('#room-notes').textContent=data.description;
}
async function render(wantedRoom,wantedSource,recoveryMessage=''){
  const ticket=++renderId;
  desiredSource=wantedSource;
  if(worker){worker.terminate();worker=null;}
  stop();busy(true);
  updateRoom(wantedRoom);$('#transport-state').textContent='计算中';message('正在回录并生成四张声谱…');
  function reject(reason){
    if(ticket!==renderId)return;
    if(worker){worker.terminate();worker=null;}
    desiredSource=local;
    if(series.size && wantedSource!==local && wantedRoom!==room){
      render(wantedRoom,local,reason);
      return;
    }
    $('#room').value=room;updateRoom(room);busy(!series.size);
    $('#transport-state').textContent=series.size?'就绪':'读取失败';message(reason,true);
  }
  try{
    const bytes=await wantedSource?.bytes;
    if(ticket!==renderId)return;
    const job=new Worker('./worker.mjs',{type:'module'});worker=job;
    job.onerror=()=>reject('无法启动回录计算。请使用本地 HTTP 服务打开，并重新选择空间。');
    job.onmessage=({data})=>{
      if(ticket!==renderId)return;
      if(data.error){reject(data.error);return;}
      worker=null;job.terminate();room=wantedRoom;local=wantedSource;horizon=data.horizon;
      series=new Map(data.series.map(q=>[q.g,q]));
      $('#room').value=room;updateRoom(room);busy(false);$('#transport-state').textContent='就绪';
      $('#source-name').textContent=local?local.name:'《门里》';
      $('#source-desc').textContent=(local?'本地 WAV':'原创合成元音与敲击')+' · '+(series.get(0).samples.length/RATE).toFixed(2)+' 秒';
      $('#reset').hidden=!local;
      $('#times').replaceChildren(...[0,1,2,3,4].map(i=>{const el=document.createElement('span');el.textContent=(horizon/RATE*i/4).toFixed(1)+'s';return el;}));
      showGen();
      if(recoveryMessage)message(recoveryMessage,true);
      else message(series.get(0).samples.some(s=>s!==0)?'回录完成，可逐代试听或导出演出。':'输入为静音，四代均保留静音。');
    };
    job.postMessage({room:wantedRoom,bytes});
  }catch{reject('无法读取文件或启动回录计算。');}
}
$('#play').onclick=()=>{
  if(node&&mode==='listen'){stop(true);return;}
  stop(true);play();
};
for(const button of genButtons)button.onclick=()=>{
  const resume=Boolean(node)&&mode==='listen';
  stop(true);gen=+button.dataset.gen;
  offset=Math.min(offset,duration());
  showIdle();showGen();
  if(resume&&offset<duration())play();
};
let resumeAfterSeek=false;
$('#seek').oninput=event=>{
  const next=Number(event.target.value);
  resumeAfterSeek ||= Boolean(node)&&mode==='listen';
  stop();offset=Math.min(duration(),next);showIdle();
};
$('#seek').onchange=()=>{
  if(resumeAfterSeek&&offset<duration())play();
  resumeAfterSeek=false;
};
$('#compare').onclick=()=>{
  const active=Boolean(node)&&mode==='pair';
  stop(true);
  if(!active)play('pair');
};
$('#room').onchange=()=>render($('#room').value,desiredSource);
$('#local').onchange=event=>{
  const file=event.target.files[0];event.target.value='';if(!file)return;
  if(file.size>32*1024*1024){message('请选择小于 32 MiB 的 WAV。',true);return;}
  render($('#room').value,{name:file.name,bytes:file.arrayBuffer()});
};
$('#reset').onclick=()=>render($('#room').value,null);
$('#download').onclick=()=>{
  const gens=new Map([...series].map(([g,q])=>[g,q.samples])), audio=programme(gens,gen);
  const url=URL.createObjectURL(new Blob([encodeWav(audio)],{type:'audio/wav'}));
  const a=document.createElement('a');a.href=url;a.download='room-'+room+'-through-'+gen+'.wav';a.click();
  setTimeout(()=>URL.revokeObjectURL(url),2000);message('已导出 '+(audio.length/RATE).toFixed(2)+' 秒演出 · 16-bit PCM WAV');
};
for(const el of document.querySelectorAll('[data-hz]'))el.style.top=frequencyY(+el.dataset.hz)*100+'%';
render(room,null);
