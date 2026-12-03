import {RATE,STOPS,matchLevel,fft} from './dsp.mjs';

export function encodeWav(samples){
  const bytes=new ArrayBuffer(44+samples.length*2), view=new DataView(bytes);
  function label(i,text){for(const c of text)view.setUint8(i++,c.charCodeAt(0));}
  label(0,'RIFF');view.setUint32(4,36+samples.length*2,true);label(8,'WAVE');label(12,'fmt ');
  view.setUint32(16,16,true);view.setUint16(20,1,true);view.setUint16(22,1,true);
  view.setUint32(24,RATE,true);view.setUint32(28,RATE*2,true);view.setUint16(32,2,true);view.setUint16(34,16,true);
  label(36,'data');view.setUint32(40,samples.length*2,true);
  for(let i=0;i<samples.length;i++)view.setInt16(44+2*i,Math.round(Math.min(1,Math.max(-1,samples[i]))*32767),true);
  return bytes;
}
export function decodeWav(bytes){
  const v=new DataView(bytes),u=new Uint8Array(bytes);
  const id=i=>String.fromCharCode(...u.subarray(i,i+4));
  if(u.length<44||id(0)!=='RIFF'||id(8)!=='WAVE')throw Error('请选择 RIFF/WAVE 格式的音频。');
  const boundary=v.getUint32(4,true)+8;
  if(boundary>u.length)throw Error('WAV 文件不完整。');
  let fmt,body;
  for(let i=12;i+8<=boundary;){
    const size=v.getUint32(i+4,true),p=i+8;
    if(p+size>boundary)throw Error('WAV 数据段不完整。');
    if(id(i)==='fmt '&&size>=16)fmt={tag:v.getUint16(p,true),channels:v.getUint16(p+2,true),rate:v.getUint32(p+4,true),stride:v.getUint16(p+12,true),bits:v.getUint16(p+14,true)};
    if(id(i)==='data'&&!body)body={p,size};
    i=p+size+(size%2);
  }
  if(!fmt||!body)throw Error('WAV 缺少格式或音频段。');
  const {tag,channels,rate,stride,bits}=fmt,bps=bits/8;
  if(!(tag===1&&[8,16,24,32].includes(bits)||tag===3&&bits===32)||channels<1||channels>8||rate<4000||rate>192000||stride!==channels*bps)throw Error('支持 4–192 kHz、1–8 声道的 PCM 或 Float32 WAV。');
  const count=body.size/stride;
  if(!Number.isInteger(count)||count<1||count>rate*8)throw Error('请选择 0 至 8 秒内且有样本的完整 WAV。');
  const mono=new Float32Array(count);
  function sample(p){
    if(tag===3)return v.getFloat32(p,true);
    if(bits===8)return (v.getUint8(p)-128)/128;
    if(bits===16)return v.getInt16(p,true)/32768;
    if(bits===32)return v.getInt32(p,true)/2147483648;
    const a=v.getUint8(p)|(v.getUint8(p+1)<<8)|(v.getInt8(p+2)<<16);return a/8388608;
  }
  for(let i=0;i<count;i++) {
    let sum=0;
    for(let k=0;k<channels;k++)sum+=sample(body.p+i*stride+k*bps);
    if(!Number.isFinite(sum)||Math.abs(sum)>channels*32)throw Error('WAV 含无效采样值。');
    mono[i]=sum/channels;
  }
  if(rate===RATE)return matchLevel(mono);
  const factor=RATE/rate, cutoff=Math.min(1,factor)*.95, radius=Math.ceil(12/cutoff);
  const out=new Float32Array(Math.max(1,Math.round(count*factor)));
  for(let i=0;i<out.length;i++){
    const p=i/factor;
    let y=0,total=0;
    for(let j=Math.max(0,Math.ceil(p-radius));j<=Math.min(count-1,Math.floor(p+radius));j++){
      const d=p-j,a=Math.PI*cutoff*d;
      const k=cutoff*(a===0?1:Math.sin(a)/a)*(.5+.5*Math.cos(Math.PI*d/radius));
      y+=mono[j]*k;total+=k;
    }
    out[i]=total?y/total:0;
  }
  return matchLevel(out);
}
export function programme(gens,end){
  const parts=STOPS.filter(g=>g<=end).map(g=>gens.get(g)),gap=Math.round(RATE*.35);
  const out=new Float32Array(parts.reduce((n,a)=>n+a.length,0)+(parts.length-1)*gap);
  let pos=0;
  for(const part of parts){out.set(part,pos);pos+=part.length+gap;}
  return out;
}

export const FREQ_LOW=65,FREQ_HIGH=7400;
export function spectrogram(x,horizon){
  const w=400,h=152,n=1024, values=new Uint8Array(w*h);
  const win=Float64Array.from({length:n},(_,i)=>.5-.5*Math.cos(2*Math.PI*i/(n-1)));
  const r=new Float64Array(n),v=new Float64Array(n);
  const freqs=Array.from({length:h},(_,row)=>FREQ_HIGH*(FREQ_LOW/FREQ_HIGH)**(row/(h-1))*n/RATE);
  for(let col=0;col<w;col++){
    const mid=Math.round(col/(w-1)*(horizon-1));
    if(mid>=x.length+n/2)continue;
    for(let j=0;j<n;j++)r[j]=(x[mid+j-n/2]||0)*win[j];
    v.fill(0);fft(r,v);
    for(let row=0;row<h;row++){
      const k=freqs[row],l=Math.floor(k),u=k-l;
      const amp=((1-u)*Math.hypot(r[l],v[l])+u*Math.hypot(r[l+1],v[l+1]))/(n*.25);
      const db=20*Math.log10(Math.max(amp,1e-10));
      values[row*w+col]=Math.max(0,Math.min(255,Math.round((db+76)/76*255)));
    }
  }
  return {w,h,values};
}

// A and B use the same absolute sample interval, including silence past the source end.
export const PASSAGE_SECONDS=.8, PASSAGE_GAP=.18;
export function pairedPassage(dry,wet,seconds){
  const start=Math.max(0,Math.round(seconds*RATE));
  const count=Math.round(PASSAGE_SECONDS*RATE),gap=Math.round(PASSAGE_GAP*RATE),fade=Math.round(.006*RATE);
  const pair=new Float32Array(2*count+gap);
  function copy(input,offset){
    for(let i=0;i<count&&start+i<input.length;i++){
      const gain=Math.min(1,i/fade,(count-1-i)/fade);
      pair[offset+i]=input[start+i]*gain;
    }
  }
  copy(dry,0);copy(wet,count+gap);
  return pair;
}
