'use strict';
const get = id => document.getElementById(id);
const buttons = [...document.querySelectorAll('[data-track]')];
const media = Object.fromEntries(buttons.map(b => {
  const key = b.dataset.track, clip = new Audio('audio/' + key + '.flac');
  clip.preload = 'auto';
  return [key, clip];
}));
let current = media['comma-tide'], position = 0, action = 0;
const end = cues.at(-1).start_s + cues.at(-1).duration_s;
const clock = t => Math.floor(t / 60) + ':' + String(Math.floor(t % 60)).padStart(2,'0');
get('seek').max = end;
function selectedCue(t) {
  return cues.find(row => t < row.start_s + row.duration_s - 1e-6) || cues.at(-1);
}
function cents(cue, t) {
  return cue.offset_cents + (cue.target_cents - cue.offset_cents) * Math.min(1,Math.max(0,(t-cue.start_s)/cue.duration_s));
}
function draw(t) {
  const canvas = get('chart'), ratio = window.devicePixelRatio || 1;
  const w = canvas.clientWidth, h = canvas.clientHeight;
  if (canvas.width !== Math.round(w*ratio) || canvas.height !== Math.round(h*ratio)) {
    canvas.width = Math.round(w*ratio); canvas.height = Math.round(h*ratio);
  }
  const ctx=canvas.getContext('2d'); ctx.setTransform(ratio,0,0,ratio,0,0);
  ctx.clearRect(0,0,w,h);
  const x=v=>34+(w-40)*v/end;
  const ceiling=Math.max(1,...cues.map(row=>Math.max(row.offset_cents,row.target_cents)));
  const y=n=>h-16-(h-36)*n/ceiling;
  ctx.font='11px monospace'; ctx.strokeStyle='#578072'; ctx.fillStyle='#e2edd8';
  for(const n of [0,ceiling/3,ceiling*2/3,ceiling]) {
    ctx.fillText(n.toFixed(0),1,y(n)+4); ctx.beginPath(); ctx.moveTo(32,y(n));ctx.lineTo(w,y(n));ctx.stroke();
  }
  ctx.strokeStyle='#ffbd77';ctx.lineWidth=3;ctx.beginPath();
  cues.forEach((row,i)=>{ctx[i?'lineTo':'moveTo'](x(row.start_s),y(row.offset_cents));ctx.lineTo(x(row.start_s+row.duration_s),y(row.target_cents));});
  ctx.stroke();ctx.lineWidth=1;ctx.strokeStyle='#ffffeb';ctx.beginPath();ctx.moveTo(x(t),3);ctx.lineTo(x(t),h-4);ctx.stroke();
}
function display(t) {
  position = t; const cue=selectedCue(t), value=cents(cue,t);
  get('cue').textContent=cue.section; get('offset').textContent=cue.note+'　'+(value>=0?'+':'')+value.toFixed(1)+' ¢';
  get('clock').textContent=clock(t);get('seek').value=t;draw(t);
}
async function locate(t, resume, next=current) {
  const token=++action; current.pause(); current=next;
  display(Math.min(t,end)); get('play').textContent='播放';
  try {
    if(current.readyState===0) {
      await new Promise((ok,fail)=>{
        const clip=next;
        function done(){clean();ok();}
        function bad(){clean();fail(new Error());}
        function clean(){clip.removeEventListener('loadedmetadata',done);clip.removeEventListener('error',bad);}
        clip.addEventListener('loadedmetadata',done);clip.addEventListener('error',bad);if(clip.error)bad();
      });
    }
    if(token!==action)return;
    current.currentTime=Math.min(end,t);
    if(resume) await current.play();
    if(token===action){get('error').textContent='';get('play').textContent=resume?'暂停':'播放';}
  } catch(e) {
    if(token===action)get('error').textContent='播放器未能启动。可用页底链接下载 FLAC 录音。';
  }
}
get('play').onclick=()=>locate(position>=end-.03?0:position,current.paused);
get('seek').oninput=e=>locate(Number(e.target.value),!current.paused);
buttons.forEach(button=>button.onclick=()=>{
  buttons.forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
  locate(position,!current.paused,media[button.dataset.track]);
});
const notes=['初次回岸，听两支簧管之间缓慢的拍动。','第二圈，敲壳退场，拍动已经加快。','第三圈，长音颤成一道窄纹。','沿下滑的音高回归，听拍动逐渐停住。'];
cues.filter(c=>['hold','glide'].includes(c.kind)).forEach((row,i)=>{
  const li=document.createElement('li'), button=document.createElement('button'), text=document.createElement('span');
  button.textContent=clock(row.start_s)+'　▶';button.setAttribute('aria-label','从 '+row.section+' 的 '+clock(row.start_s)+' 播放');
  button.onclick=()=>locate(row.start_s,true);text.textContent=notes[i]||row.section;li.append(button,text);get('jumps').append(li);
});
Object.values(media).forEach(clip=>{
  clip.ontimeupdate=()=>{if(clip===current&&!clip.paused)display(clip.currentTime);};
  clip.onended=()=>{if(clip===current){display(end);get('play').textContent='重播';}};
});
window.addEventListener('resize',()=>draw(position));display(0);
