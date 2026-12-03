import {canonical,deal,duration,groupNames,judge,motif,numerals,samples,serial,voices} from './core.mjs';
const $=s=>document.querySelector(s);
const storageKey='fiveIncenses.gallery.v1';
function readShelf(){
  try{
    const raw=JSON.parse(localStorage.getItem(storageKey)||'[]');
    if(!Array.isArray(raw)) return [];
    return raw.filter(x=>x && typeof x.id==='string' && typeof x.date==='string' && Array.isArray(x.rounds) && x.rounds.length===3 && x.rounds.every(r=>r && Array.isArray(r.truth) && r.truth.length===5 && r.truth.every(v=>Number.isInteger(v)&&v>=0&&v<5) && Number.isInteger(r.score)&&r.score>=0&&r.score<=10));
  }catch{return []}
}
let library=readShelf(),round=0,truth=deal(0),guess=Array(5).fill(null),heard=new Set(),result=null;
let history=[],seat=crypto.randomUUID(),silent=false,running=false,active=-1,context,source,token=0;
let queue=[],paused=false,finished=false,notice='',pairIndex=0;
const buffers=new Map();
const format=n=>String(n).padStart(2,'0');
const labelSet=a=>canonical(a).map(x=>groupNames[x]).join(' ');
const marks=a=>a.map(x=>groupNames[x]).join(' ');
function etching() {
  const lines=[];
  for(let k=0;k<63;k++){
    const path=[];
    for(let i=0;i<=196;i++){
      const t=i/196,u=k/62,x=8+t*544;
      const bend=Math.sin(2.3*Math.PI*t-.72+u*1.45)+.47*Math.sin(4.7*Math.PI*t+u*2.3);
      const y=98+(u-.5)*87+Math.pow(Math.sin(t*Math.PI),.8)*36*bend+8*Math.sin(8*t+2*u);
      path.push((i?'L':'M')+x.toFixed(1)+' '+y.toFixed(1));
    }
    lines.push('<path d="'+path.join(' ')+'" stroke="'+(k%9===0?'#e6d6a0':'#94af89')+'" opacity="'+(.34+.30*Math.sin(k/9)**2)+'"/>');
  }
  $('#art').innerHTML='<svg viewBox="0 0 562 192" preserveAspectRatio="xMidYMid meet" fill="none" stroke-width=".8">'+lines.join('')+'</svg>';
}
function readout() {
  $('#positions').querySelectorAll('button').forEach((b,i)=>{
    b.setAttribute('aria-pressed',i===active);b.dataset.heard=heard.has(i);
    b.setAttribute('aria-label', '试听第'+numerals[i]+'声'+(heard.has(i)?'，已听':''));
  });
  $('#play').textContent=running?'Ⅱ　暂停':paused?'▶　继续试听':'▶　依次试听';
  $('#modeLabel').textContent=silent?'无声节奏':'有声';
  $('#mode').textContent=silent?'切换有声':'切换无声';
  $('#mode').setAttribute('aria-pressed',silent);
  if(!result){
    const total=guess.filter(x=>x!==null).length;
    $('#reveal').disabled=total<5||heard.size<5;
    $('#progress').textContent='已听 '+heard.size+'/5　·　已记 '+total+'/5';
  }
}
function cancel(clear=true) {
  ++token;running=false;active=-1;
  if(source){try{source.stop()}catch{}source=null}
  if(clear){queue=[];paused=false}
  $('#cue').textContent='';
}
async function readyAudio(){
  if(!context) context=new (window.AudioContext||window.webkitAudioContext)();
  if(context.state!=='running') await context.resume();
  if(context.state!=='running') throw Error('audio unavailable');
}
async function run(picks) {
  cancel();const ticket=token;queue=picks.slice();running=true;readout();
  if(!silent){
    try{await readyAudio()}catch{
      if(ticket!==token)return;
      cancel();$('#cue').textContent='声音未能启动，可切换无声节奏。';readout();return;
    }
  }
  while(ticket===token && queue.length) {
    active=queue[0];const id=truth[active];
    $('#cue').textContent='第'+numerals[active]+'声'+(silent?'　'+voices[id].shape+'　'+'●'.repeat(voices[id].pulses):'');
    if(!silent){
      if(!buffers.has(id)){
        const samplesOut=samples(id,context.sampleRate);
        const buf=context.createBuffer(1,samplesOut.length,context.sampleRate);
        buf.copyToChannel(samplesOut,0);buffers.set(id,buf);
      }
      source=context.createBufferSource();source.buffer=buffers.get(id);
      source.connect(context.destination);source.start();
    }
    readout();
    await new Promise(r=>setTimeout(r,duration*1000+40));
    if(ticket!==token)return;
    heard.add(active);queue.shift();active=-1;source=null;
    $('#cue').textContent='';readout();
    if(queue.length) await new Promise(r=>setTimeout(r,180));
  }
  if(ticket===token){running=false;readout()}
}
function togglePlay() {
  if(running){
    cancel(false);paused=queue.length>0;readout();return;
  }
  run(paused?queue:[0,1,2,3,4]);
}
function sheet(){
  $('#roundline').textContent='第 '+numerals[round]+' 札 / 共三札';
  $('#positions').innerHTML=numerals.map((n,i)=>'<button data-i="'+i+'">'+n+'</button>').join('');
  $('#positions').querySelectorAll('button').forEach((b,i)=>b.onclick=()=>run([i]));
  $('#sheet').innerHTML='<div class="labels">'+numerals.map((n,i)=>'<label>第'+n+'声<select aria-label="第'+n+'声组标" data-pos="'+i+'"><option value="">—</option>'+groupNames.map((v,g)=>'<option value="'+g+'">'+v+'</option>').join('')+'</select></label>').join('')+'</div><span class="progress" id="progress" aria-live="polite"></span><button class="submit" id="reveal">翻札核对　→</button>';
  $('#sheet').querySelectorAll('select').forEach((s,i)=>s.onchange=()=>{guess[i]=s.value===''?null:Number(s.value);readout()});
  $('#reveal').onclick=reveal;
  $('#instruction').textContent='为每声选一个组标。相同音色用同一个字。';
  $('#atitle').textContent='记下同音';$('#review').innerHTML='';$('#session').innerHTML='';
  readout();
}
function figure(title,a,letters){
  return '<figure><figcaption>'+title+'</figcaption>'+motif(a)+'<small>'+letters+'</small></figure>';
}
function showPair(){
  const pair=result.errors[pairIndex];const box=$('#pairRow');
  if(!pair){box.innerHTML='';return}
  const [i,j]=pair;
  box.innerHTML='<p class="compact">第'+numerals[i]+'与第'+numerals[j]+'声实际'+(truth[i]===truth[j]?'相同':'不同')+'，你记成'+(guess[i]===guess[j]?'同组':'两组')+'。</p><button class="minor" id="compare">重听这两声</button>'+(result.errors.length>1?'<button class="minor" id="other">换一对（'+(pairIndex+1)+'/'+result.errors.length+'）</button>':'');
  $('#compare').onclick=()=>run([i,j]);
  if($('#other'))$('#other').onclick=()=>{cancel();readout();pairIndex=(pairIndex+1)%result.errors.length;showPair()};
}
function reveal(){
  if(heard.size<5 || guess.includes(null) || result)return;
  cancel();result=judge(truth,guess);pairIndex=0;history.push({truth:truth.slice(),score:result.score});
  $('#sheet').innerHTML='';
  $('#atitle').textContent=result.score===10?'同纹合札':'比对两纹';
  $('#instruction').textContent='五柱从左向右读，柱顶横线连接同组位置。';
  $('#review').innerHTML='<div class="pair">'+figure('你的分组',guess,marks(guess))+figure('本札原纹',truth,labelSet(truth))+'</div><p class="score">十对关系中答对 '+result.score+' 对</p><div id="pairRow"></div><button class="submit" id="next">'+(round===2?'收起三札':'下一札')+'　→</button>';
  showPair();readout();$('#next').onclick=next;$('#next').focus({preventScroll:true});
}
function prints(rows){
  return '<div class="results">'+rows.map(r=>'<div class="print">'+motif(r.truth)+'<small>纹 '+format(serial(r.truth))+' · '+r.score+'/10</small></div>').join('')+'</div>';
}
function next(){
  cancel();
  if(round<2){
    round++;truth=deal(round,history.map(r=>serial(r.truth)));heard.clear();guess=Array(5).fill(null);result=null;sheet();$('#play').focus({preventScroll:true});return;
  }
  finished=true;$('.spread').hidden=true;$('.spread').style.display='none';$('#roundline').textContent='三札已成';summary();
}
function summary(){
  const saved=library.some(x=>x.id===seat);
  $('#session').innerHTML='<span class="kicker">SESSION PRINT</span><h2>三札折帖</h2><p>本席答对 '+history.reduce((a,b)=>a+b.score,0)+' / 30 对关系。</p>'+prints(history)+'<button class="submit" id="save" '+(saved?'disabled':'')+'>'+(saved?'已入收藏':'收入收藏')+'</button> <button class="minor" id="export">导出 SVG</button><button class="minor" id="restart">另开一席</button><p role="status" class="compact" id="notice"></p>';
  $('#notice').textContent=notice;
  $('#save').onclick=()=>{
    const row={id:seat,date:new Date().toISOString().slice(0,10),rounds:history};const nextLibrary=readShelf().filter(x=>x.id!==seat).concat(row);
    try{localStorage.setItem(storageKey,JSON.stringify(nextLibrary));library=nextLibrary;$('#count').textContent=library.length;notice='折帖已保存在本浏览器。'}catch{notice='浏览器无法保存。你仍可导出 SVG。'}
    summary();
  };
  $('#export').onclick=()=>download(history);$('#restart').onclick=restart;
}
function download(rows){
  const content=rows.map((r,i)=>'<g transform="translate('+(34+166*i)+' 82)"><text y="0">第'+numerals[i]+'札 · 纹 '+format(serial(r.truth))+'</text><g transform="translate(0 14)">'+motif(r.truth,'#234136').replace('<svg ','<svg width="138" height="85" ')+'</g><text y="125">'+labelSet(r.truth)+'</text><text y="149">'+r.score+' / 10 对</text></g>').join('');
  const xml='<svg xmlns="http://www.w3.org/2000/svg" width="550" height="266" viewBox="0 0 550 266"><title>五缕香札 · 三札折帖</title><rect width="550" height="266" fill="#f4f0e5"/><g fill="#234136" font-family="serif"><text x="34" y="43" font-size="26">五缕香札 · 三札折帖</text>'+content+'</g></svg>';
  const link=document.createElement('a');link.href=URL.createObjectURL(new Blob([xml],{type:'image/svg+xml'}));link.download='五缕香札-三札折帖.svg';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),3000);
}
function restart(){
  cancel();round=0;truth=deal(0);guess=Array(5).fill(null);heard.clear();result=null;history=[];seat=crypto.randomUUID();finished=false;notice='';$('.spread').hidden=false;$('.spread').style.display='';sheet();
}
function navigate(shelf){
  cancel();readout();$('#shelf').hidden=!shelf;$('#playView').hidden=shelf;$('#roundline').hidden=shelf;
  $('#toShelf').setAttribute('aria-current',shelf?'page':'false');$('#toGame').setAttribute('aria-current',shelf?'false':'page');
  if(!shelf)return;
  library=readShelf();$('#count').textContent=library.length;
  $('#shelf').innerHTML='<span class="kicker">PRINT ARCHIVE</span><h2>我的折帖</h2>'+(library.length?'':'<p>收藏尚空。完成一席三札后，即可收下自己的折帖。</p>')+library.slice().reverse().map((x,i)=>'<article class="shelfItem"><h3>折帖 '+format(library.length-i)+'</h3><p class="date"></p>'+prints(x.rounds)+'<button class="minor">导出 SVG</button></article>').join('');
  $('#shelf').querySelectorAll('article').forEach((el,i)=>{const x=library[library.length-i-1];el.querySelector('.date').textContent=x.date;el.querySelector('button').onclick=()=>download(x.rounds)});
}
$('#play').onclick=togglePlay;
$('#mode').onclick=()=>{cancel();silent=!silent;readout()};
$('#toShelf').onclick=()=>navigate(true);$('#toGame').onclick=()=>navigate(false);$('.brand').onclick=()=>navigate(false);
$('#rules').onclick=()=>{cancel();readout();$('#help').showModal()};$('#closeHelp').onclick=()=>$('#help').close();
document.addEventListener('visibilitychange',()=>{if(document.hidden && running){cancel(false);paused=queue.length>0;readout()}});
$('#count').textContent=library.length;etching();sheet();
