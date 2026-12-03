export const RATE = 32000, BPM = 96, BEAT = 60 / BPM, LENGTH = 8 * BEAT;
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const angleDelta = (a, b) => Math.atan2(Math.sin(a - b), Math.cos(a - b));

export function segment(points, t) {
  let lo = 0, hi = points.length;
  while (lo + 1 < hi) {
    const mid = (lo + hi) >> 1;
    if (points[mid][0] <= t) lo = mid;
    else hi = mid;
  }
  return lo;
}
export function position(points, t) {
  const i = segment(points,t), [at,p] = points[i], next = points[i+1];
  return next ? p + (next[1]-p) * clamp((t-at)/(next[0]-at)) : p;
}
export function read(sample, p) {
  const at = clamp(p) * (sample.length-1), i = Math.floor(at);
  return sample[i] + ((sample[i+1] ?? sample[i]) - sample[i]) * (at-i);
}
// Integrate a binary step function over the last 3 ms, including very short gates.
export function gain(points, t) {
  const width = .003/BEAT;
  let i = segment(points,t), end = t, area = 0;
  while (i >= 0 && end > t-width) {
    const left = Math.max(t-width, points[i][0]);
    area += Math.max(0,end-left)*points[i][1];
    end = left; i--;
  }
  return clamp(area/width);
}
export function render(score,sample,start=0,count=Math.round(LENGTH*RATE),rate=RATE) {
  const out = new Float32Array(count);
  let pi = segment(score.disc,start/(rate*BEAT));
  for (let k=0;k<count;k++) {
    const t = (start+k)/(rate*BEAT);
    while (pi+1<score.disc.length && score.disc[pi+1][0]<=t) pi++;
    const [a,p]=score.disc[pi], next=score.disc[pi+1];
    if (!next || next[1]===p) continue;
    const [b,q]=next;
    const f=clamp((t-a)/(b-a));
    // Taper at rests so a stationary needle never emits a held DC sample.
    const leftRest=pi===0 || score.disc[pi-1][1]===p;
    const rightRest=pi+2>=score.disc.length || score.disc[pi+2][1]===q;
    const fade=clamp(Math.min(leftRest?(t-a)*BEAT/.003:1,rightRest?(b-t)*BEAT/.003:1));
    out[k]=read(sample,p+(q-p)*f)*gain(score.gate,t)*fade;
  }
  return out;
}
export const timbres = [
  ['潮声', 'Tide call'], ['竹击', 'Bamboo taps'], ['玻璃铃', 'Glass bells']
];
export function makeSample(id, rate=RATE) {
  const n=rate, out=new Float32Array(n);
  let phase=0, seed=34371, low=0, peak=0;
  for(let i=0;i<n;i++) {
    const t=i/(n-1);
    seed=(Math.imul(seed,1664525)+1013904223)>>>0;
    const noise=(seed/2147483648)-1;
    low=.75*low+.25*noise;
    let v=0;
    if(id===0) {
      const f=112+47*Math.sin(t*3.6)+15*t;
      phase+=2*Math.PI*f/rate;
      const formant=4.2+2.1*Math.sin(5*t);
      for(let h=1;h<=18;h++) {
        const envelope=.21/h+.56*Math.exp(-((h-formant)**2)/2.1)+.13*Math.exp(-((h-11+2*t)**2)/6);
        v+=envelope*Math.sin(h*phase+.08*h);
      }
      v=(v+.10*low)*(.32+.68*Math.sin(Math.PI*t)**.7);
    } else {
      const taps=id===1?[.01,.32,.57,.76]:[.005,.46];
      for(const [j,onset] of taps.entries()) {
        const age=t-onset;
        if(age<0) continue;
        const hz=(id===1?[196,242,167,225]:[335,445])[j];
        const env=Math.min(1,age/.004)*Math.exp(-age*(id===1?14:5));
        const w=2*Math.PI*hz*age;
        v+=env*(Math.sin(w)+.5*Math.sin(w*(id===1?1.54:2.72))+.23*Math.sin(w*4.13)+noise*Math.exp(-age*140)*.5);
      }
    }
    out[i]=v*clamp(Math.min(t,1-t)/.009); peak=Math.max(peak,Math.abs(out[i]));
  }
  for(let i=0;i<n;i++) out[i]*=.83/peak;
  return out;
}
export function composition() {
  return {format:'cue-cut/1',bpm:BPM,sample:0,
    disc:[[0,.08],[.72,.78],[1.05,.3],[1.65,.63],[1.95,.22],[2,.22],[2.66,.88],[3.04,.34],[3.28,.64],[3.61,.19],[4,.19],[4.34,.61],[4.54,.31],[4.79,.7],[5.06,.29],[5.66,.91],[6,.18],[6.48,.7],[6.78,.35],[7.42,.86],[7.91,.08],[8,.08]],
    gate:[[0,1],[.82,0],[1,1],[1.51,0],[1.68,1],[1.91,0],[2,1],[2.38,0],[2.5,1],[3.12,0],[3.26,1],[3.64,0],[4,1],[4.21,0],[4.36,1],[4.62,0],[4.8,1],[5.23,0],[5.39,1],[5.87,0],[6,1],[6.22,0],[6.38,1],[6.68,0],[6.78,1],[7.73,0]]};
}
export function validate(s) {
  if (!s || s.format!=='cue-cut/1' || s.bpm!==BPM || !Number.isInteger(s.sample) || !timbres[s.sample]) throw Error('动作谱格式、速度或素材编号无效');
  for (const key of ['disc','gate']) {
    const p=s[key];
    if (!Array.isArray(p) || !p.length || p.length>4096 || p[0]?.[0]!==0 || (key==='disc'&&p.at(-1)?.[0]!==8)) throw Error('轨道缺少起止点，或点数超限');
    for (let i=0;i<p.length;i++) {
      const a=p[i];
      if (!Array.isArray(a)||a.length!==2||!a.every(Number.isFinite)||a[0]<0||a[0]>8||a[1]<0||a[1]>1||(i>0&&a[0]<=p[i-1][0])||(key==='gate'&&!Number.isInteger(a[1]))) throw Error('时间点顺序或轨值无效');
    }
  }
  return {format:s.format,bpm:s.bpm,sample:s.sample,disc:s.disc,gate:s.gate};
}
export function wav(pcm, rate=RATE) {
  const bytes=new ArrayBuffer(44+pcm.length*2), d=new DataView(bytes);
  function tag(at,t) {for(let i=0;i<t.length;i++) d.setUint8(at+i,t.charCodeAt(i));}
  tag(0,'RIFF'); d.setUint32(4,bytes.byteLength-8,true); tag(8,'WAVE'); tag(12,'fmt ');
  d.setUint32(16,16,true); d.setUint16(20,1,true); d.setUint16(22,1,true); d.setUint32(24,rate,true); d.setUint32(28,rate*2,true); d.setUint16(32,2,true); d.setUint16(34,16,true); tag(36,'data'); d.setUint32(40,pcm.length*2,true);
  pcm.forEach((v,i)=>d.setInt16(44+2*i,Math.round(clamp(v,-1,1)*32767),true));
  return bytes;
}
