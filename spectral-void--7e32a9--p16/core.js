(function () {
'use strict';
const size=512, hop=128, bins=size/2+1;
const win=Float64Array.from({length:size},(_,i)=>.5-.5*Math.cos(2*Math.PI*i/size));
function fft(re,im,inverse=false) {
  const n=re.length;
  for(let i=1,j=0;i<n;i++) {
    let bit=n>>1;
    for(;j&bit;bit>>=1) j^=bit;
    j^=bit;
    if(i<j) { [re[i],re[j]]=[re[j],re[i]]; [im[i],im[j]]=[im[j],im[i]]; }
  }
  for(let span=2;span<=n;span*=2) {
    const angle=(inverse?2:-2)*Math.PI/span;
    for(let k=0;k<span/2;k++) {
      const wr=Math.cos(angle*k),wi=Math.sin(angle*k);
      for(let i=k;i<n;i+=span) {
        const j=i+span/2,r=re[j]*wr-im[j]*wi,m=re[j]*wi+im[j]*wr;
        re[j]=re[i]-r; im[j]=im[i]-m; re[i]+=r; im[i]+=m;
      }
    }
  }
  if(inverse) for(let i=0;i<n;i++) { re[i]/=n;im[i]/=n; }
}
function analysis(samples) {
  if(!samples.length) throw Error('Audio contains no samples.');
  const frames=[];
  for(let start=-size+hop;start<samples.length;start+=hop) {
    const re=new Float64Array(size),im=new Float64Array(size);
    for(let i=0;i<size;i++) re[i]=(samples[start+i]??0)*win[i];
    fft(re,im);
    frames.push({start,re:re.slice(0,bins),im:im.slice(0,bins)});
  }
  return {length:samples.length,frames};
}
function synthesize(spectrum,mask) {
  const sum=new Float64Array(spectrum.length), weights=new Float64Array(spectrum.length);
  const re=new Float64Array(size), im=new Float64Array(size);
  for(const [frame,{start,re:srcR,im:srcI}] of spectrum.frames.entries()) {
    for(let b=0;b<bins;b++) {
      const gain=mask.get(frame*bins+b)??1;
      re[b]=srcR[b]*gain; im[b]=srcI[b]*gain;
      if(b>0 && b<size/2) {re[size-b]=re[b]; im[size-b]=-im[b];}
    }
    fft(re,im,true);
    for(let i=Math.max(0,-start);i<Math.min(size,spectrum.length-start);i++) {
      sum[start+i]+=re[i]*win[i]; weights[start+i]+=win[i]**2;
    }
  }
  return Float32Array.from(sum,(x,i)=>x/weights[i]);
}
function tone(rate,duration,partials) {
  return Float32Array.from({length:Math.round(rate*duration)},(_,i)=>
    partials.reduce((sum,[frequency,amplitude])=>sum+amplitude*Math.sin(i*2*Math.PI*frequency/rate),0));
}
function demo(rate=16000) {
  return Float32Array.from({length:4*rate},(_,i)=>{
    const t=i/rate, pulse=t%1, envelope=Math.sin(Math.PI*pulse)**2;
    const notes=[330,392,440,294];
    const phase=2*Math.PI*(notes[Math.floor(t)]*pulse+55*pulse*pulse);
    return envelope*(.34*Math.sin(phase)+.17*Math.sin(2*phase)+.10*Math.sin(3*phase))+
      .09*Math.sin(Math.PI*t/4)**2*Math.sin(2*Math.PI*(1450*t+390*t*t));
  });
}
function wav(samples,rate) {
  const bytes=new ArrayBuffer(44+samples.length*2), view=new DataView(bytes);
  const label=(p,s)=>[...s].forEach((c,i)=>view.setUint8(p+i,c.charCodeAt(0)));
  label(0,'RIFF');view.setUint32(4,bytes.byteLength-8,true);label(8,'WAVE');label(12,'fmt ');
  view.setUint32(16,16,true);view.setUint16(20,1,true);view.setUint16(22,1,true);
  view.setUint32(24,rate,true);view.setUint32(28,rate*2,true);view.setUint16(32,2,true);
  view.setUint16(34,16,true);label(36,'data');view.setUint32(40,samples.length*2,true);
  samples.forEach((x,i)=>view.setInt16(44+2*i,Math.round(Math.max(-1,Math.min(1,x))*(x<0?32768:32767)),true));
  return bytes;
}
const api={size,hop,bins,tone,demo,analysis,synthesize,wav};
if(typeof module==='object') module.exports=api; else globalThis.SpectralVoid=api;
})();
