'use strict';
const {RATE, FRAMES, MODES, defaultBeats, checkBeats, channels, note, render, wav} = EarLoom;
const $ = id => document.getElementById(id);
const names = {stereo:'双耳合听', swap:'左右互换', left:'左耳独奏', right:'右耳独奏'};
const key = 'ear-loom.score.1';
const fresh = () => ({format:'ear-loom/1', beats:defaultBeats(), mode:'stereo', selected:0, records:[]});
const signature = (beats, mode) => JSON.stringify([beats,mode]);
const report = msg => { $('status').textContent = msg; };
let model = fresh();
function validate(input) {
  if (!input || input.format !== 'ear-loom/1' || !MODES.includes(input.mode) ||
      !Number.isInteger(input.selected) || input.selected < 0 || input.selected > 7 ||
      !Array.isArray(input.records) || input.records.length > 100) throw Error('织谱格式无效');
  const records = input.records.map(r => {
    if (!r || !MODES.includes(r.mode) || ![r.left,r.right].every(x => typeof x === 'string' && x.length <= 2000)) throw Error('手记格式无效');
    return {beats:checkBeats(r.beats),mode:r.mode,left:r.left,right:r.right};
  });
  if (new Set(records.map(r=>signature(r.beats,r.mode))).size !== records.length) throw Error('手记条件重复');
  return {format:input.format,beats:checkBeats(input.beats),selected:input.selected,mode:input.mode,records};
}
try {
  const saved = localStorage.getItem(key);
  if (saved) { model = validate(JSON.parse(saved)); report('已恢复本地织谱'); }
} catch { report('本地织谱无法读取，可打开 JSON 备份'); }
function persist() {
  try { localStorage.setItem(key, JSON.stringify(model)); report('已保存到本机'); }
  catch { report('本机保存失败，请下载织谱 JSON'); }
}
function currentRecord() {
  const current = signature(model.beats,model.mode);
  return model.records.find(r => signature(r.beats,r.mode) === current);
}
let audio, source, playing = false, ticket = 0, started = 0, frame = 0;
const beatButtons = [], modeButtons = [];
function playStyle() {
  $('play').setAttribute('aria-pressed',String(playing));
  $('playIcon').textContent = playing ? '■' : '▶';
  $('playLabel').textContent = playing ? '停止试听' : '循环试听';
}
function stop() {
  ticket++;
  if (source) { source.stop(); source.disconnect(); source = null; }
  cancelAnimationFrame(frame);
  playing = false;
  beatButtons.forEach(b=>b.classList.remove('playing'));
  playStyle();
}
function cursor() {
  if (!playing) return;
  const i = Math.floor(Math.max(0,audio.currentTime-started)*4) % 8;
  beatButtons.forEach((b,j)=>b.classList.toggle('playing',i===j));
  frame = requestAnimationFrame(cursor);
}
async function play() {
  stop();
  $('checkAudio').pause();
  const request = ticket;
  try {
    audio ??= new AudioContext();
    await audio.resume();
    if (request !== ticket) return;
    const pcm = render(model.beats,model.mode);
    const buffer = audio.createBuffer(2, pcm.length/2, RATE);
    for (let ch = 0; ch < 2; ch++) {
      const channel = buffer.getChannelData(ch);
      for (let n=0; n<channel.length; n++) channel[n] = pcm[n*2+ch]/32768;
    }
    source = audio.createBufferSource();
    source.buffer=buffer; source.loop=true; source.connect(audio.destination);
    started=audio.currentTime; source.start(started); playing=true;
    playStyle(); cursor();
  } catch (error) { stop(); report('试听启动失败：'+error.message); }
}
$('play').onclick = () => playing ? stop() : play();
const scoreIsHidden = () => document.documentElement.classList.contains('listen-first');
function showScoreState() {
  $('toggleScore').setAttribute('aria-expanded',String(!scoreIsHidden()));
  $('toggleScore').textContent=scoreIsHidden() ? '展开谱面' : '收起谱面';
}
$('toggleScore').onclick=()=>{
  document.documentElement.classList.toggle('listen-first');
  showScoreState();
  const url=new URL(location.href);
  if(scoreIsHidden()) url.searchParams.set('listen','1');
  else url.searchParams.delete('listen');
  history.replaceState(null,'',url);
  if(!scoreIsHidden()) draw();
};
$('checkAudio').onplay=stop;
$('checkPanel').ontoggle=()=>{
  if(!$('checkPanel').open) {
    $('checkAudio').pause();
    $('checkAudio').currentTime=0;
  }
};
showScoreState();
window.addEventListener('pagehide',stop);
function draw() {
  if (scoreIsHidden()) return;
  const svg = $('chart');
  const w = Math.max(240,svg.clientWidth), h=svg.clientHeight;
  const left = window.matchMedia('(max-width:650px)').matches ? 30 : 43;
  const step=(w-left)/8, col=i=>left+(i+.5)*step;
  const pairs=model.beats.map(b=>channels(b,model.mode));
  const notes=model.beats.flatMap(b=>[b.a,b.b]);
  const lo=Math.floor(Math.min(...notes)/3)*3, hi=Math.max(lo+6,Math.ceil(Math.max(...notes)/3)*3);
  const y=n=>h-21-(h-42)*(n-lo)/(hi-lo);
  const selected=model.selected;
  let html='<title>当前听法下的左右耳音高，按下方拍号编辑</title>';
  html += '<rect fill="#efede1" x="'+(left+step*selected)+'" y="0" width="'+step+'" height="'+h+'"/>';
  for (let n=lo;n<=hi;n+=3) {
    html+='<path class="gridline" d="M'+left+' '+y(n)+'H'+w+'"/><text class="axislabel" y="'+(y(n)+3)+'" x="1">'+note(n)+'</text>';
  }
  for(let i=0;i<8;i++) html+='<path stroke="#e4e2d9" stroke-dasharray="2 4" d="M'+col(i)+' 0V'+h+'"/>';
  let strokes = '', markers = '';
  for (const ear of [0,1]) {
    if (pairs[0][ear]===null) continue;
    const color=ear===0?'#ad442d':'#34638a';
    const points=pairs.map((p,i)=>col(i)+','+y(p[ear])).join(' ');
    strokes+='<polyline fill="none" stroke="'+color+'" stroke-width="2.8" '+(ear?'stroke-dasharray="6 4"':'')+' points="'+points+'"/>';
    pairs.forEach((p,i)=>{
      const pitch=p[ear], x=col(i), yy=y(pitch);
      const other=p[1-ear], unison=pitch===other;
      if (ear===1) {
        const half=unison ? 2.5 : 3.7;
        markers+='<rect x="'+(x-half)+'" y="'+(yy-half)+'" width="'+(2*half)+'" height="'+(2*half)+'" fill="'+color+'" transform="rotate(45 '+x+' '+yy+')"/>';
      } else if (unison) {
        markers+='<circle cx="'+x+'" cy="'+yy+'" r="6.6" stroke="'+color+'" stroke-width="2.5" fill="var(--sheet)"/>';
      } else {
        markers+='<circle cx="'+x+'" cy="'+yy+'" r="4.4" fill="'+color+'"/>';
      }
      const above=other===null||pitch>other||(unison&&ear===0);
      const labelOffset=above ? (unison ? -11 : -8) : (unison ? 18 : 16);
      markers+='<text text-anchor="middle" class="pitchlabel" fill="'+color+'" x="'+x+'" y="'+(yy+labelOffset)+'">'+note(pitch)+'</text>';
    });
  }
  svg.setAttribute('viewBox','0 0 '+w+' '+h); svg.innerHTML=html+strokes+markers;
}
function refreshHistory() {
  const history=$('history'), prior=history.value;
  history.replaceChildren();
  model.records.forEach((r,i)=>{
    const title=[r.left,r.right].filter(Boolean).join(' / ');
    history.add(new Option((i+1)+' · '+names[r.mode]+' · '+title.slice(0,24),String(i)));
  });
  if(prior && Number(prior)<model.records.length) history.value=prior;
  $('historyBox').hidden = !model.records.length;
}
function refresh() {
  const i=model.selected, beat=model.beats[i], pair=channels(beat,model.mode);
  ['legendLeft','legendRight'].forEach((id,side)=>{
    const silent=pair[side]===null;
    $(id).classList.toggle('muted-ear',silent);
    $(id).querySelector('.mute').textContent=silent ? '静音' : '';
  });
  $('beatNo').textContent=String(i+1).padStart(2,'0');
  $('a').value=String(beat.a); $('b').value=String(beat.b); $('route').value=String(beat.reverse);
  beatButtons.forEach((btn,j)=>{
    const p=channels(model.beats[j],model.mode);
    btn.setAttribute('aria-pressed',String(j===i));
    btn.setAttribute('aria-label','第 '+(j+1)+' 拍，左耳 '+(p[0]===null?'静音':note(p[0]))+'，右耳 '+(p[1]===null?'静音':note(p[1])));
  });
  modeButtons.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.mode===model.mode)));
  $('chartCaption').textContent=names[model.mode]+' · 第 '+(i+1)+' 拍　左 '+(pair[0]===null?'静音':note(pair[0]))+' / 右 '+(pair[1]===null?'静音':note(pair[1]));
  const record=currentRecord();
  $('leftNote').value=record?.left??''; $('rightNote').value=record?.right??'';
  refreshHistory(); draw();
}
function changed(restart) {
  if (restart && playing) play();
  refresh(); persist();
}
for (const id of ['a','b']) {
  for(let n=48;n<=84;n++) $(id).add(new Option(note(n),String(n)));
  $(id).onchange=()=>{model.beats[model.selected][id]=Number($(id).value);changed(true);};
}
$('route').onchange=()=>{model.beats[model.selected].reverse=$('route').value==='true';changed(true);};
for(let i=0;i<8;i++) {
  const btn=document.createElement('button'); btn.textContent=String(i+1).padStart(2,'0');
  btn.onclick=()=>{model.selected=i;changed(false);};
  beatButtons.push(btn); $('beatButtons').append(btn);
}
$('chart').onclick=e=>{
  const rect=$('chart').getBoundingClientRect(),left=window.matchMedia('(max-width:650px)').matches?30:43;
  const i=Math.floor((e.clientX-rect.left-left)/((rect.width-left)/8));
  if(i>=0&&i<8){model.selected=i;changed(false);}
};
for (const mode of MODES) {
  const btn=document.createElement('button');btn.dataset.mode=mode;btn.textContent=names[mode];
  btn.onclick=()=>{model.mode=mode;changed(true);};
  modeButtons.push(btn);$('modes').append(btn);
}
function updateRecord() {
  let rec=currentRecord();
  if (!rec) {
    if(model.records.length>=100){refresh();report('已保存 100 条手记，请先清空一条旧手记');return;}
    rec={beats:checkBeats(model.beats),mode:model.mode,left:'',right:''};model.records.push(rec);
  }
  rec.left=$('leftNote').value;rec.right=$('rightNote').value;
  if(!rec.left&&!rec.right) model.records.splice(model.records.indexOf(rec),1);
  refreshHistory();persist();
}
$('leftNote').oninput=updateRecord; $('rightNote').oninput=updateRecord;
$('recall').onclick=()=>{
  const rec=model.records[Number($('history').value)]; if(!rec)return;
  stop();model.beats=checkBeats(rec.beats);model.mode=rec.mode;changed(false);
};
function download(blob,name) {
  const url=URL.createObjectURL(blob),a=document.createElement('a');
  a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
}
$('downloadWav').onclick=()=>download(new Blob([wav(render(model.beats,model.mode))],{type:'audio/wav'}),'ear-loom-'+model.mode+'.wav');
$('save').onclick=()=>download(new Blob([JSON.stringify(model,null,2)],{type:'application/json'}),'ear-loom.json');
$('open').onclick=()=>$('file').click();
$('file').onchange=async()=>{
  const f=$('file').files[0];if(!f)return;
  try {
    if(f.size>2400000)throw Error('文件过大');
    const loaded=validate(JSON.parse(await f.text()));
    stop();model=loaded;changed(false);
  } catch(error){report('打开失败，保留当前织谱：'+error.message);}
  $('file').value='';
};
new ResizeObserver(draw).observe($('chart'));
refresh(); playStyle();
