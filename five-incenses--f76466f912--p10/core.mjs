export const groupNames = ['甲','乙','丙','丁','戊'];
export const numerals = ['一','二','三','四','五'];
export const canonical = a => a.map(x=>[...new Set(a)].indexOf(x));
function grow(a) {
  if (a.length===5) return [a];
  return Array.from({length:Math.max(...a)+2}, (_,i)=>grow([...a,i])).flat();
}
export const patterns = grow([0]);
export const serial = a => patterns.findIndex(p=>p.join()===canonical(a).join())+1;
export function judge(truth, guess) {
  if (truth.length!==5 || guess.length!==5 || guess.some(x=>x==null)) throw Error('须选齐五个组标');
  const errors=[];
  for(let i=0;i<5;i++) for(let j=i+1;j<5;j++){
    if ((truth[i]===truth[j]) !== (guess[i]===guess[j])) errors.push([i,j]);
  }
  return {errors,score:10-errors.length};
}
function shuffled(list) {
  const deck = list.slice();
  for(let i=deck.length-1;i>0;i--) {
    const j=Math.floor(Math.random()*(i+1));
    [deck[i],deck[j]]=[deck[j],deck[i]];
  }
  return deck;
}
export function deal(round, previous=[]) {
  const deck=patterns.filter(p=>!previous.includes(serial(p)) && (round===2 || new Set(p).size===round+2));
  const p=shuffled(deck)[0];
  const voices=shuffled([0,1,2,3,4]);
  return p.map(group=>voices[group]);
}
export function motif(a, color='currentColor') {
  const normalized=canonical(a), levels=[...new Set(normalized)];
  let content='';
  for(const level of levels) {
    const cols=normalized.map((g,i)=>g===level?16+i*26:null).filter(x=>x!=null);
    const y=12+level*9;
    for(const x of cols) content+='<path d="M'+x+' 70V'+y+'"/>';
    if(cols.length>1) content+='<path d="M'+cols[0]+' '+y+'H'+cols.at(-1)+'"/>';
  }
  return '<svg aria-hidden="true" viewBox="0 0 136 84" fill="none" stroke="'+color+'" stroke-width="4">'+content+'</svg>';
}
// A shared fundamental and five original spectra. Envelopes differentiate attacks.
export const voices = [
  {name:'圆铃',shape:'长鸣',pulses:1,partials:[1,.14,.08,.02],decay:2.6},
  {name:'竹节',shape:'双叩',pulses:2,partials:[.75,.2,.5,.16,.24],decay:5},
  {name:'砂粒',shape:'三击',pulses:3,partials:[.5,.55,.06,.38,.28,.21],decay:5.6},
  {name:'弦雨',shape:'四拨',pulses:4,partials:[1,.45,.27,.21,.16,.12],decay:3.5},
  {name:'木鱼',shape:'五点',pulses:5,partials:[.9,.04,.4,.04,.26],decay:4.8}
];
export const duration=.94;
export function samples(id,rate) {
  const v=voices[id], data=new Float32Array(Math.round(rate*duration));
  let power=0;
  for(let i=0;i<data.length;i++) {
    const t=i/rate, phase=(i/data.length*v.pulses)%1;
    let wave=0;
    for(let h=0;h<v.partials.length;h++) wave+=v.partials[h]*Math.sin(2*Math.PI*220*(h+1)*t);
    const env=Math.min(phase/.06,1)*Math.exp(-v.decay*phase)*Math.min((1-phase)/.10,1);
    data[i]=wave*env;
    power+=data[i]*data[i];
  }
  const gain=.115/Math.sqrt(power/data.length);
  for(let i=0;i<data.length;i++) data[i]*=gain;
  return data;
}
