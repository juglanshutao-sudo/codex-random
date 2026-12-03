/* Shared scalar DSP. Positions are source-frame indices, including the last frame. */
(function (root) {
  "use strict";
  const rate = 32000;
  const clone = item => JSON.parse(JSON.stringify(item));
  const presets = [
    ["Velvet relay", [7,78,24,68,18,83,83,32,62], "1110110011010111"],
    ["Open pendulum", [8,76,8,76,8,76,8,76,8], "1111111111111111"],
    ["Copper stencil", [8,76,8,76,8,76,8,76,8], "1100110011001100"]
  ].map(([name, positions, gates]) => ({version:1, name, source:"wax-syllable-1", bpm:96, positions, gates}));
  presets.push({...presets[1],version:2,name:"Afterbeat hinge",timing:[0,3,4,6,8,10,12,14,16]});
  const even = Object.freeze([0,2,4,6,8,10,12,14,16]);
  function times(score) { return score.version===1 ? even : score.timing; }
  function check(score) {
    if (!score || ![1,2].includes(score.version) || score.source !== "wax-syllable-1") throw Error("Use a version 1 or 2 Wax syllable score.");
    if(score.version===2){
      const t=score.timing;
      if(!Array.isArray(t)||t.length!==9||t[0]!==0||t[8]!==16||
        !t.every((v,k)=>Number.isInteger(v)&&(k===0||v>t[k-1]))) {
        throw Error("Use nine strictly increasing sixteenth-note times from 0 to 16.");
      }
    }
    if (typeof score.name !== "string" || !score.name.trim() || score.name.length > 64) throw Error("Give the phrase a name of 1–64 characters.");
    if (!Number.isInteger(score.bpm) || score.bpm < 45 || score.bpm > 180) throw Error("Tempo must be a whole number from 45 to 180 BPM.");
    if (!Array.isArray(score.positions) || score.positions.length !== 9 || !score.positions.every(n => Number.isFinite(n) && n >= 0 && n <= 100)) throw Error("Use nine source positions between 0 and 100 percent.");
    if (typeof score.gates !== "string" || !/^[01]{16}$/.test(score.gates)) throw Error("The fader needs sixteen open or closed steps.");
    return score;
  }
  function segmentAt(timing, tick) {
    let segment=0;
    while(segment<7 && tick>=timing[segment+1]) segment++;
    return segment;
  }
  function interpolate(positions,timing,segment,tick) {
    const fraction=(tick-timing[segment])/(timing[segment+1]-timing[segment]);
    return positions[segment]+(positions[segment+1]-positions[segment])*fraction;
  }
  function positionAt(score,tick){
    const t=times(score);
    return interpolate(score.positions,t,segmentAt(t,tick),tick);
  }
  function source() {
    const samples = new Float32Array(rate);
    let phase = 0, seed = 197071, previous = 0, max = 0;
    for (let i = 0; i < rate; i++) {
      const t = i / rate;
      seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
      const noise = (seed / 4294967296 - 0.5);
      phase += 2 * Math.PI * (103 + 102 * Math.exp(-4*t) + 21*t) / rate;
      const f0 = 103 + 102 * Math.exp(-4*t) + 21*t;
      const centers = [520 + 300 * Math.sin(Math.PI*t), 2050 - 980*t, 2670];
      let voice = 0;
      for (let h = 1; h <= 20; h++) {
        const weight = centers.reduce((sum,c,k) => sum + [1,.66,.27][k] * Math.exp(-.5*((h*f0-c)/[150,205,240][k])**2), 0);
        voice += (0.7/h + weight*.37) * Math.sin(h*phase) / Math.sqrt(h);
      }
      const attack = Math.min(1,t/.022), tail = Math.min(1,(1-t)/.11);
      const breath = (noise-previous)*Math.exp(-t*29)*.32;
      previous = noise;
      samples[i] = attack*tail*(voice*(.25+.68*Math.exp(-2.6*t))+breath);
      max = Math.max(max,Math.abs(samples[i]));
    }
    for(let i=0;i<samples.length;i++) samples[i] *= .82/max;
    return samples;
  }
  function sampleAt(input, position) {
    if (!Number.isFinite(position) || position < 0 || position > input.length-1) throw Error("Read head outside source.");
    const lo = Math.floor(position), fraction = position-lo;
    return input[lo] + fraction * (input[Math.min(lo+1,input.length-1)] - input[lo]);
  }
  function render(score, input, sampleRate=rate, edgeMs=3) {
    check(score);
    if (!input || input.length < 2 || !Number.isInteger(sampleRate) || sampleRate<1 || !Number.isFinite(edgeMs) || edgeMs<0) throw Error("Invalid audio buffer or clock.");
    const frames = Math.round(sampleRate*240/score.bpm), audio = new Float32Array(frames);
    const edges = Array.from({length:17}, (_,k)=>Math.ceil(k*frames/16));
    const positions = score.positions.map(n=>n/100*(input.length-1));
    const timing=times(score);
    const segments=Array.from({length:16},(_,k)=>segmentAt(timing,k));
    const active = [...score.gates].map((g,k)=>g==="1" && positions[segments[k]] !== positions[segments[k]+1]);
    const fadeFrames = Math.round(edgeMs*sampleRate/1000);
    for (let cell=0;cell<16;) {
      if (!active[cell]) { cell++; continue; }
      const first = cell;
      while(cell<16 && active[cell]) cell++;
      const start=edges[first], end=edges[cell];
      for(let i=start;i<end;i++) {
        const tick=i*16/frames;
        const p=interpolate(positions,timing,segments[Math.floor(tick)],tick);
        const envelope = fadeFrames ? Math.min(1,(i-start)/fadeFrames,(end-1-i)/fadeFrames) : 1;
        audio[i]=sampleAt(input,p)*envelope;
      }
    }
    return audio;
  }
  function wav(samples, sampleRate=rate) {
    const buf = new ArrayBuffer(44+2*samples.length), dv = new DataView(buf);
    const tag=(offset,s)=>[...s].forEach((c,i)=>dv.setUint8(offset+i,c.charCodeAt(0)));
    tag(0,"RIFF"); dv.setUint32(4,buf.byteLength-8,true); tag(8,"WAVE"); tag(12,"fmt ");
    dv.setUint32(16,16,true);dv.setUint16(20,1,true);dv.setUint16(22,1,true);
    dv.setUint32(24,sampleRate,true);dv.setUint32(28,sampleRate*2,true);
    dv.setUint16(32,2,true);dv.setUint16(34,16,true);tag(36,"data");dv.setUint32(40,samples.length*2,true);
    samples.forEach((v,i)=>dv.setInt16(44+2*i,Math.round(Math.max(-1,Math.min(1,v))*32767),true));
    return new Uint8Array(buf);
  }
  const api={rate,clone,presets,times,positionAt,source,check,sampleAt,render,wav};
  if(typeof module!=="undefined" && module.exports) module.exports=api; else root.Needle=api;
})(globalThis);
