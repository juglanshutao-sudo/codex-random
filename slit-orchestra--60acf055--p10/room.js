'use strict';
const $ = id => document.getElementById(id);
const titles = ['Ticket wheel', 'The night corridor', 'Last departure'];
const romans = ['I', 'II', 'III'];
const files = ['01-ticket-wheel', '02-night-corridor', '03-last-departure'];
const featured = [.120, 1.255, .495];
const rate = 8000, width = 96, seconds = 12, plateWidth = width * seconds;
const master = 'release/slit-orchestra.wav';
const audio = $('audio');
const lens = $('lens').getContext('2d');
const crop = lens.createImageData(256, width);
let plates = [], originals = [], cuts = [], workingURL = null;
let focusTime = null, lastDraw = -1, busy = false;
let sourceMode = 'master', rehearsalEnd = null;
const active = t => Math.min(2, Math.floor(t / seconds));
const position = (row, x) => (row % rate) * plateWidth + Math.floor(row/rate)*width+x;

async function loadPlate(name) {
  const image = new Image();
  image.src = 'release/plates/' + name + '.png';
  await image.decode();
  const canvas = document.createElement('canvas');
  canvas.width = plateWidth; canvas.height = rate;
  const ctx = canvas.getContext('2d', {willReadFrequently:true});
  ctx.drawImage(image,0,0);
  const rgba = ctx.getImageData(0,0,plateWidth,rate).data;
  const gray = new Uint8Array(plateWidth * rate);
  for(let i=0;i<gray.length;i++) gray[i]=rgba[i*4];
  return gray;
}
function paint(force=false) {
  const t = audio.currentTime || 0, act = active(t);
  $('seek').value = t;
  $('clock').textContent = t.toFixed(2).padStart(5,'0') + ' / 36.00 s';
  document.querySelectorAll('.act').forEach((button,i)=>button.setAttribute('aria-pressed',i===act));
  $('reel').textContent = romans[act]+'  /  '+titles[act].toUpperCase()+(cuts.length?'  /  '+sourceMode.toUpperCase():'');
  const sampleTime = focusTime ?? t;
  const feature = focusTime !== null;
  const row = Math.min(seconds*rate-256, Math.max(0,Math.floor((sampleTime-act*seconds)*rate)));
  $('location').textContent = (feature?'Featured cut':'Plate window')+' · '+(act*seconds+row/rate).toFixed(3)+' s';
  if(!plates[act] || (!force && lastDraw===row+act*seconds*rate)) return;
  lastDraw=row+act*seconds*rate;
  for(let y=0;y<width;y++) for(let x=0;x<256;x++) {
    const v=(sourceMode==='master'?originals:plates)[act][position(row+x,y)], k=(y*256+x)*4;
    crop.data[k]=crop.data[k+1]=crop.data[k+2]=v;
    crop.data[k+3]=255;
  }
  lens.putImageData(crop,0,0);
}
function seek(t,feature=null) {
  focusTime = feature;
  audio.currentTime = t;
  paint(true);
}
titles.forEach((title,i)=>{
  const btn=document.createElement('button'); btn.className='act';
  btn.innerHTML='<span>'+romans[i]+'</span><span>'+title+'</span><small>'+String(i*12).padStart(2,'0')+'–'+(i*12+12)+' s</small>';
  btn.onclick=()=>{rehearsalEnd=null;seek(i*seconds,audio.paused?i*seconds+featured[i]:null);};
  $('acts').append(btn);
});
$('seek').oninput=()=>{rehearsalEnd=null;seek(Number($('seek').value));};
$('play').onclick=async()=>{
  rehearsalEnd=null;
  if(!audio.paused) { audio.pause(); return; }
  if(cuts.length && sourceMode==='master') {
    sourceMode='edit'; lastDraw=-1; reload(workingURL,audio.currentTime,true); return;
  }
  try { focusTime=null; if(audio.ended) seek(0); await audio.play(); }
  catch(e) { $('play').textContent='Retry playback'; $('notice').textContent=e.message; }
};
audio.onplay=()=>{ $('play').textContent='Ⅱ Pause'; };
audio.onpause=()=>{ $('play').textContent=audio.ended?'↻ Replay reel':'▶ Play reel'; };
audio.onended=()=>{ $('play').textContent='↻ Replay reel';paint(true); };
audio.ontimeupdate=()=>paint();
setInterval(()=>{
  if(audio.paused) return;
  if(rehearsalEnd!==null && audio.currentTime>=rehearsalEnd) {
    const end=rehearsalEnd; rehearsalEnd=null; audio.pause(); seek(end);
  } else paint();
},32);
function average(signal,n) {
  const pad=(n-1)/2, result=new Float64Array(signal.length);
  let sum=0;
  const at=i=>signal[Math.max(0,Math.min(signal.length-1,i))];
  for(let j=-pad;j<=pad;j++) sum+=at(j);
  for(let i=0;i<result.length;i++) {
    result[i]=sum/n; sum+=at(i+pad+1)-at(i-pad);
  }
  return result;
}
function encode(target) {
  const light=new Float64Array(seconds*3*rate);
  for(let i=0;i<light.length;i++) {
    const act=Math.floor(i/(seconds*rate)), p=position(i%(seconds*rate),0);
    let sum=0; for(let x=0;x<width;x++) sum+=target[act][p+x];
    light[i]=sum/(width*255);
  }
  const smooth=average(light,3), dc=average(smooth,401), bytes=new ArrayBuffer(44+2*light.length);
  const view=new DataView(bytes);
  const label=(p,txt)=>[...txt].forEach((c,i)=>view.setUint8(p+i,c.charCodeAt(0)));
  label(0,'RIFF');view.setUint32(4,bytes.byteLength-8,true);label(8,'WAVEfmt ');
  view.setUint32(16,16,true);view.setUint16(20,1,true);view.setUint16(22,1,true);view.setUint32(24,rate,true);
  view.setUint32(28,rate*2,true);view.setUint16(32,2,true);view.setUint16(34,16,true);
  label(36,'data');view.setUint32(40,2*light.length,true);
  for(let i=0;i<light.length;i++)view.setInt16(44+2*i,Math.round(Math.max(-1,Math.min(1,(smooth[i]-dc[i])*1.8))*32767),true);
  return new Blob([bytes],{type:'audio/wav'});
}
const sourceHashes = [
  '4b3a601c3003357fc7a6fa2435a367ed68a5eea934eaee62a1975637a329719f',
  '93e4f8ab5e9b865b397490fad11837361f8802173813947683a60623b429bb7c',
  '30e9566fb81d6149de4de50b12c1352fd6e41e1506c900c5b15641d5d1ce8dae'
];
const maxCuts = 256;
const sessionFormat = 'slit-orchestra/1';

function reload(src, time, resume=false) {
  audio.pause();
  audio.onloadedmetadata = () => {
    audio.onloadedmetadata = null;
    seek(time);
    if (resume) audio.play().catch(error => { $('notice').textContent=error.message; });
  };
  audio.src=src;
  audio.load();
}
function syncControls() {
  const available = plates.length===3 && !busy;
  const edited = available && cuts.length>0;
  $('undo').disabled = $('savewav').disabled = $('sessionSave').disabled = !edited;
  $('rehearsal').hidden = !edited;
  $('apply').disabled = $('saveplate').disabled = $('sessionOpen').disabled = !available;
}
function drawCut(target, cut) {
  const plate = target[cut.movement];
  for (let row=cut.from; row<cut.to; row++) {
    const p=position(row,0);
    if (cut.tool==='widen') {
      const old=plate.slice(p,p+width);
      for (let x=0; x<width; x++) {
        let bright=0;
        for(let j=Math.max(0,x-5); j<=Math.min(width-1,x+5); j++) bright=Math.max(bright,old[j]);
        plate[p+x]=bright;
      }
    } else {
      const gray=cut.tool==='mute'?128:((row-cut.from)%32<16?255:0);
      plate.fill(gray,p,p+width);
    }
  }
}
function setEdition(nextPlates, nextCuts, time) {
  const nextURL=nextCuts.length ? URL.createObjectURL(encode(nextPlates)) : null;
  const previous=workingURL;
  plates=nextPlates; cuts=nextCuts; workingURL=nextURL;
  sourceMode=cuts.length?'edit':'master'; rehearsalEnd=null; focusTime=null; lastDraw=-1;
  $('cue').replaceChildren(...cuts.map((cut,i)=>{
    const start=cut.movement*seconds+cut.from/rate;
    const end=cut.movement*seconds+cut.to/rate;
    return new Option((i+1)+'. '+romans[cut.movement]+' · '+cut.tool+' · '+start.toFixed(3)+'–'+end.toFixed(3)+' s',String(i));
  }));
  if(cuts.length) $('cue').value=String(cuts.length-1);
  reload(workingURL||master,time);
  if(previous) URL.revokeObjectURL(previous);
  syncControls();
}
$('apply').onclick=()=>{
  const t=audio.currentTime, act=active(t);
  const from=Math.round((t-act*seconds)*rate);
  const to=Math.min(from+Number($('length').value),seconds*rate);
  if(to<=from) { $('notice').textContent='Seek to a passage before the end of the reel.';return; }
  if(cuts.length===maxCuts){ $('notice').textContent='This session holds 256 cuts. Save it before starting a new edition.';return; }
  const cut={movement:act,from,to,tool:$('operation').value};
  const next=plates.slice();next[act]=plates[act].slice();
  drawCut(next,cut);
  setEdition(next,[...cuts,cut],t);
  $('notice').textContent='Applied '+cut.tool+' to '+(act*seconds+from/rate).toFixed(3)+'–'+(act*seconds+to/rate).toFixed(3)+' s.';
};
$('undo').onclick=()=>{
  setEdition(originals.slice(),[],audio.currentTime);
  $('notice').textContent='Restored the original three plates and reel.';
};
function audition(mode) {
  const cut=cuts[Number($('cue').value)];
  if(!cut) return;
  const offset=cut.movement*seconds;
  const begin=offset+Math.max(0,cut.from/rate-.1);
  rehearsalEnd=offset+Math.min(seconds,cut.to/rate+.2);
  sourceMode=mode; focusTime=null; lastDraw=-1;
  reload(mode==='master'?master:workingURL,begin,true);
  $('notice').textContent=(mode==='master'?'A · Master':'B · Edit')+' rehearsal, '+begin.toFixed(3)+'–'+rehearsalEnd.toFixed(3)+' s.';
}
$('listenA').onclick=()=>audition('master');
$('listenB').onclick=()=>audition('edit');

function validateSession(value) {
  if (!value || value.format!==sessionFormat || JSON.stringify(value.sources)!==JSON.stringify(sourceHashes))
    throw Error('This session does not match the original optical plates.');
  if (!Array.isArray(value.cuts) || value.cuts.length>maxCuts || !Number.isInteger(value.cursor) || value.cursor<0 || value.cursor>rate*36)
    throw Error('Invalid cut list or playhead.');
  for(const [i,cut] of value.cuts.entries()) {
    if (!cut || !Number.isInteger(cut.movement) || cut.movement<0 || cut.movement>=3 ||
        !Number.isInteger(cut.from) || !Number.isInteger(cut.to) || cut.from<0 || cut.to>seconds*rate ||
        cut.to<=cut.from || cut.to-cut.from>rate || !['mute','comb','widen'].includes(cut.tool))
      throw Error('Invalid cut '+(i+1)+'.');
  }
  return value;
}
$('sessionSave').onclick=()=>{
  const session={format:sessionFormat,sources:sourceHashes,cursor:Math.round(audio.currentTime*rate),cuts};
  const url=URL.createObjectURL(new Blob([JSON.stringify(session,null,2)+'\n'],{type:'application/json'}));
  download(url,'slit-orchestra.slit.json');setTimeout(()=>URL.revokeObjectURL(url),30000);
};
$('sessionOpen').onchange=async event=>{
  const file=event.target.files[0];
  if(!file) return;
  busy=true;syncControls();
  try{
    if(file.size>128*1024)throw Error('Session exceeds 128 KiB.');
    const session=validateSession(JSON.parse(await file.text()));
    const next=originals.map(p=>p.slice());
    for(const cut of session.cuts) drawCut(next,cut);
    setEdition(next,session.cuts,session.cursor/rate);
    $('notice').textContent='Opened '+session.cuts.length+' cuts at '+(session.cursor/rate).toFixed(3)+' s.';
  }catch(error){$('notice').textContent='Session kept. '+error.message;}
  finally{event.target.value='';busy=false;syncControls();}
};
function download(url,name) { const link=document.createElement('a');link.href=url;link.download=name;link.click(); }
$('savewav').onclick=()=>download(workingURL,'slit-orchestra-edit.wav');
$('saveplate').onclick=()=>{
  const act=active(audio.currentTime), original=plates[act], c=document.createElement('canvas');
  c.width=plateWidth;c.height=rate;
  const ctx=c.getContext('2d'), frame=ctx.createImageData(c.width,c.height);
  for(let i=0;i<original.length;i++) {
    frame.data[4*i]=frame.data[4*i+1]=frame.data[4*i+2]=original[i];
    frame.data[4*i+3]=255;
  }
  ctx.putImageData(frame,0,0);
  c.toBlob(blob=>{const url=URL.createObjectURL(blob);download(url,files[act]+'-working.png');setTimeout(()=>URL.revokeObjectURL(url),30000);});
};
focusTime=featured[0];paint();
Promise.all(files.map(loadPlate)).then(loaded=>{
  originals=loaded;plates=loaded.map(p=>p.slice());paint(true);syncControls();
  $('notice').textContent='Original plates loaded. Edits affect only this working copy.';
}).catch(error=>{
  $('notice').textContent='Plate loading failed. Serve this folder over localhost to use the splice bench. '+error.message;
  $('location').textContent='Open via localhost to inspect pixels.';
});
