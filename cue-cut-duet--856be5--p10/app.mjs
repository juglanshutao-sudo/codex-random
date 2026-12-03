import {BEAT, LENGTH, RATE, angleDelta, clamp, composition, makeSample, position, render, segment, timbres, validate, wav} from './engine.mjs';
import {addPoint, flipGate, gateDifferences, phraseEdit, setMidpoint} from './performance.mjs';

const el = id => document.getElementById(id);
const status = message => { el('status').textContent = message; };
const samples = timbres.map((_,i) => makeSample(i));
const key = 'cue-cut-duet.v1';
let score = composition(), previous = null, beat = 0, needle = score.disc[0][1];
let context, monitor, initializing, source, session, free, heldGate = false, heldArrow = 0;
const gateInputs = new Set();
let looping = false, epoch = 0, frame = 0, lastTick = 0;
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const copy = s => structuredClone(s);

try {
  const saved = localStorage.getItem(key);
  if (saved) {
    score = validate(JSON.parse(saved));
    needle = score.disc[0][1];
    status('已恢复本机动作谱');
  }
} catch { status('本机存档无法读取，已载入示范曲'); }

async function audio() {
  if (!context) context = new AudioContext({latencyHint:'interactive'});
  if (context.state !== 'running') await context.resume();
  if (!initializing) {
    initializing = (async () => {
      if (!context.audioWorklet) throw Error('实时搓碟需要 localhost 或 HTTPS');
      await context.audioWorklet.addModule('./monitor.mjs');
      monitor = new AudioWorkletNode(context, 'needle-monitor', {numberOfInputs:0, numberOfOutputs:1, outputChannelCount:[1]});
      monitor.connect(context.destination);
    })().catch(error => { initializing = null; throw error; });
  }
  await initializing;
}

function persist() {
  try {
    localStorage.setItem(key, JSON.stringify(score));
    el('saveState').textContent = '✓ 已保存至本机';
  } catch { el('saveState').textContent = '本机空间不可写，请保存动作谱'; }
}
function commit(next, text) {
  try { next = validate(next); }
  catch (error) { status(error.message); return; }
  previous = copy(score);
  score = next;
  needle = score.disc[0][1];
  persist();
  status(text);
  refresh();
}
function stopSource() {
  if (source) {
    source.onended = null;
    try { source.stop(); } catch {}
    source.disconnect();
    source = null;
  }
}
function stop(text) {
  epoch++;
  stopSource();
  session = null;
  free = null;
  monitor?.port.postMessage({score:null});
  needle = score.disc[0][1];
  if (text) status(text);
  refresh();
}
function sampleMessage(id) { monitor.port.postMessage({sample:samples[id]}); }
function setLoop() {
  looping = !looping;
  el('loop').setAttribute('aria-pressed', String(looping));
  if (session?.mode === 'play' || session?.mode === 'previous') {
    if (!looping && source.loop) {
      const now=context.currentTime;
      const phase=(now-session.origin)%LENGTH;
      session.origin=now-phase;
      source.stop(now+LENGTH-phase);
    }
    // A fresh playback starts a new loop if a previous stop was scheduled.
    if (looping && !source.loop) { startPlayback(session.mode); return; }
    source.loop = looping;
  }
}
async function startPlayback(mode) {
  if (isRecording()) return;
  stop();
  const request = epoch;
  try {
    await audio();
    if (request !== epoch) return;
    const selection = mode === 'cut' ? cutSettings() : null;
    const s = selection ? validate(phraseEdit(score, selection)) : mode === 'previous' ? previous : score;
    if (!s) return;
    const start = selection ? selection.start * BEAT : mode === 'beat' ? beat * BEAT : 0;
    const duration = selection ? selection.length * BEAT : mode === 'beat' ? BEAT : LENGTH;
    const pcm = render(s, samples[s.sample], Math.round(start*RATE), Math.round(duration*RATE));
    const buffer = context.createBuffer(1, pcm.length, RATE);
    buffer.copyToChannel(pcm, 0);
    source = context.createBufferSource();
    source.buffer = buffer;
    source.loop = looping && !selection && mode !== 'beat';
    source.connect(context.destination);
    session = {mode, s, origin:context.currentTime, start, duration};
    source.onended = () => { if (request === epoch) stop('试听结束'); };
    source.start();
    status(selection ? '正在预听剪辑 · '+cutDescription(selection)+'，原谱仍可试听' : mode === 'previous' ? '正在试听修改前的乐句' : mode === 'beat' ? '正在试听第 '+(beat+1)+' 拍' : '正在播放八拍乐句');
    refresh();
  } catch (error) { stop('音频启动失败 · '+error.message); }
}
function isRecording() { return session?.mode === 'disc' || session?.mode === 'gate'; }
function recTime() { return clamp((context.currentTime-session.origin)/BEAT,0,8); }
function sendTrack() {
  if (isRecording()) monitor.port.postMessage({score:session.s,origin:session.origin});
  else if (free) monitor.port.postMessage({score:free.s,origin:free.origin});
}
async function record(track) {
  if (isRecording()) {
    if (session.mode === track) finishRecording();
    return;
  }
  stop();
  const request = epoch;
  try {
    await audio();
    if (request !== epoch) return;
    const s = copy(score);
    s[track] = [[0, track === 'disc' ? needle : Number(heldGate)]];
    session = {mode:track, s, origin:context.currentTime};
    sampleMessage(s.sample);
    sendTrack();
    const target = el(track === 'disc' ? 'disc' : 'gate');
    target.focus({preventScroll:true});
    if (matchMedia('(max-width:650px)').matches) el('disc').scrollIntoView({block:'center'});
    status(track === 'disc' ? '正在录盘位 · 拖动唱片，原音门照谱运行' : '正在录音门 · 按住 G 或红色音门，松开留白');
    refresh();
  } catch (error) { stop('录制启动失败 · '+error.message); }
}
function finishRecording() {
  const {mode,s} = session;
  if (mode === 'disc') {
    const points = s.disc;
    if (points.at(-1)[0] < 8) points.push([8,points.at(-1)[1]]);
  } else if (recTime()<8) {
    addPoint(s.gate,recTime(),0);
  }
  stop();
  commit(s, mode === 'disc' ? '盘位已录入 · 可试听、撤回或再录音门' : '音门已录入 · 可与上一版比较');
}
function gate(input, pressed) {
  if (pressed) gateInputs.add(input);
  else gateInputs.delete(input);
  const down = gateInputs.size > 0;
  if (heldGate === down) return;
  heldGate = down;
  el('gate').classList.toggle('down', down);
  el('gate').setAttribute('aria-pressed',String(down));
  if (session?.mode === 'gate') {
    addPoint(session.s.gate,recTime(),Number(down));
    sendTrack(); draw();
  } else if (free) {
    const time = freeTime();
    addPoint(free.s.gate, time, Number(down));
    sendTrack();
  }
}
function freeTime() {
  const time = (context.currentTime - free.origin) / BEAT;
  if (time < 8) return time;
  free.origin = context.currentTime;
  free.s = {disc:[[0, needle]], gate:[[0, Number(heldGate)]]};
  return 0;
}
function beginFree() {
  if (session || free) return;
  const request = epoch;
  audio().then(() => {
    if (request !== epoch || session || free) return;
    free = {s:{disc:[[0,needle]],gate:[[0,Number(heldGate)]]},origin:context.currentTime};
    sampleMessage(score.sample);
    sendTrack();
  }).catch(error => status('自由搓碟启动失败 · '+error.message));
}
function moveNeedle(value) {
  if (session && session.mode !== 'disc') return;
  needle = clamp(value);
  if (session) {
    addPoint(session.s.disc, recTime(), needle, true);
    sendTrack();
    draw();
  } else if (free) {
    const t = freeTime();
    addPoint(free.s.disc,t,needle,true);
    sendTrack();
  }
  showNeedle();
}
function showNeedle() {
  const percent = Math.round(needle*100);
  el('readout').textContent = String(percent).padStart(3,'0')+'%';
  el('disc').setAttribute('aria-valuenow',String(percent));
  el('disc').style.setProperty('--angle', (needle*320-25)+'deg');
}
let pointer;
function angle(e) {
  const r = el('disc').getBoundingClientRect();
  return Math.atan2(e.clientY-r.y-r.height/2,e.clientX-r.x-r.width/2);
}
el('disc').onpointerdown = e => {
  if (pointer || (session && session.mode !== 'disc')) return;
  e.preventDefault();
  el('disc').focus();
  el('disc').setPointerCapture(e.pointerId);
  pointer = {id:e.pointerId, angle:angle(e)};
  beginFree();
};
el('disc').onpointermove = e => {
  if (pointer?.id !== e.pointerId) return;
  const next = angle(e);
  moveNeedle(needle + angleDelta(next,pointer.angle)/(Math.PI*1.7));
  pointer.angle = next;
};
el('disc').onlostpointercapture = () => {pointer = null;};
el('gate').onpointerdown = e => {
  e.preventDefault(); el('gate').setPointerCapture(e.pointerId);
  gate('pointer-'+e.pointerId, true);
};
function releaseGatePointer(e) { gate('pointer-'+e.pointerId, false); }
el('gate').onpointerup = releaseGatePointer;
el('gate').onpointercancel = releaseGatePointer;
el('gate').onlostpointercapture = releaseGatePointer;
function keyGate(e) { return e.code === 'KeyG' || (e.target === el('gate') && ['Space','Enter'].includes(e.code)); }
document.onkeydown = e => {
  if (e.ctrlKey || e.metaKey || e.altKey || e.target.matches('select,input')) return;
  if (keyGate(e)) { e.preventDefault(); gate(e.code,true); return; }
  if (e.target === el('disc') && ['ArrowLeft','ArrowRight'].includes(e.key)) {
    e.preventDefault();
    heldArrow = e.key === 'ArrowRight' ? 1 : -1;
    beginFree();
  }
};
document.onkeyup = e => {
  if (gateInputs.has(e.code)) {e.preventDefault(); gate(e.code,false);}
  if (['ArrowLeft','ArrowRight'].includes(e.key)) heldArrow = 0;
};
function releaseInputs() {
  pointer = null;
  heldArrow = 0;
  for (const input of [...gateInputs]) gate(input, false);
  if (!session) {
    epoch++;
    free = null;
    monitor?.port.postMessage({score:null});
  }
}
window.addEventListener('blur', releaseInputs);
el('disc').addEventListener('blur', () => { heldArrow = 0; });
el('gate').addEventListener('blur', () => {
  for (const input of ['Space','Enter']) gate(input, false);
});
document.addEventListener('visibilitychange', () => {
  if (!document.hidden) return;
  releaseInputs();
  if (session) stop(isRecording() ? '页面离开，已取消本次录制' : '已停止播放');
});

function lane(id, s, time) {
  const canvas = el(id), w = canvas.clientWidth, h = canvas.clientHeight;
  const dpr = devicePixelRatio || 1;
  if (!w || !h) return;
  if (canvas.width !== Math.round(w*dpr) || canvas.height !== Math.round(h*dpr)) {
    canvas.width = Math.round(w*dpr); canvas.height = Math.round(h*dpr);
  }
  const c = canvas.getContext('2d');
  c.setTransform(dpr,0,0,dpr,0,0);
  c.clearRect(0,0,w,h);
  c.fillStyle = '#ffffff14';
  c.fillRect(beat*w/8,0,Number(el('cutLength').value)*w/8,h);
  c.strokeStyle = '#ffffff40'; c.lineWidth=1;
  c.beginPath();
  for (let i=0;i<=8;i++) {c.moveTo(i*w/8+.5,0); c.lineTo(i*w/8+.5,h);}
  c.stroke();
  if (id==='curve') {
    c.strokeStyle='#f4eecc'; c.lineWidth=2.4; c.lineJoin='round';
    c.beginPath();
    for (const [i,[t,v]] of s.disc.entries()) {
      const x=t*w/8, y=4+(1-v)*(h-8);
      if (i===0) c.moveTo(x,y); else c.lineTo(x,y);
    }
    c.stroke();
  } else {
    c.fillStyle='#ff9b77';
    s.gate.forEach(([t,v],i) => { if (v) c.fillRect(t*w/8,4,((s.gate[i+1]?.[0]??8)-t)*w/8,h-8); });
  }
  if (time!==null) {
    const x=clamp(time,0,8)*w/8;
    c.fillStyle='#fff'; c.fillRect(x-1,0,2,h);
  }
}
function currentBeat() {
  if (!session) return null;
  if (isRecording()) return recTime();
  const elapsed = Math.max(0,context.currentTime-session.origin);
  return (session.start + (source?.loop ? elapsed % session.duration : Math.min(elapsed,session.duration)))/BEAT;
}
function draw() {
  const s = session?.s ?? score, t=currentBeat();
  lane('curve',s,t); lane('bars',s,t);
  const current = t === null ? beat+1 : Math.min(8,Math.floor(t)+1);
  el('clock').textContent = String(current);
  if (isRecording()) el('liveBeat').textContent = current+' / 8 拍';
}
function refresh() {
  const rec = isRecording(), busy = !!session;
  el('liveTake').hidden = !rec;
  if (rec) el('liveLabel').textContent = session.mode === 'disc' ? '● 录盘位' : '● 录音门';
  el('sample').selectedIndex = score.sample;
  el('labelName').textContent = timbres[session?.s.sample ?? score.sample][0];
  el('play').textContent = busy && !rec ? '■ 停止试听' : '▶ 播放乐句';
  el('play').disabled = rec;
  el('loop').disabled = rec;
  el('undo').disabled = rec ? false : !previous;
  el('undo').textContent = rec ? '↶ 取消录制' : '↶ 撤回';
  el('compare').disabled = !previous || rec;
  for (const [id,track,name] of [['recDisc','disc','盘位'],['recGate','gate','音门']]) {
    el(id).textContent = session?.mode===track ? '■ 完成录制' : '● 录'+name;
    el(id).disabled = rec && session.mode!==track;
    el(id).classList.toggle('rec',session?.mode===track);
  }
  for (const id of ['sample','mid','editGate','audition','wav','json','import']) el(id).disabled = rec;
  updateCutEditor(rec);
  el('step').textContent = String(beat+1);
  el('mid').value = Math.round(position(score.disc,beat+.5)*100);
  el('midVal').textContent = el('mid').value+'%';
  [...el('beats').children].forEach((b,i) => {
    b.classList.toggle('selected',i===beat);
    b.setAttribute('aria-pressed',String(i===beat));
    b.disabled = rec;
  });
  el('versionDiff').hidden = !previous || rec;
  if (previous && !rec) {
    const changes = gateDifferences(previous.gate, score.gate);
    const beats = [...new Set(changes.map(c=>c.beat+1))];
    el('diffTitle').textContent = beats.length ? '与上一版相比 · 音门有变化的拍号：'+beats.join('、') : '与上一版相比 · 音门相同';
    const inBeat = changes.filter(c=>c.beat===beat);
    const percent = t => Number(((t-beat)*100).toFixed(2))+'%';
    const intervals = inBeat.map(({start, end, value}) => {
      const from = percent(start), to = percent(end);
      const direction = value ? '关→开' : '开→关';
      return from === to
        ? '约 '+from+' 处，不足 0.01% 拍长，'+direction
        : from+'–'+to+' '+direction;
    });
    el('diffTimes').textContent = '第 '+(beat+1)+' 拍：'+(intervals.join('；') || '开闭相同')+'。';
  }
  showNeedle(); draw();
}
function cutSettings() {
  return {start:beat, length:Number(el('cutLength').value), track:el('cutTrack').value,
    reverse:el('cutMode').value === 'reverse',
    source:el('cutMode').value === 'reverse' ? beat : Number(el('cutSource').value)};
}
function cutDescription({start, length}) {
  return length === 1 ? '第 '+(start+1)+' 拍' : '第 '+(start+1)+'–'+(start+length)+' 拍';
}
function updateCutEditor(rec) {
  const length = el('cutLength');
  for (const option of length.options) option.disabled = beat + Number(option.value) > 8;
  if (length.selectedOptions[0].disabled) length.value = String(Math.max(...[1,2,4,8].filter(n => beat+n <= 8)));
  const size = Number(length.value), from = el('cutSource');
  const selected = Number(from.value);
  from.replaceChildren(...Array.from({length:9-size}, (_,i) => new Option(cutDescription({start:i,length:size}), i)));
  from.value = String(Math.min(selected,8-size));
  const selection = cutSettings();
  el('sourceLabel').hidden = selection.reverse;
  el('cutRange').textContent = '选区 · '+cutDescription(selection);
  for (const id of ['cutLength','cutTrack','cutMode','cutSource','cutListen','cutApply']) el(id).disabled = rec;
  if (!selection.reverse && selection.source === beat) {
    el('cutApply').disabled = true;
    el('cutRange').textContent += ' · 请选择另一处来源';
  }
}
for (const id of ['cutLength','cutTrack','cutMode','cutSource']) el(id).onchange = () => {
  if (session?.mode === 'cut') stop();
  refresh();
};
el('cutListen').onclick = () => startPlayback('cut');
el('cutApply').onclick = () => {
  const selection = cutSettings();
  stop();
  commit(phraseEdit(score, selection), '已写入'+cutDescription(selection)+' · 可撤回或试听上一版');
};
for(let i=0;i<8;i++) {
  const b=document.createElement('button');
  b.textContent=i+1; b.setAttribute('aria-label','编辑第 '+(i+1)+' 拍');
  b.onclick=()=>{beat=i; refresh();}; el('beats').append(b);
}
el('play').onclick = () => session ? stop('已停止播放') : startPlayback('play');
el('loop').onclick=setLoop;
el('compare').onclick=()=>{el('versionDiff').open=true; startPlayback('previous');};
el('finishTake').onclick=()=>{if(isRecording()) finishRecording();};
el('recDisc').onclick=()=>record('disc');
el('recGate').onclick=()=>record('gate');
el('undo').onclick=()=>{
  if (isRecording()) {stop('已取消本次录制，原谱已保留'); return;}
  if (!previous) return;
  stop(); score=previous; previous=null; needle=score.disc[0][1]; persist();
  status('已撤回至修改前的乐句'); refresh();
};
el('sample').onchange=e=>{const id=e.target.selectedIndex; stop(); commit({...score,sample:id},'干音片已换为'+timbres[id][0]);};
el('editGate').onclick=()=>{stop(); commit({...score,gate:flipGate(score.gate,beat)},'已翻转第 '+(beat+1)+' 拍的音门');};
el('mid').oninput=e=>{el('midVal').textContent=e.target.value+'%';};
el('mid').onchange=e=>{const value=Number(e.target.value)/100; stop(); commit({...score,disc:setMidpoint(score.disc,beat,value)},'已改变第 '+(beat+1)+' 拍的盘位');};
el('audition').onclick=()=>startPlayback('beat');
function download(data,type,name) {
  const url=URL.createObjectURL(new Blob([data],{type}));
  const a=document.createElement('a'); a.href=url; a.download=name; a.click();
  setTimeout(()=>URL.revokeObjectURL(url),2000);
}
el('wav').onclick=()=>{download(wav(render(score,samples[score.sample])),'audio/wav','cue-cut-duet.wav'); status('WAV 已导出 · 单声道 32 kHz / 5 秒');};
el('json').onclick=()=>{download(JSON.stringify(score,null,2),'application/json','cue-cut-duet.json'); status('双轨动作谱已保存');};
el('import').onclick=()=>el('file').click();
el('file').onchange=async e=>{
  const file=e.target.files[0]; if (!file) return;
  try {
    if (file.size>512000) throw Error('文件超过 500 KB');
    const imported=validate(JSON.parse(await file.text()));
    if (isRecording()) throw Error('请先完成录制');
    stop(); commit(imported,'已打开动作谱 · 两轨可继续编辑');
  } catch(error) { status('打开失败，已保留原谱 · '+error.message); }
  e.target.value='';
};
new ResizeObserver(draw).observe(el('curve'));
function tick(now) {
  const delta=Math.min(.045,(now-lastTick)/1000);
  lastTick=now;
  if (heldArrow) moveNeedle(needle+heldArrow*delta*.85);
  if (session) {
    if (isRecording() && recTime()>=8) finishRecording();
    else {
      const t=currentBeat(), s=session.s;
      if (session.mode!=='disc') {
        needle=position(s.disc,t);
        if (!reduced.matches || frame%8===0) showNeedle();
      }
      if (!reduced.matches || frame%8===0) draw();
    }
  }
  frame++; requestAnimationFrame(tick);
}
refresh(); requestAnimationFrame(tick);
