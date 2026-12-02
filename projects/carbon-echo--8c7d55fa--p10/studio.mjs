import {W,H,layers,inks,blank,sample,loadFolio,pressureFor,paint,grain,MAX_STROKES,MAX_POINTS,MAX_PER_STROKE} from './engine.mjs';
const $=id=>document.getElementById(id), clamp=(n,lo,hi)=>Math.max(lo,Math.min(n,hi));
const key='carbon-echo.folio.1';
let folio=sample(), viewed=0, penInk=0, undoPile=[], input=null, playback=null, raf=0;
let comparing=false;
let message='示例《潮褶》已上纸，可直接续画。';
const keyboardPoint=[W/2,H/2];
try {
  const raw=localStorage.getItem(key);
  if(raw){const old=JSON.parse(raw);folio=loadFolio(JSON.stringify(old.folio));
    viewed=Number.isInteger(old.viewed)?clamp(old.viewed,0,3):0;
    message='已恢复本机画稿。';}
} catch{message='无法读取本机草稿。当前展示《潮褶》，可打开已保存的 JSON。';}
const stage=$('sheet'), screen=stage.getContext('2d');
const banks=[],minis=[],plateButtons=[];
const status=msg=>{$('status').textContent=msg;};
function store(msg){
  try {localStorage.setItem(key,JSON.stringify({folio,viewed}));if(msg)status(msg);}
  catch{status('本机存储不可用。请点「保存画稿」下载 JSON。');}
}
function syncControls(){
  $('title').value=folio.title;$('papertitle').textContent=folio.title;
  $('drift').value=folio.drift;$('dvalue').textContent=folio.drift+' px';
  $('undo').disabled=!folio.strokes.length||!!playback;
  $('redo').disabled=!undoPile.length||!!playback;
  $('play').disabled=!folio.strokes.length;
  $('export').disabled=!!playback;
  $('count').textContent=folio.strokes.length+' 笔';
}
for(const [layer,name] of layers.entries()){
  const bank=document.createElement('canvas');bank.width=W;bank.height=H;banks.push(bank.getContext('2d'));
  const b=document.createElement('button');b.className='plate';b.setAttribute('aria-label','查看'+name);
  const c=document.createElement('canvas');c.width=192;c.height=112;c.setAttribute('aria-hidden','true');
  const label=document.createElement('strong');label.textContent=name;
  const id=document.createElement('span');id.className='layerid';id.textContent='0'+(layer+1);
  b.append(c,label,id);$('plates').append(b);minis.push(c.getContext('2d'));plateButtons.push(b);
  b.onclick=()=>{if(input)cancelInput();viewed=layer;present();store();};
}
for(const [i,ink] of inks.entries()){
  const b=document.createElement('button');b.className='swatch';b.setAttribute('aria-label',['碳蓝','赭红','石墨'][i]);
  b.setAttribute('aria-pressed',String(i===0));b.style.setProperty('--pigment',ink);
  b.append(document.createElement('i'));$('inks').append(b);
  b.onclick=()=>{penInk=i;[...$('inks').children].forEach((x,j)=>x.setAttribute('aria-pressed',String(i===j)));};
}
function present(){
  screen.clearRect(0,0,W,H);screen.drawImage(banks[viewed].canvas,0,0);
  if(viewed===0)comparing=false;
  $('compare').hidden=viewed===0;
  $('compare').setAttribute('aria-pressed',String(comparing));
  $('comparison').hidden=!comparing;$('divider').hidden=!comparing;
  if(comparing){
    const ratio=Number($('split').value)/100;
    screen.save();screen.beginPath();screen.rect(0,0,W*ratio,H);screen.clip();
    screen.clearRect(0,0,W,H);screen.drawImage(banks[0].canvas,0,0);screen.restore();
    $('divider').style.left=ratio*100+'%';$('splitname').textContent='左原稿 / 右'+layers[viewed];
  }
  for(let i=0;i<4;i++){
    const c=minis[i];c.clearRect(0,0,c.canvas.width,c.canvas.height);c.drawImage(banks[i].canvas,0,0,c.canvas.width,c.canvas.height);
    plateButtons[i].classList.toggle('active',i===viewed);plateButtons[i].setAttribute('aria-pressed',String(i===viewed));
  }
  $('sheetname').textContent=layers[viewed];$('edition').textContent='0'+(viewed+1)+' / 04';
}
$('compare').onclick=()=>{if(input)cancelInput();comparing=!comparing;present();status(comparing?'移动对照线，可对读同一笔在上下层的印痕。':'已结束对照，可继续落笔。');};
$('split').oninput=present;
function paintIndex(stroke,i){
  for(let j=stroke.origin;j<4;j++)paint(banks[j],stroke,j,folio.drift,i);
}
function wipe(){banks.forEach(ctx=>ctx.clearRect(0,0,W,H));}
function full(){
  wipe();for(const stroke of folio.strokes)for(let i=0;i<stroke.points.length;i++)paintIndex(stroke,i);
  present();syncControls();
}
function nextSeed(){
  const nums=new Uint32Array(1);crypto.getRandomValues(nums);return nums[0];
}
function totalPoints(){return folio.strokes.reduce((n,s)=>n+s.points.length,0);}
function cancelInput(){if(!input)return;input=null;full();status('已取消当前笔画。');}
function addPoint(x,y,p){
  if(!input)return;
  const s=input.stroke, prior=s.points.at(-1);
  const round=n=>Math.round(n*1000)/1000;
  const target=[clamp(x,0,W),clamp(y,0,H),clamp(p,0,1)];
  const distance=prior?Math.hypot(prior[0]-target[0],prior[1]-target[1]):0;
  if(prior && distance<1 && Math.abs(prior[2]-target[2])<.02)return;
  // Stamp by distance, so slow hardware does not create page-long grain gaps.
  const steps=Math.max(1,Math.ceil(distance/4));
  for(let i=1;i<=steps;i++){
    if(s.points.length>=input.limit){input.truncated=true;return;}
    const t=i/steps;
    s.points.push(target.map((v,j)=>round(prior?prior[j]+(v-prior[j])*t:v)));
    paintIndex(s,s.points.length-1);
  }
}
function begin(id){
  if(comparing){status('当前在对照印版，关闭「原稿对照」后即可落笔。');return false;}
  if(playback||input)return false;
  const remaining=MAX_POINTS-totalPoints();
  if(folio.strokes.length>=MAX_STROKES || !remaining){status('纸组已满。保存画稿后可另开新纸组。');return false;}
  const origin=Number($('origin').value);
  if(viewed<origin){viewed=origin;present();}
  input={id,sensitive:false,limit:Math.min(MAX_PER_STROKE,remaining),stroke:{
    seed:(grain(folio.seed,folio.strokes.length,origin,0)*4294967296)>>>0,origin,ink:penInk,width:Number($('width').value),points:[]}};
  return true;
}
function finish(){
  if(!input)return;
  const {stroke,truncated}=input;input=null;
  if(stroke.points.length){folio.strokes.push(stroke);undoPile=[];}
  syncControls();present();store(truncated?'单笔已达采样上限，已保存。可继续落下一笔。':'笔画已保存在本机。');
}
function pointerPoint(e){
  if(!input)return;
  const area=stage.getBoundingClientRect(),raw=e.pressure;
  if(e.pointerType!=='mouse' && raw>0 && raw!==.5)input.sensitive=true;
  const pressure=pressureFor(e.pointerType,raw,Number($('pressure').value)/100,input.sensitive);
  addPoint((e.clientX-area.left)*W/area.width,(e.clientY-area.top)*H/area.height,pressure);
}
stage.onpointerdown=e=>{
  if(e.button!==0||!e.isPrimary||!begin(e.pointerId))return;
  e.preventDefault();stage.focus({preventScroll:true});$('cursor').hidden=true;
  stage.setPointerCapture(e.pointerId);pointerPoint(e);present();
};
stage.onpointermove=e=>{
  if(!input||input.id!==e.pointerId)return;
  const events=e.getCoalescedEvents?.()||[];
  for(const ev of events)pointerPoint(ev);pointerPoint(e);present();
};
stage.onpointerup=e=>{if(input?.id===e.pointerId){if(input.stroke.points.length){const r=stage.getBoundingClientRect();
  addPoint((e.clientX-r.left)*W/r.width,(e.clientY-r.top)*H/r.height,input.stroke.points.at(-1)[2]);}finish();}};
stage.onpointercancel=stage.onlostpointercapture=e=>{if(input?.id===e.pointerId)cancelInput();};
function cursor(){
  $('cursor').hidden=false;$('cursor').style.left=keyboardPoint[0]/W*100+'%';$('cursor').style.top=keyboardPoint[1]/H*100+'%';
}
stage.onkeydown=e=>{
  if(playback)return;
  const moves={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]};
  if(e.key==='Escape'){cancelInput();return;}
  if(e.key===' '){
    e.preventDefault();if(e.repeat)return;
    if(input?.id==='keys'){finish();return;}
    if(begin('keys')){cursor();addPoint(...keyboardPoint,Number($('pressure').value)/100);present();}return;
  }
  if(!moves[e.key] || (input&&input.id!=='keys'))return;
  e.preventDefault();const step=e.shiftKey?24:6,delta=moves[e.key];
  [W,H].forEach((max,i)=>keyboardPoint[i]=clamp(keyboardPoint[i]+step*delta[i],0,max));
  cursor();if(input){addPoint(...keyboardPoint,Number($('pressure').value)/100);present();}
};
stage.onblur=()=>{if(input?.id==='keys')finish();$('cursor').hidden=true;};
function stopReplay(redraw=true){
  cancelAnimationFrame(raf);playback=null;$('play').textContent='▷ 重放';$('end').hidden=true;
  if(redraw)full();else syncControls();
}
function animate(now){
  if(!playback||playback.paused)return;
  const run=playback;run.credit+=(now-run.time)*run.rate;run.time=now;
  const n=Math.min(650,Math.floor(run.credit));run.credit-=n;
  for(let k=0;k<n && run.stroke<folio.strokes.length;k++){
    const s=folio.strokes[run.stroke];paintIndex(s,run.point++);if(run.point===s.points.length){run.point=0;run.stroke++;}
  }
  present();$('count').textContent=run.stroke+' / '+folio.strokes.length+' 笔';
  if(run.stroke===folio.strokes.length){stopReplay(false);status('重放完成，四层印版已复原。');}
  else raf=requestAnimationFrame(animate);
}
$('play').onclick=()=>{
  if(input)cancelInput();
  if(playback){
    playback.paused=!playback.paused;
    if(playback.paused){cancelAnimationFrame(raf);$('play').textContent='▷ 继续';status('已暂停，可切换纸层。');}
    else{playback.time=performance.now();$('play').textContent='Ⅱ 暂停';raf=requestAnimationFrame(animate);}return;
  }
  if(!folio.strokes.length)return;
  wipe();present();playback={stroke:0,point:0,credit:1,time:performance.now(),rate:Math.max(.04,totalPoints()/4000),paused:false};
  $('play').textContent='Ⅱ 暂停';$('end').hidden=false;syncControls();status('正在按笔序重放，可暂停或检视各层。');raf=requestAnimationFrame(animate);
};
$('end').onclick=()=>{stopReplay();status('已回到完成的印版。');};
$('undo').onclick=()=>{if(input)cancelInput();if(!folio.strokes.length)return;undoPile.push(folio.strokes.pop());full();store('已撤销上一笔。');};
$('redo').onclick=()=>{if(!undoPile.length)return;folio.strokes.push(undoPile.pop());full();store('已重做上一笔。');};
$('pressure').oninput=()=>{$('pvalue').textContent=$('pressure').value+'%';};
$('drift').oninput=()=>{if(input)cancelInput();if(playback)stopReplay(false);folio.drift=Number($('drift').value);full();store('已更新各联套准。');};
$('title').onchange=()=>{folio.title=$('title').value.trim()||'未题纸组';syncControls();store('纸组已重命名。');};
function download(blob,filename){
  const url=URL.createObjectURL(blob),link=document.createElement('a');
  link.href=url;link.download=filename;link.click();setTimeout(()=>URL.revokeObjectURL(url),30000);
}
const stem=()=>folio.title.replace(/[\\/:*?"<>|\u0000-\u001f]/g,'_').slice(0,60);
$('save').onclick=()=>{
  if(input)finish();download(new Blob([JSON.stringify(folio)],{type:'application/json'}),stem()+'.carbon.json');status('已生成可重开的 JSON 画稿。');
};
$('export').onclick=()=>{
  if(playback)return;if(input)finish();
  const target=viewed,name=stem()+'-0'+(target+1)+'.png';
  banks[target].canvas.toBlob(blob=>{if(blob){download(blob,name);status(layers[target]+'透明 PNG 已生成。');}else status('PNG 生成失败，请重试。');},'image/png');
};
let pending=null;
function replace(d){
  if(input)cancelInput();if(playback)stopReplay(false);
  folio=d;viewed=0;undoPile=[];$('origin').value='0';full();store('纸组《'+folio.title+'》已上纸。');
}
function requestReplace(d){
  if(!folio.strokes.length){replace(d);return;}pending=d;$('replace').returnValue='cancel';$('replace').showModal();
}
$('replace').onclose=()=>{const d=pending;pending=null;if(d&&$('replace').returnValue==='ok')replace(d);};
$('fresh').onclick=()=>requestReplace(blank(nextSeed()));
$('demo').onclick=()=>requestReplace(sample());
$('open').onclick=()=>$('file').click();
$('file').onchange=async()=>{
  const f=$('file').files[0];$('file').value='';if(!f)return;
  try{if(f.size>5000000)throw Error('画稿超过 5 MB');requestReplace(loadFolio(await f.text()));}
  catch(e){status('打开失败，当前画稿已保留。'+(e instanceof SyntaxError?'文件不是有效 JSON。':e.message));}
};
full();status(message);
