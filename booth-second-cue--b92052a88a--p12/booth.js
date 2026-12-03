'use strict';
const E=Booth, get=id=>document.getElementById(id);
const films=get('films'), canvas=get('picture'), ctx=canvas.getContext('2d');
const lines=SpeechMap, art={}, mutedScenery=matchMedia('(prefers-reduced-motion: reduce)');
const names=['I','II','III'], heads=['A','B','A'];
const stories={
  ferry:'A keeper leaves a light burning for the last boat across the harbour.',
  mail:'The sorting office has one letter left when the mountain train pulls out.',
  glass:'Two gardeners listen for the first rainfall on the conservatory roof.'
};
for(const f of E.films){
  films.add(new Option(f.name,f.id));
  art[f.id]=f.lengths.map((_,i)=>{
    const img=new Image(); img.onload=()=>paint(); img.src='assets/'+f.id+'-'+i+'.jpg';return img;
  });
}
let show=E.state(E.films[0]), mode='ready', baseTime=0, baseTick=0;
let reviewTick=0, stripClock=null, stripStart=0, message='Ready to roll.', lastFrame=null;
let practice=null;
let audioContext=null, enabled=false, soundClock=null;
const tracks=new Map(), sources=new Set();
function speech(row){
  if(!row?.valid)return '';
  return lines[show.film.id][row.reel].find(x=>row.pos>=x.start && row.pos<x.end)?.text || '';
}
function stopSounds(){
  for(const src of sources)try{src.stop();}catch{}
  sources.clear(); soundClock=null;
}
async function loadTrack(id){
  if(!tracks.has(id)){
    const response=await fetch('assets/'+id+'.wav');
    if(!response.ok)throw Error('Track unavailable');
    tracks.set(id,await audioContext.decodeAudioData(await response.arrayBuffer()));
  }
}
function playSound(row){
  const track=tracks.get(show.film.id);
  if(!enabled||!audioContext||!track||!row?.valid)return;
  const now=audioContext.currentTime;
  if(soundClock===null || soundClock+row.tick/24<now-.015)soundClock=now+.065-row.tick/24;
  const src=audioContext.createBufferSource();src.buffer=track;src.connect(audioContext.destination);
  const offset=show.film.lengths.slice(0,row.reel).reduce((n,v)=>n+v,0)+row.pos;
  src.onended=()=>sources.delete(src);sources.add(src);
  src.start(Math.max(now,soundClock+row.tick/24),offset/24,1/24);
}
get('sound').onclick=async()=>{
  if(enabled){enabled=false;stopSounds();}
  else try{
    audioContext ||= new AudioContext();await audioContext.resume();await loadTrack(show.film.id);enabled=true;
  }catch{message='Audio unavailable. Subtitles remain active.';}
  get('sound').textContent=enabled?'Sound on':'Sound off';get('sound').setAttribute('aria-pressed',String(enabled));refresh();
};
function reset(f){
  closePractice();
  stopSounds();stripClock=null;mode='ready';show=E.state(f);films.value=f.id;lastFrame=null;
  reviewTick=0;message='Ready to roll.';get('result').hidden=true;
  if(enabled)loadTrack(f.id).catch(()=>{message='Audio unavailable.';refresh();});
  refresh();
}
function rowOnScreen(){
  if(mode==='report')return show.rows[reviewTick];
  return show.rows[show.rows.length-1]||{tick:0,reel:0,pos:0,valid:true,mark:''};
}
function paint(){
  if(!show)return;
  const row=rowOnScreen(); if(!row)return;
  const im=art[show.film.id]?.[row.reel];
  const key=[show.film.id,row.reel,row.pos,row.valid,im?.complete,mutedScenery.matches].join('/');
  if(lastFrame===key)return;lastFrame=key;
  ctx.fillStyle='#080d0e';ctx.fillRect(0,0,1160,540);
  if(row.valid&&im?.naturalWidth){
    const progress=mutedScenery.matches?.45:row.pos/show.film.lengths[row.reel];
    const w=1160*(1.025+.04*progress),h=w*540/1160;
    ctx.drawImage(im,-(w-1160)*(.2+.58*progress),-(h-540)*.43,w,h);
    if(!mutedScenery.matches && show.film.id==='ferry'){
      for(let i=0;i<4;i++){
        const x=470+i*22+progress*100,y=156+Math.sin(i*3+progress*5)*11;
        ctx.strokeStyle='#3c4c49';ctx.lineWidth=1.6;ctx.beginPath();ctx.moveTo(x-5,y-2);ctx.lineTo(x,y+1);ctx.lineTo(x+5,y-2);ctx.stroke();
      }
    }
  }
  get('burn').hidden=!row.mark;get('caption').textContent=speech(row);
}
function nextPosition(m,t){
  if(m.start!==null && t<m.start)return -m.leader;
  return E.position(m,t);
}
function machines(row){
  const list=[0,1].map(machine=>{
    const isLive=row.reel%2===machine;
    const reel=isLive?row.reel:row.reel+1;
    const m=show.mounts[reel];
    const p=isLive?row.pos:m?nextPosition(m,row.tick):0;
    const warming=m?.start!=null&&row.tick>=m.start;
    const detail=reel>2?'Empty gate':(isLive?'On screen':warming?'Running':'Standby')+' · '+(p<0?'leader '+p:'frame '+p);
    return '<div class="machine '+(isLive?'onair':'')+'"><i class="reelsign" aria-hidden="true"></i><div><strong>Projector '+(machine?'B':'A')+'</strong><small>'+detail+'</small></div></div>';
  }).join('');
  if(get('machines').innerHTML!==list)get('machines').innerHTML=list;
}
function refresh(){
  const f=show.film;
  const live=mode==='live'||mode==='pause';
  const m=mode!=='report'?E.incoming(show):null;
  const row=rowOnScreen();paint();machines(row);
  get('frame').textContent='REEL '+names[row.reel]+' / '+(row.valid?'F '+String(row.pos).padStart(3,'0'):'BLANK');
  get('screentag').textContent=mode==='report'?'Audience replay':'Audience screen';
  get('filmName').textContent=f.name;
  get('brief').textContent=stories[f.id]+' Three reels, two joins. Keep a score of '+f.target+' to pass.';
  get('consoleTitle').textContent=mode==='ready'?'Thread the standby':mode==='report'?'End of programme':show.reel===2?'Last reel running':'Join '+(show.reel+1)+' of 2';
  get('guide').textContent=mode==='report'?'Inspect each join below. A blank gate interrupts both picture and sound.':
    show.reel===2?'The final reel is on screen. The report opens after the last picture frame.':
    'Choose the leader. At the first dot, start the incoming motor. At the second, throw the changeover.';
  get('leader').disabled=!m||m.start!==null||mode==='report';
  get('leader').value=m?.leader??72;get('leaderOut').textContent=m?m.leader+' frames':'—';
  get('calibrate').textContent=m?'First dot '+f.gaps[show.reel]+' frames before join · '+heads[show.reel+1]+' loses '+m.pickup/2+' frames during pickup.':'Both changeovers are complete.';
  get('go').hidden=mode!=='ready';get('hands').hidden=mode==='report'||show.reel===2;
  get('motor').disabled=!live||!m||m.start!==null;get('cut').disabled=!live||!m||m.start===null||show.pending!==null;
  get('pause').disabled=!live;get('pause').textContent=mode==='pause'?'Resume':'Pause';
  get('step').disabled=mode!=='pause';get('status').textContent=message;
  get('time').textContent=Math.floor(row.tick/1440)+':'+String(Math.floor(row.tick/24)%60).padStart(2,'0')+'.'+String(row.tick%24).padStart(2,'0');
  films.disabled=live;get('export').disabled=mode!=='report';
  for(const k of ['load','example','restore'])get(k).disabled=live;
  if(mode==='report'){
    get('tickLabel').textContent=reviewTick+' / '+(show.rows.length-1);get('scrub').value=reviewTick;
    get('source').textContent='Tick '+row.tick+' · gate '+heads[row.reel]+' · reel '+names[row.reel]+' · '+(row.valid?'source frame '+row.pos+(speech(row)?' · “'+speech(row)+'”':' · ambience'):(row.pos<0?'unprinted leader':'tail past picture')+' · silence');
    get('watch').textContent=stripClock===null?'Play strip':'Pause strip';
  }
}
function save(){
  try{localStorage.setItem('second-cue-last',JSON.stringify(E.serialize(show)));return true;}catch{return false;}
}
function report(store=false){
  stopSounds();mode='report';stripClock=null;films.value=show.film.id;
  const result=E.summary(show,lines[show.film.id]);
  get('result').hidden=false;
  get('verdict').textContent=result.win?'Print held together':'A join broke through';
  get('marks').innerHTML=[[result.score+'/100','Score'],[result.blank,'Blank ticks'],[result.missing,'Lost frames'],[result.repeated,'Repeated ticks'],[result.lostVoice,'Lost dialogue frames'],[result.rescues,'Safety throws']].map(([n,label])=>'<div><strong>'+n+'</strong><span>'+label+'</span></div>').join('');
  get('joinList').replaceChildren();
  for(const j of E.diagnose(show,lines[show.film.id])){
    const card=document.createElement('article');card.className='join-card';
    const b=document.createElement('button');b.className='inspect-join';
    b.textContent='Inspect join '+(j.from+1)+' · '+heads[j.from]+' → '+heads[j.from+1]+' · tick '+j.tick+(j.auto?' · safety throw':'');
    b.onclick=()=>seek(j.tick);card.append(b);
    const sides=document.createElement('div');sides.className='join-sides';
    for(const [name,data,edge,stock] of [['Outgoing',j.out,'Last','tail'],['Incoming',j.into,'First','leader']]){
      const item=document.createElement('div'), label=document.createElement('strong'), evidence=document.createElement('p');
      label.textContent=name+' · '+(data.edge===null?'no picture':edge+' F '+data.edge);
      evidence.textContent=data.blank+' '+stock+' blank · '+data.missing+' lost · '+data.voice+' dialogue lost'+(data.repeated?' · '+data.repeated+' repeated':'');
      item.append(label,evidence);sides.append(item);
    }
    const tryJoin=document.createElement('button');tryJoin.className='rehearse';
    tryJoin.textContent='Rehearse join '+(j.from+1);
    tryJoin.onclick=()=>openPractice(j.from);
    card.append(sides,tryJoin);get('joinList').append(card);
  }
  message=store?(save()?'Run saved in this browser.':'Storage unavailable. Export to keep this run.'):'Replay ready.';
  reviewTick=Math.min(show.rows.length-1,show.joins[0]?.tick||0);
  get('scrub').max=show.rows.length-1;
  if(enabled)loadTrack(show.film.id).catch(()=>{message='Audio unavailable.';refresh();});
  refresh();
}
function closePractice(){
  practice=null;get('practice').hidden=true;
}
function openPractice(r){
  const base=practice?.base||show;
  if(show!==base){show=base;report();}
  const f=base.film, values=E.rehearsalSettings(base,r);
  practice={base,r,trial:null};
  get('practice').hidden=false;
  get('practiceTitle').textContent='Rehearse join '+(r+1)+' · '+heads[r]+' → '+heads[r+1];
  get('practiceHint').textContent='Enter how many ticks before the outgoing reel ends to start and throw. A negative lead is late. Motor cue: '+f.gaps[r]+' ticks; pickup loss: '+f.pickup[r]/2+' frames; shutter travel: '+f.throw+' ticks. Join '+(2-r)+' keeps its reel-local timing.';
  get('pLeader').value=values.leader;get('pMotor').value=values.motorLead;get('pThrow').value=values.throwLead;
  get('trialFeedback').textContent=base.joins[r].auto?'Safety throw in the original. Cue timings are filled in for this trial.':'Original settings loaded.';
  get('keepTrial').hidden=true;get('audition').hidden=true;
  get('practice').scrollIntoView({block:'nearest'});get('pLeader').focus({preventScroll:true});
}
get('trialForm').oninput=()=>{
  if(!practice?.trial)return;
  const {base,r}=practice;
  practice.trial=null;show=base;report();seek(base.joins[r].tick);
  get('trialFeedback').textContent='Settings changed. Run a new trial to compare.';
  get('keepTrial').hidden=true;get('audition').hidden=true;
};
get('trialForm').onsubmit=e=>{
  e.preventDefault();
  if(!practice)return;
  const {base,r}=practice,voice=lines[base.film.id];
  stopSounds();stripClock=null;
  try{
    const trial=E.rehearse(base,r,{leader:get('pLeader').valueAsNumber,
      motorLead:get('pMotor').valueAsNumber,throwLead:get('pThrow').valueAsNumber},voice);
    practice.trial=trial;show=trial;report();seek(trial.joins[r].tick);
    const original=E.summary(base,voice),updated=E.summary(trial,voice);
    const before=E.diagnose(base,voice)[r],after=E.diagnose(trial,voice)[r];
    const describe=j=>(j.out.blank+j.into.blank)+' blank / '+(j.out.missing+j.into.missing)+' lost';
    get('trialFeedback').textContent='Join '+(r+1)+': '+describe(before)+' → '+describe(after)+'. Full score '+original.score+' → '+updated.score+'. Join '+(2-r)+' preserved.';
    get('keepTrial').hidden=false;get('audition').hidden=false;
    message='Trial preview. Keep it to replace the saved show.';refresh();
  }catch(err){
    practice.trial=null;show=base;report();seek(base.joins[r].tick);
    get('trialFeedback').textContent='Trial unavailable. '+err.message;
    get('keepTrial').hidden=true;get('audition').hidden=true;
  }
};
get('audition').onclick=async()=>{
  const trial=practice?.trial;
  if(!trial)return;
  if(!enabled)await get('sound').onclick();
  if(practice?.trial!==trial)return;
  seek(show.joins[practice.r].tick-24);get('watch').click();
  canvas.scrollIntoView({block:'center'});
};
get('keepTrial').onclick=()=>{if(!practice?.trial)return;show=practice.trial;const r=practice.r;closePractice();report(true);seek(show.joins[r].tick);};
get('closePractice').onclick=()=>{if(!practice)return;show=practice.base;const r=practice.r;closePractice();report();seek(show.joins[r].tick);};
function advance(){
  const prev=show.joins.length;E.step(show);
  if(show.done){report(true);return;}
  const row=show.rows.at(-1);
  if(row.mark==='motor')message='First dot · motor cue.';
  if(row.mark==='throw')message='Second dot · throw cue.';
  if(show.joins.length!==prev)message=show.joins.at(-1).auto?'Safety throw. The next reel is on screen.':'Changeover complete.';
  if(mode==='live')playSound(row);
}
function sync(now){
  if(mode==='live'){
    const target=baseTick+E.stepped(now-baseTime);
    while(mode==='live'&&show.t<target)advance();
  }else if(mode==='report'&&stripClock!==null){
    const target=Math.min(show.rows.length-1,stripStart+E.stepped(now-stripClock));
    while(reviewTick<target){reviewTick++;playSound(show.rows[reviewTick]);}
    if(reviewTick===show.rows.length-1)stripClock=null;
  }
}
function animate(now){
  if(mode==='live'||stripClock!==null){sync(now);refresh();}
  requestAnimationFrame(animate);
}
function act(kind,value){
  sync(performance.now());
  if(E.command(show,kind,value)){
    if(kind==='motor')message='Standby motor started at tick '+show.t+'.';
    if(kind==='throw')message='Shutter moving. Changeover at tick '+show.pending+'.';
    refresh();
  }
}
function run(){mode='live';baseTime=performance.now();baseTick=show.t;message='Rolling. Watch the upper-right corner.';refresh();}
function pause(){
  sync(performance.now());
  if(mode==='live'){mode='pause';stopSounds();message='Paused. Commands and frame step are available.';refresh();}
  else if(mode==='pause')run();
}
function seek(t){stopSounds();stripClock=null;reviewTick=Math.max(0,Math.min(show.rows.length-1,t));refresh();}
get('go').onclick=run;get('pause').onclick=pause;get('step').onclick=()=>{if(mode==='pause'){advance();refresh();}};
get('motor').onclick=()=>act('motor');get('cut').onclick=()=>act('throw');
get('leader').oninput=e=>act('leader',Number(e.target.value));
films.onchange=()=>reset(E.films.find(f=>f.id===films.value));get('again').onclick=()=>reset(show.film);
get('scrub').oninput=e=>seek(Number(e.target.value));get('prev').onclick=()=>seek(reviewTick-1);get('next').onclick=()=>seek(reviewTick+1);
get('watch').onclick=()=>{
  if(stripClock!==null){seek(reviewTick);return;}
  if(reviewTick===show.rows.length-1)reviewTick=0;
  stripStart=reviewTick;stripClock=performance.now();playSound(show.rows[reviewTick]);refresh();
};
function openRecord(data){
  const restored=E.replay(data);
  closePractice();show=restored;report();get('filemsg').textContent='Opened '+show.film.name+' · '+show.rows.length+' audience ticks.';
}
async function readRecord(source){
  try{openRecord(await source());}catch(e){get('filemsg').textContent='Could not open show. '+e.message;}
}
get('example').onclick=()=>readRecord(async()=>(await fetch('examples/ferry-late.json')).json());
get('restore').onclick=()=>readRecord(()=>{const s=localStorage.getItem('second-cue-last');if(!s)throw Error('No saved show yet.');return JSON.parse(s);});
get('load').onchange=e=>{const file=e.target.files[0];if(file)readRecord(async()=>{if(file.size>180000)throw Error('File exceeds 180 KB.');return JSON.parse(await file.text());});e.target.value='';};
get('export').onclick=()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(E.serialize(show),null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download=show.film.id+'-run.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
document.addEventListener('keydown',e=>{
  if(e.repeat||e.altKey||e.ctrlKey||e.metaKey||e.target.matches('select,input,textarea'))return;
  if(mode!=='live'&&mode!=='pause')return;
  if(e.code==='Space'&&e.target.matches('button,summary'))return;
  const button={KeyM:'motor',KeyC:'cut',Space:'pause',ArrowRight:'step'}[e.code];
  if(button&&!get(button).disabled){e.preventDefault();get(button).click();}
});
document.addEventListener('visibilitychange',()=>{if(document.hidden&&mode==='live')pause();if(document.hidden&&stripClock!==null)seek(reviewTick);});
reset(E.films[0]);requestAnimationFrame(animate);
