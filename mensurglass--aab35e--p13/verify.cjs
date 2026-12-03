'use strict';
// Independent hand fixture and byte readers. Run: node verify.cjs
const fs=require('node:fs'),path=require('node:path');
const {parse,edit,analyze,source,validate}=require('./lib/score.cjs');
const {session,artifacts}=require('./lib/session.cjs');
const {wave}=require('./lib/media.cjs');
const expect=(ok,label)=>{if (!ok) throw new Error(label);};
const same=(got,want,label)=>expect(JSON.stringify(got)===JSON.stringify(want),label+
  ': got '+JSON.stringify(got)+' expected '+JSON.stringify(want));
function rejects(fn,label) {try {fn();} catch(e){return;} throw new Error(label+' should reject');}
const durations=[[2,4,6,1,2,1,2,4,2,1,6],[3,3,6,1,2,1,3,6,3,1,6]];
const starts=[[0,2,6,12,13,15,16,18,22,24,25],[0,3,6,12,13,15,16,19,25,28,29]];
const pitches=[[62,65,69,67,65,64,62,60,62,57,62],[55,58,62,60,58,57,55,53,55,50,55]];

function readMidi(bytes) {
  let p=0;
  const byte=()=>{expect(p<bytes.length,'truncated MIDI');return bytes[p++];};
  const number=n=>{let x=0;while(n--) x=x*256+byte();return x;};
  const tag=()=>String.fromCharCode(byte(),byte(),byte(),byte());
  const vlq=()=>{let x=0;for(let i=0;i<4;i++){const b=byte();x=x*128+(b&127);if(b<128)return x;}throw Error('bad VLQ');};
  same(tag(),'MThd','header'); same(number(4),6,'header bytes'); same(number(2),1,'SMF format');
  const count=number(2),division=number(2),tracks=[];
  for(let i=0;i<count;i++) {
    same(tag(),'MTrk','track header');
    const length=number(4),end=p+length,notes=[],active=new Map();
    let time=0,tempo=null,closed=false,program=null;
    while(p<end) {
      time+=vlq(); const status=byte();
      if(status===255) {
        const type=byte(),n=vlq();
        if(type===81) {same(n,3,'tempo bytes');tempo=number(n);}
        else {for(let j=0;j<n;j++) byte();}
        if(type===47) {same(p,end,'end-of-track boundary');closed=true;}
      } else if ((status>>4)===12) program=byte();
      else {
        const key=byte(),velocity=byte(),channel=status&15;
        if((status>>4)===9 && velocity) {
          expect(!active.has(key),'duplicate attack');active.set(key,{key,channel,start:time});
        } else {
          expect((status>>4)===8 || ((status>>4)===9 && !velocity),'note off');
          const e=active.get(key);expect(e&&e.channel===channel,'matching attack');
          notes.push({...e,end:time});active.delete(key);
        }
      }
    }
    expect(closed && active.size===0,'no stuck notes');tracks.push({tempo,notes,program});
  }
  same(p,bytes.length,'MIDI length');return {division,tracks};
}
function readWave(raw) {
  const data=new DataView(raw.buffer,raw.byteOffset,raw.byteLength);
  const tag=i=>String.fromCharCode(...raw.slice(i,i+4));
  const u16=i=>data.getUint16(i,true),u32=i=>data.getUint32(i,true);
  same([tag(0),tag(8),tag(12),tag(36)],['RIFF','WAVE','fmt ','data'],'PCM tags');
  same([u32(4)+8,u32(40)+44],[raw.length,raw.length],'PCM sizes');
  same([u16(20),u16(34)],[1,16],'linear PCM16');
  const channels=u16(22),rate=u32(24),frames=u32(40)/(2*channels);
  same([u32(28),u16(32)],[rate*channels*2,channels*2],'PCM alignment');
  return {channels,rate,frames,at:(frame,ch)=>data.getInt16(44+(frame*channels+ch)*2,true)};
}
function checkAudio(files) {
  const a=readWave(files['a.wav']), b=readWave(files['b.wav']), mix=readWave(files['mix.wav']);
  same([a.channels,b.channels,mix.channels],[1,1,2],'channel counts');
  same([a.rate,b.rate,mix.rate],[11025,11025,11025],'fixture rate');
  const sample=p=>Math.round(p*11025*357143/1000000);
  same([a.frames,b.frames,mix.frames],[sample(31),sample(35),sample(35)],'render lengths');
  for (let frame=0;frame<mix.frames;frame++) {
    expect(mix.at(frame,0)===(frame<a.frames?a.at(frame,0):0),'left stem or solo tail');
    expect(mix.at(frame,1)===b.at(frame,0),'right stem');
  }
  for (const [v,pcm] of [a,b].entries()) {
    for (const [i,t] of starts[v].entries()) {
      const begin=sample(t),end=sample(t+durations[v][i]);
      expect(pcm.at(begin,0)===0&&pcm.at(end-1,0)===0,'articulation boundary');
      // Positive zero crossings of the rendered waveform give an independent pitch estimate.
      const first=begin+350,last=Math.min(first+2756,end-350);
      let crosses=0;
      for (let k=first+1;k<last;k++) if(pcm.at(k-1,0)<=0&&pcm.at(k,0)>0) crosses++;
      const hz=pcm.rate*crosses/(last-first);
      const expected=440*Math.pow(2,(pitches[v][i]-69)/12);
      expect(Math.abs(hz-expected)<pcm.rate/(last-first)+0.05,'PCM pitch at '+v+' #'+(i+1));
    }
  }
}
function verify(score,files) {
  const r=analyze(score);
  same(r.voices.map(v=>v.map(n=>n.duration)),durations,'22 hand durations');
  same(r.voices.map(v=>v.map(n=>n.start)),starts,'22 hand starts');
  same(r.voices.map(v=>v.map(n=>n.key)),pitches,'22 concert pitches');
  same(r.ends,[31,35],'voice ends');
  same(r.meetings.map(s=>s.start),[0,6,12,13,15,16,25],'true joint attacks');
  same(r.segments.map(s=>s.start),[0,2,3,6,12,13,15,16,18,19,22,24,25,28,29,31],'all vertical boundaries');
  for (const s of r.segments) {
    const want=[0,1].map(v=>{
      const i=starts[v].findIndex((k,i)=>k<=s.start && k+durations[v][i]>s.start);
      return i<0?null:i+1;
    });
    same(s.sounding.map(e=>e&&e.id),want,'held source IDs @'+s.start);
    same(s.interval,want.includes(null)?null:pitches[0][want[0]-1]-pitches[1][want[1]-1],'vertical semitones @'+s.start);
  }
  rejects(()=>parse('[D4/s F4/s'),'unclosed group');
  rejects(()=>parse('[D4/b E4/m]'),'unsupported level skip');
  rejects(()=>edit(score,['insert','8','F4/m']),'split pair');
  rejects(()=>edit(score,['cut','11']),'remove locked target');
  rejects(()=>edit(score,['marks','a','2','5']),'invalid mensuration');
  let opened,written,played;
  const ui=session(score,{save:(p,v)=>opened=JSON.parse(v),open:()=>opened,
    export:(p,v)=>written=v,listen:(key,v)=>{played=v;return key;}});
  ui.command('ungroup 8');same(analyze(ui.current()).lock.map(e=>e.start),[27,25],'group changes target');
  ui.command('undo');ui.command('insert 7 E4/m');
  same(analyze(ui.current()).lock.map(e=>e.start),[26,26],'insert moves target');
  ui.command('save my score.json');ui.command('undo');ui.command('open my score.json');
  same(analyze(ui.current()).lock.map(e=>e.start),[26,26],'saved lock');
  const before=JSON.stringify(ui.current());
  rejects(()=>ui.command('group 1 2'),'overlap');
  same(JSON.stringify(ui.current()),before,'edit rollback');
  ui.command('export-midi /draft');expect(written['mix.mid']&&!written['mix.wav'],'MIDI-only session export');
  ui.command('listen b');expect(readWave(played).channels===1,'solo audition handoff');
  expect(ui.command('at 34').includes('A rest'),'solo tail query');
  const editKeys=session(score,{});
  editKeys.command('set 1 E4/s');same(editKeys.current().notes[0].key,64,'edit pitch');
  editKeys.command('marks a 2 2');same(analyze(editKeys.current()).voices[0][1].duration,2,'change actual note length');
  editKeys.command('transpose b 0');same(analyze(editKeys.current()).voices[1][0].key,64,'concert transpose');
  editKeys.command('unlock');editKeys.command('ungroup 8');editKeys.command('group 8 9');
  editKeys.command('cut 10');expect(editKeys.current().notes.every(n=>n.id!==10),'delete ungrouped sign');
  editKeys.command('source [D4/m E4/m]');same(editKeys.current().lock,null,'replacement clears lock');
  editKeys.command('marks a 3 3');same(analyze(editKeys.current()).voices[0].map(e=>e.duration),[1,2],'alteration at minima level');
  for(const [t,p] of [[2,2],[2,3],[3,2],[3,3]]) {
    const sample=edit(parse('D4/b E4/s F4/m'),['marks','a',String(t),String(p)]);
    same(analyze(sample).voices[0].map(n=>n.duration),[t*p,p,1],'four signs');
  }
  let backwards=edit(parse('[D4/m E4/s]'),['marks','a','3','3']);
  same(analyze(backwards).voices[0].map(n=>n.duration),[1,2],'preceding short imperfection');
  const high=parse('G9/m');const hi=readWave(wave(analyze(high),high.bpm,'a'));
  expect(hi.rate/2>12544 && hi.at(260,0)!==0,'highest MIDI pitch renders');
  for (const [key,selected] of [['a',[0]],['b',[1]],['mix',[0,1]]]) {
    const {division,tracks}=readMidi(files[key+'.mid']);
    same(division,96,'quarter/minima ticks');same(tracks.length,selected.length+1,'track count');
    same(tracks[0].tempo,357143,'tempo microseconds');
    selected.forEach((v,i)=>{
      const track=tracks[i+1];
      same(track.program,[68,45][v],'GM program');
      same(track.notes,starts[v].map((s,j)=>({key:pitches[v][j],channel:v,start:s*96,end:(s+durations[v][j])*96})),
        'decoded '+key+' track '+(i+1));
    });
  }
  checkAudio(files);
  const restored=validate(JSON.parse(files['score.json']));
  same(source(restored),source(score),'round trip source');same(restored.lock,score.lock,'round trip target');
  const fresh=artifacts(restored,true);
  for (const [k,expected] of Object.entries(fresh)) {
    const actual=files[k];expect(actual!==undefined&&actual.length===expected.length,'asset size '+k);
    if (typeof expected==='string') same(actual,expected,k);
    else for (let i=0;i<expected.length;i++) expect(actual[i]===expected[i],'asset bytes '+k);
  }
  return 'PASS | 22 hand durations and pitches | 16 vertical intervals | 7 joint attacks | stable locks and reversible edits | 3 decoded MIDI files | 22 PCM pitch and articulation checks | all stereo frames match stems | 9 reproducible assets';
}
function main() {
  const dir=path.join(__dirname,'examples','reed');
  const files={};
  for (const filename of fs.readdirSync(dir)) {
    files[filename]=fs.readFileSync(path.join(dir,filename),/\.(json|txt)$/.test(filename)?'utf8':undefined);
  }
  console.log(verify(JSON.parse(files['score.json']),files));
}
if(require.main===module) main();
module.exports={verify,readMidi,readWave,main};
