'use strict';
const get = id => document.getElementById(id);
const trackButtons = [...document.querySelectorAll('[data-track]')];
const tracks = new Map(trackButtons.map(button => {
  const name = button.dataset.track;
  const audio = new Audio();
  audio.preload = 'auto';
  return [name, {name, audio, path:'audio/' + name + '.flac', loading:null}];
}));
const end = cues.at(-1).start_s + cues.at(-1).duration_s;
const landings = cues.filter(c => c.kind === 'hold');
const clock = t => Math.floor(t/60) + ':' + String(Math.floor(t%60)).padStart(2,'0');
let selected = tracks.get('comma-tide');
let current = selected.audio, position = 0, wantsPlay = false, pending = false;
// A new track's media clock is authoritative only after its requested seek succeeds.
let requestedPosition = null;
let operation = new AbortController();
get('seek').max = end;

function waitFor(audio, event, signal) {
  return new Promise((resolve, reject) => {
    function clear() {
      clearTimeout(timeout);
      audio.removeEventListener(event, done);
      audio.removeEventListener('error', fail);
      signal?.removeEventListener('abort', abort);
    }
    function done() { clear(); resolve(); }
    function fail() { clear(); reject(new Error('无法读取这条音轨。')); }
    function abort() { clear(); reject(new DOMException('Cancelled','AbortError')); }
    const timeout = setTimeout(fail, 20000);
    audio.addEventListener(event, done);
    audio.addEventListener('error', fail);
    signal?.addEventListener('abort', abort);
    if (signal?.aborted) abort();
  });
}

function prepare(track) {
  if (track.loading) return track.loading;
  track.loading = (async () => {
    let source = track.path;
    if (location.protocol !== 'file:') {
      // The piece is short. A complete blob gives the player its own seekable resource
      // even when the HTTP host answers every Range request with the entire file.
      const response = await fetch(track.path, {signal:AbortSignal.timeout(20000)});
      if (!response.ok) throw new Error('音轨下载失败（HTTP ' + response.status + '）。');
      source = URL.createObjectURL(await response.blob());
    }
    if (track.objectURL) URL.revokeObjectURL(track.objectURL);
    track.objectURL = source.startsWith('blob:') ? source : null;
    const ready = waitFor(track.audio, 'canplay');
    track.audio.src = source;
    track.audio.load();
    await ready;
  })().catch(error => {
    track.loading = null;
    throw error;
  });
  return track.loading;
}

function selectedCue(t) {
  return cues.find(row => t < row.start_s + row.duration_s - 1e-6) || cues.at(-1);
}
function cents(cue, t) {
  const fraction = Math.min(1,Math.max(0,(t-cue.start_s)/cue.duration_s));
  return cue.offset_cents + (cue.target_cents-cue.offset_cents)*fraction;
}
function draw(t) {
  const canvas = get('chart'), scale = window.devicePixelRatio || 1;
  const width = canvas.clientWidth, height = canvas.clientHeight;
  if (canvas.width !== Math.round(width*scale) || canvas.height !== Math.round(height*scale)) {
    canvas.width = Math.round(width*scale); canvas.height = Math.round(height*scale);
  }
  const ctx = canvas.getContext('2d');
  ctx.setTransform(scale,0,0,scale,0,0); ctx.clearRect(0,0,width,height);
  const x = sec => 30 + (width-36)*sec/end;
  const ceiling = Math.max(1,...cues.flatMap(row=>[row.offset_cents,row.target_cents]));
  const y = value => height-31-(height-49)*value/ceiling;
  ctx.font='12px ui-monospace, monospace'; ctx.fillStyle='#e2edd8';
  ctx.lineWidth=1; ctx.strokeStyle='#578072';
  for (const n of [0,ceiling/3,ceiling*2/3,ceiling]) {
    ctx.fillText(n.toFixed(0),1,y(n)+4);
    ctx.beginPath(); ctx.moveTo(26,y(n)); ctx.lineTo(width,y(n)); ctx.stroke();
  }
  for (const mark of landings) {
    ctx.strokeStyle='#91a99c'; ctx.setLineDash([2,4]);
    ctx.beginPath();ctx.moveTo(x(mark.start_s),y(mark.offset_cents));ctx.lineTo(x(mark.start_s),height-22);ctx.stroke();
    ctx.setLineDash([]);ctx.textAlign='center';
    ctx.fillText(mark.start_s.toFixed(2)+' s',x(mark.start_s),height-5);
  }
  ctx.textAlign='left';ctx.strokeStyle='#ffbd77';ctx.lineWidth=3;ctx.beginPath();
  cues.forEach((row,i) => {
    ctx[i?'lineTo':'moveTo'](x(row.start_s),y(row.offset_cents));
    ctx.lineTo(x(row.start_s+row.duration_s),y(row.target_cents));
  });
  ctx.stroke();ctx.lineWidth=1;ctx.strokeStyle='#ffffeb';ctx.beginPath();ctx.moveTo(x(t),3);ctx.lineTo(x(t),height-24);ctx.stroke();
}
function display(t) {
  position = t;
  const cue = selectedCue(t), value = cents(cue,t);
  get('cue').textContent = cue.section;
  get('offset').textContent = cue.note+'　'+(value>=0?'+':'')+value.toFixed(1)+' ¢';
  get('clock').textContent = clock(t) + ' / ' + clock(end) + end.toFixed(2).slice(-3);
  get('seek').value = t;
  get('seek').setAttribute('aria-valuetext',t.toFixed(1)+' 秒，共 '+end.toFixed(2)+' 秒');
  draw(t);
}
function playLabel() {
  get('play').textContent = wantsPlay?'暂停':position>=end-.015?'重播':'播放';
}
async function locate(t, resume, next=selected) {
  operation.abort();
  operation = new AbortController();
  const signal = operation.signal;
  current.pause(); selected = next; current = next.audio; pending = true; wantsPlay = resume;
  const target = Math.max(0,Math.min(end,t));
  requestedPosition = target;
  trackButtons.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.track===next.name)));
  display(target);playLabel();get('error').textContent = '正在定位…';
  try {
    await prepare(next);
    if (signal.aborted) return;
    const ranges = current.seekable;
    if (target>0 && !Array.from({length:ranges.length},(_,i)=>
      ranges.start(i)<=target+.002 && ranges.end(i)>=target-.002).some(Boolean)) {
      throw new Error('浏览器未能定位到这一段。');
    }
    if (current.seeking || Math.abs(current.currentTime-target)>.002) {
      const sought = waitFor(current,'seeked',signal);
      current.currentTime = target;
      await sought;
    }
    if (signal.aborted) return;
    if (Math.abs(current.currentTime-target)>.06) throw new Error('浏览器返回了不同的播放位置。');
    if (resume && target<end) await current.play();
    if (signal.aborted) return;
    requestedPosition = null;
    pending = false; wantsPlay = !current.paused;
    display(current.currentTime); playLabel();get('error').textContent = '';
  } catch(error) {
    if (signal.aborted) return;
    pending = false; wantsPlay = false;
    current.pause();playLabel();
    get('error').textContent = (error.message || '播放器未能启动。')+' 请重试，或打开页底的 FLAC 录音。';
  }
}
function actualPosition() {
  return requestedPosition ?? current.currentTime;
}
get('play').onclick = () => {
  const time = actualPosition();
  locate(time>=end-.015?0:time,!wantsPlay);
};
get('seek').oninput = event => locate(Number(event.target.value),wantsPlay);
trackButtons.forEach(button => button.onclick = () => {
  locate(actualPosition(),wantsPlay,tracks.get(button.dataset.track));
});
const notes = ['初次回岸，听两支簧管之间缓慢的拍动。','第二圈，敲壳退场，拍动已经加快。','第三圈，长音颤成一道窄纹。','沿下滑的音高回归，听拍动逐渐停住。'];
cues.filter(c=>['hold','glide'].includes(c.kind)).forEach((row,i)=>{
  const li=document.createElement('li'), button=document.createElement('button'), text=document.createElement('span');
  button.textContent=row.start_s.toFixed(2)+' s　▶';
  button.setAttribute('aria-label','从 '+row.section+' 的 '+row.start_s.toFixed(2)+' 秒播放');
  button.onclick=()=>locate(row.start_s,true);
  text.textContent=notes[i]||row.section;li.append(button,text);get('jumps').append(li);
});
for (const {audio} of tracks.values()) {
  audio.ontimeupdate = () => {
    if (audio===current && !pending && !audio.paused) display(audio.currentTime);
  };
  audio.onended = () => {
    if (audio===current && requestedPosition===null) {wantsPlay=false;display(end);playLabel();}
  };
}
window.addEventListener('resize',()=>draw(position));
display(0);
prepare(selected).catch(()=>{}); // Playback retries the initial load and reports the failure.
