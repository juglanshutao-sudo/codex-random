'use strict';
function verify(S) {
  function check(value,msg) { if(!value) throw new Error(msg); }
  const distance = (a,b) => Math.hypot(a[0]-b[0],a[1]-b[1]);
  const near = (a,b) => Math.abs(a-b)<1e-9;
  check(S.sections.length===6 && S.total===96,'six phrases / 96 beats');
  let pivotError=0, maximumReach=0, maximumSpeed=0, frames=0, previous, minimumOverlap=Infinity;
  const perBeat=96;
  for(const sec of S.sections) check(sec.end-sec.start===16,'16 beats in '+sec.name);
  for(const e of S.events) {
    check(e.beats>0 && Number.isInteger(2*e.beats),'positive half-beat grid');
    if(e.op==='turn') check(e.from[e.arg],'unheld pivot');
    if(e.op==='take') check(!e.from[e.arg] && e.to.L && e.to.R,'join must make overlap');
    if(e.op==='leave') {
      check(e.from.L && e.from.R && e.to[e.arg]===false,'release must leave one hand');
      let i=e.id-1, overlap=0;
      while(i>=0 && S.events[i].from.L && S.events[i].from.R) overlap+=S.events[i--].beats;
      minimumOverlap=Math.min(minimumOverlap,overlap);
      check(overlap>=.5,'handoff overlap >= half beat');
    }
    check(S.cue(e,'L').length>3 && S.cue(e,'R').length>3,'both parts');
  }
  for(let i=0;i<=S.total*perBeat;i++) {
    const beat=i/perBeat, frame=S.at(beat), s=frame.s;
    check(s.L || s.R,'empty contact at '+beat);
    for(const end of [-S.pencil/2,S.pencil/2]) {
      const [x,y]=S.point(s,end);
      check(x>=0 && x<=24 && y>=0 && y<=15,'pencil outside mat at '+beat);
    }
    for(const h of ['L','R']) {
      if(s[h]) check(distance(frame.hands[h],S.tip(s,h))<1e-8,'hand misses pencil at '+beat);
      const [x,y]=frame.hands[h];
      check(x>=0 && x<=24 && y>=0 && y<=15,'hand outside mat at '+beat);
      const reach=distance([h==='L'?6:18,15],frame.hands[h]);
      maximumReach=Math.max(maximumReach,reach);
      if(previous) maximumSpeed=Math.max(maximumSpeed,distance(previous.hands[h],frame.hands[h])*perBeat*48/60);
    }
    if(frame.e.op==='turn') pivotError=Math.max(pivotError,distance(S.tip(frame.e.from,frame.e.arg),S.tip(s,frame.e.arg)));
    for(const version of ['stage','study']) {
      const mapped=S.beatAt(S.seconds(beat,version),version);
      check(near(mapped,beat),'time remapping');
    }
    frames++;previous=frame;
  }
  check(maximumReach<14,'reach >14 cm');check(maximumSpeed<14,'speed >14 cm/s');check(pivotError<1e-9,'pivot slip');
  const start=S.at(0).s, end=S.at(S.total).s;
  check(near(start.x,end.x)&&near(start.y,end.y)&&near(start.a,end.a)&&start.L===end.L&&start.R===end.R,'return to starting pose');
  return {sections:S.sections.length,events:S.events.length,frames,stageSeconds:S.seconds(S.total,'stage'),studySeconds:S.seconds(S.total,'study'),handoffs:S.events.filter(e=>e.op==='leave').length,minimumOverlapBeats:minimumOverlap,pivotErrorCm:pivotError,maximumReachCm:+maximumReach.toFixed(3),maximumSpeedCmPerSecond:+maximumSpeed.toFixed(3)};
}
function verifyOutputs(S,sound,paperScore,paperMat,saved,practiceCard) {
  function assert(v,msg) { if(!v) throw Error(msg); }
  const rows={}, audio={};
  for(const [name,part] of [['duet','both'],['hand-a','L'],['hand-b','R']]) {
    const html=paperScore(S,part);
    rows[name]=(html.match(/<tr><td>/g)||[]).length;
    assert(rows[name]===S.events.length && (html.match(/class="sheet"/g)||[]).length===6,'six sections with complete part');
    assert(!saved || html===saved(name+'.html'),'regenerate '+name);
    for(const e of S.events) for(const h of part==='both'?['L','R']:[part]) assert(html.includes(S.cue(e,h)),'missing hand cue');
  }
  assert(!saved || saved('mat.svg')===S.matSVG(),'regenerate mat.svg');
  assert(!saved || saved('mat.html')===paperMat(S),'regenerate mat.html');
  const card=practiceCard(S);
  assert(!saved || saved('practice.html')===card,'regenerate practice card');
  assert((card.match(/<figure>/g)||[]).length===8,'eight sampled exercise poses');
  for(const [index,l] of S.lessons.entries()){
    assert(l.release-l.touch===[.5,2][index],'practice overlap');
    assert(!S.at(l.begin).s[l.receiver] && S.at(l.end).s[l.receiver],'practice transfers holder');
    assert(S.at((l.touch+l.release)/2).s.L && S.at((l.touch+l.release)/2).s.R,'practice shared grip');
  }
  const ticks=sound.ticks(S);
  for(const e of S.events)assert(ticks.some(t=>t.beat===e.begin),'missing beat at cue');
  for(const version of Object.keys(S.tempos)) {
    const buffer=sound.wav(S,version), v=new DataView(buffer);
    const seconds=v.getUint32(40,true)/2/v.getUint32(24,true);
    assert(seconds===S.seconds(S.total,version),'WAV duration');
    assert(buffer.byteLength===44+seconds*16000,'WAV length');
    let nonzero=0;
    for(let i=44;i<buffer.byteLength;i+=2) if(v.getInt16(i,true)!==0) nonzero++;
    assert(nonzero>0,'non-silent WAV');
    audio[version]={bytes:buffer.byteLength,seconds,nonzeroPCM:nonzero};
  }
  return {rows,ticks:ticks.length,audio,practiceFrames:8,overlapComparisonBeats:S.lessons.map(l=>l.release-l.touch)};
}
if(typeof require!=='undefined' && require.main===module) {
  const S=require('../score.js'), sound=require('../sound.js');
  const fs=require('node:fs'),path=require('node:path'),{paperScore,paperMat,practiceCard}=require('./paper.cjs');
  const saved=name=>fs.readFileSync(path.join(__dirname,'../parts',name),'utf8');
  console.log(JSON.stringify({...verify(S),...verifyOutputs(S,sound,paperScore,paperMat,saved,practiceCard)},null,2));
}
