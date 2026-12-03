export const RATE = 16000;
export const STOPS = [0, 1, 4, 8];
const TAU = Math.PI * 2;

export const ROOMS = {
  stair: { title: '水泥楼梯间', name: 'STAIRWELL', code:'A', dims:[5,8,9],
    description: '狭高的折返空间，低音沿梯井滞留。',
    taps: [[.018,.24],[.042,-.19],[.074,.16],[.116,.10]], modes: [[197,.16,.0028],[391,.12,.0024],[731,.10,.0017]], tail:.68 },
  cistern: { title: '拱顶蓄水池', name: 'CISTERN', code:'B', dims:[8,10,5],
    description: '拱壁的长余音在中低频合拢。',
    taps:[[.026,.27],[.058,.18],[.095,-.16],[.143,.13]], modes:[[254,.23,.0028],[509,.19,.0019],[769,.13,.0016]], tail:.85 },
  booth: { title:'木壁小室', name: 'TIMBER BOOTH', code:'C', dims:[5,5,4],
    description:'近距离的反射保留短促起音，木壁染亮高频。',
    taps:[[.009,.22],[.023,-.15],[.037,.12]], modes:[[466,.09,.0040],[937,.075,.0035],[1397,.06,.0028]], tail:.42 }
};

export function fft(re, im, inverse=false) {
  const n = re.length;
  for (let i=1,j=0;i<n;i++) {
    let bit=n>>1;
    for (;j & bit;bit>>=1) j^=bit;
    j^=bit;
    if(i<j){[re[i],re[j]]=[re[j],re[i]];[im[i],im[j]]=[im[j],im[i]];}
  }
  for(let span=2;span<=n;span*=2){
    const angle=(inverse?TAU:-TAU)/span, stepR=Math.cos(angle), stepI=Math.sin(angle);
    for(let start=0;start<n;start+=span){
      let wr=1,wi=0;
      for(let k=start;k<start+span/2;k++){
        const j=k+span/2, r=re[j]*wr-im[j]*wi, v=re[j]*wi+im[j]*wr;
        re[j]=re[k]-r; im[j]=im[k]-v; re[k]+=r; im[k]+=v;
        const next=wr*stepR-wi*stepI; wi=wr*stepI+wi*stepR;wr=next;
      }
    }
  }
  if(inverse) for(let i=0;i<n;i++){re[i]/=n;im[i]/=n;}
}

export function convolve(input, ir, limit=input.length+ir.length-1, cache=new Map()){
  const full=input.length+ir.length-1, n=2**Math.ceil(Math.log2(full));
  const r=new Float64Array(n), v=new Float64Array(n);
  r.set(input); fft(r,v);
  let pair=cache.get(n);
  if(!pair){const a=new Float64Array(n), b=new Float64Array(n);a.set(ir);fft(a,b);pair=[a,b];cache.set(n,pair);}
  const [a,b]=pair;
  for(let i=0;i<n;i++){const real=r[i]*a[i]-v[i]*b[i];v[i]=r[i]*b[i]+v[i]*a[i];r[i]=real;}
  fft(r,v,true);
  const out=Float32Array.from(r.subarray(0,Math.min(full,limit)));
  if(out.length<full) {
    const fade=Math.min(out.length,Math.round(.04*RATE));
    for(let i=0;i<fade;i++) out[out.length-fade+i]*=.5+.5*Math.cos(Math.PI*i/Math.max(1,fade-1));
  }
  return out;
}

export function levels(x){
  let power=0,peak=0;
  for(const v of x){power+=v*v;peak=Math.max(peak,Math.abs(v));}
  return {rms:Math.sqrt(power/Math.max(x.length,1)),peak};
}
export function matchLevel(x){
  const {rms,peak}=levels(x);
  if(!peak) return x;
  const gain=Math.min(.115/rms,.88/peak);
  for(let i=0;i<x.length;i++)x[i]*=gain;
  return x;
}
export function response(room) {
  const out=new Float32Array(Math.ceil(room.tail*RATE));
  out[0]=1;
  for(const [delay,amp] of room.taps)out[Math.round(delay*RATE)]+=amp;
  for(const [f,decay,gain] of room.modes){
    for(let i=0;i<out.length;i++){
      const t=i/RATE;
      out[i]+=gain*Math.cos(TAU*f*t)*Math.exp(-t/decay)*Math.min(1,t/.003,(room.tail-t)/.035);
    }
  }
  return out;
}

// A breathy harmonic source moves between formants. The hand score offsets knocks from syllables.
export function original(){
  const out=new Float32Array(4.55*RATE);
  let seed=86213;
  function noise(){seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/2147483648-1;}
  function vowel(start,duration,pitch,end,formants,amp){
    let phase=0,previous=0;
    const n=Math.round(duration*RATE), offset=Math.round(start*RATE);
    for(let i=0;i<n;i++){
      const t=i/RATE,u=t/duration;
      const f=pitch+(end-pitch)*u+1.5*Math.sin(TAU*5*t)+3*Math.sin(Math.PI*u);
      phase+=TAU*f/RATE;
      let sum=0;
      for(let h=1;h<=34;h++){
        let weight=.15/h**1.5;
        for(const [center,width,gain] of formants){
          const d=(h*f-center*(1+.035*Math.sin(Math.PI*u)))/width;
          weight+=gain*Math.exp(-.5*d*d)/Math.sqrt(h);
        }
        sum+=weight*Math.sin(phase*h+.31*h);
      }
      const white=noise(), air=white-previous;previous=white;
      const gate=Math.min(1,t/.055,(duration-t)/.15);
      const breath=.025+.13*Math.exp(-t/.045);
      out[offset+i]+=amp*gate*(.8+.2*Math.sin(Math.PI*u))*(sum+air*breath);
    }
  }
  function knock(start,amp,pitch,wood){
    const n=Math.round((wood?.29:.54)*RATE), offset=Math.round(start*RATE);
    for(let i=0;i<n;i++){
      const t=i/RATE;
      const ring=Math.sin(TAU*pitch*t)*Math.exp(-t/(wood?.032:.12))
        +.36*Math.sin(TAU*pitch*2.71*t)*Math.exp(-t/.046)
        +.15*Math.sin(TAU*pitch*4.18*t)*Math.exp(-t/.026);
      out[offset+i]+=amp*(ring+noise()*.82*Math.exp(-t/.006))*Math.min(1,t/.0013);
    }
  }
  knock(.12,.67,211,true);knock(.39,.43,255,true);
  vowel(.78,.66,146,130,[[335,82,1.2],[775,95,.69],[2230,150,.30]],.37);
  knock(1.61,.33,697,false);
  vowel(1.83,.74,162,149,[[745,105,1.25],[1210,120,.89],[2480,170,.49]],.38);
  knock(2.72,.44,226,true);knock(2.91,.22,682,false);
  vowel(3.09,.88,165,128,[[310,75,1.25],[2190,170,1.09],[2980,180,.55]],.40);
  knock(4.12,.38,489,true);
  return matchLevel(out);
}

export function generations(source,ir){
  const result=new Map([[0,source]]), cache=new Map(), limit=source.length+2*RATE;
  let prev=source;
  for(let g=1;g<=8;g++){
    prev=matchLevel(convolve(prev,ir,limit,cache));
    if(STOPS.includes(g))result.set(g,prev);
  }
  return result;
}
