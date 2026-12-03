'use strict';

const PPQ = 96;
const SAMPLE_RATE = 11025;
const ascii = s => Array.from(s, c=>c.charCodeAt(0));
const big = (n,width) => Array.from({length:width},(_,i)=>Math.floor(n/256**(width-i-1))%256);

function vlq(n) {
  const bytes=[n%128];
  while ((n=Math.floor(n/128))>0) bytes.unshift(128+n%128);
  return bytes;
}
function chunk(tag,data) {
  return [...ascii(tag),...big(data.length,4),...data];
}

function midi(reading, bpm, selection='mix') {
  const selected = choice(selection);
  const tempo = Math.round(60000000/bpm);
  const track = data=>chunk('MTrk',[...data,0,255,47,0]);
  const tracks = [track([0,255,81,3,...big(tempo,3)])];
  for (const v of selected) {
    const label=ascii(v===0?'A - Reed':'B - String');
    const data=[0,255,3,label.length,...label,0,192+v,v===0?68:45];
    for (const n of reading.voices[v]) {
      data.push(0,144+v,n.key,82,...vlq(PPQ*n.duration),128+v,n.key,0);
    }
    tracks.push(track(data));
  }
  return Uint8Array.from([...chunk('MThd',[0,1,...big(tracks.length,2),...big(PPQ,2)]),...tracks.flat()]);
}

function choice(selector) {
  if (selector==='a') return [0];
  if (selector==='b') return [1];
  if (selector==='mix') return [0,1];
  throw new Error('Select a, b or mix.');
}

// Fixed pulse boundaries use the same integer tempo field as the MIDI conductor.
function wave(reading,bpm,selection='mix') {
  const selected=choice(selection);
  const topKey=Math.max(...selected.flatMap(v=>reading.voices[v].map(n=>n.key)));
  const topFrequency=440*2**((topKey-69)/12);
  let rate=SAMPLE_RATE;
  while (rate/2<=topFrequency) rate*=2;
  const samplesPerPulse=rate*Math.round(60000000/bpm)/1000000;
  const sampleAt=t=>Math.round(t*samplesPerPulse);
  const frames=sampleAt(Math.max(...selected.map(v=>reading.ends[v])));
  if (frames>rate*240) throw new Error('PCM export exceeds four minutes. Use export-midi or raise the tempo.');
  const channels=selected.length, block=2*channels;
  const data=new Uint8Array(44+frames*block);
  const view=new DataView(data.buffer);
  const tag=(at,s)=>data.set(ascii(s),at);
  const u32=(at,n)=>view.setUint32(at,n,true), u16=(at,n)=>view.setUint16(at,n,true);
  tag(0,'RIFF'); u32(4,data.length-8); tag(8,'WAVE'); tag(12,'fmt ');
  u32(16,16); u16(20,1); u16(22,channels); u32(24,rate);
  u32(28,rate*block); u16(32,block); u16(34,16); tag(36,'data'); u32(40,frames*block);
  // Stereo ensemble puts A on the left and B on the right. Solos use mono.
  selected.forEach((v,ch)=>{
    for (const n of reading.voices[v]) {
      const first=sampleAt(n.start), length=sampleAt(n.end)-first;
      const f=440*2**((n.key-69)/12), nyquist=rate/2;
      const gains=v===0?[0.77,0.11,0.09]:[0.68,0.24,0.08];
      for (let j=0; j<length; j++) {
        const t=j/rate, phase=2*Math.PI*f*t;
        const env=Math.min(1,j/(rate*0.018),(length-1-j)/(rate*0.045));
        let sample=0;
        for (let h=1;h<=3;h++) {
          if (h*f<nyquist) sample+=gains[h-1]*Math.sin(h*phase);
        }
        const amplitude=v===0 ? 0.70+0.10*Math.sin(2*Math.PI*4.4*t) : 0.30+0.70*Math.exp(-2.6*t);
        const value=Math.round(22000*env*amplitude*sample);
        view.setInt16(44+(first+j)*block+ch*2,value,true);
      }
    }
  });
  return data;
}

module.exports={midi,wave,PPQ,SAMPLE_RATE};
