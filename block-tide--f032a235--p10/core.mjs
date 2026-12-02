// Bits are NW, NE, SW, SE from least to most significant.
export const LIMIT = 1024;
export const MOTIFS = ['Shoal interference', 'Split estuary', 'Moon pool'];
export const PALETTES = {
  'Prussian tide': ['#f8f1db', '#173f54', '#d85030'],
  'Kelp bed': ['#f5ecd4', '#1d5445', '#bd6429'],
  'Carbon wash': ['#f2ead8', '#312f31', '#827568'],
};
const turn = b => ((b & 1) << 1) | ((b & 2) << 2) | ((b & 4) >> 2) | ((b & 8) >> 1);
const pop = b => (b & 1) + ((b >> 1) & 1) + ((b >> 2) & 1) + ((b >> 3) & 1);
const range = Array.from({length: 16}, (_, i) => i);
export const RULES = {
  'Crosscurrent': range.map(b => pop(b) === 1 ? turn(b) : pop(b) === 3 ? turn(turn(turn(b))) : pop(b) === 2 ? turn(turn(b)) : b),
  'Quarter swell': range.map(b => pop(b) === 2 ? b : turn(b)),
  'Undertow': range.map(b => ({1: 7, 7: 8, 8: 14, 14: 1, 2: 4, 4: 2, 6: 9, 9: 6}[b] ?? b)),
};
function integer(n, min, max, label) {
  if (!Number.isInteger(n) || n < min || n > max) throw Error('Invalid ' + label + '.');
}
export function checkRule(rule) {
  if (!Array.isArray(rule) || rule.length !== 16 || new Set(rule).size !== 16) throw Error('Rule must be a permutation of 0–15.');
  rule.forEach(b => integer(b, 0, 15, 'block'));
}
export function inverse(rule) {
  checkRule(rule);
  const table = [];
  rule.forEach((b, i) => { table[b] = i; });
  return table;
}
export function positions(w, h, x, y) {
  const u = (x + 1) % w, v = (y + 1) % h;
  return [y*w+x, y*w+u, v*w+x, v*w+u];
}
export function blockAt(bits, pos) {
  return bits[pos[0]] | bits[pos[1]]<<1 | bits[pos[2]]<<2 | bits[pos[3]]<<3;
}
export function transform(bits, w, h, phase, table) {
  // Partition blocks are disjoint, including across both torus seams.
  for (let y = phase; y < h; y += 2) {
    const r0 = y*w, r1 = ((y+1)%h)*w;
    for (let x = phase; x < w; x += 2) {
      const u = (x+1)%w;
      const value = table[bits[r0+x] | bits[r0+u]<<1 | bits[r1+x]<<2 | bits[r1+u]<<3];
      bits[r0+x] = value & 1; bits[r0+u] = (value>>1)&1;
      bits[r1+x] = (value>>2)&1; bits[r1+u] = (value>>3)&1;
    }
  }
}
function dimensions(w,h) {
  integer(w,2,128,'width'); integer(h,2,128,'height');
  if (w%2 || h%2) throw Error('Plate dimensions must be even.');
}
function random(seed) {
  let s = seed >>> 0;
  return () => { s = (Math.imul(s, 1664525) + 1013904223) >>> 0; return s/4294967296; };
}
export function makeOrigin(motif, seed, w=112, h=72) {
  dimensions(w,h); integer(seed,0,9999,'seed');
  if (!MOTIFS.includes(motif)) throw Error('Unknown plate.');
  const rng = random(seed), variant = rng()*3.8 + rng()*1.5;
  const bits = new Uint8Array(w*h);
  for (let y=0; y<h; y++) for (let x=0; x<w; x++) {
    const a = (x+0.5)/w, b=(y+0.5)/h;
    let field, mask=true;
    if (motif===MOTIFS[0]) {
      const dx=(a-.47)*1.52, dy=(b-.52)*.95;
      const angle=Math.atan2(dy,dx);
      const radius=Math.hypot(dx,dy);
      field=radius*15.2 + .65*Math.sin(angle*2 + radius*4 + variant*.1) + .29*Math.sin(angle*3 - radius*7);
      mask=radius < .437 + .069*Math.sin(angle + .47) + .033*Math.cos(3*angle + .4);
      const echo=Math.hypot((a-.67)*1.49,b-.32);
      if(echo < .166){field=echo*16+variant*.21; mask=true;}
    } else if(motif===MOTIFS[1]) {
      field=b*12 + 1.8*Math.sin(a*6+variant*.22) + .55*Math.sin(9*a-6*b);
      mask=Math.abs(b-.54+.135*Math.sin(a*8+variant*.2)) < (.195+.16*Math.sin(a*2.8)) && a>.075 && a<.92;
    } else {
      const u=(a-.50)*1.55, v=b-.52;
      const r=Math.hypot(u,v);
      field=(u*.45+v)*12+Math.sin(u*13+v*6+variant*.2)*.7;
      if(r<.235) field=r*17+variant*.23;
      mask=r<.43 && Math.hypot(u+.24,v-.24)>.19;
    }
    bits[y*w+x]=+(mask && field-Math.floor(field)<.57);
  }
  return bits;
}
export function pack(bits) {
  let s='';
  for(let i=0;i<bits.length;i+=4) s+=(bits[i] | bits[i+1]<<1 | bits[i+2]<<2 | bits[i+3]<<3).toString(16);
  return s;
}
export function unpack(str) {
  const bits=new Uint8Array(str.length*4);
  for(let i=0;i<str.length;i++) {
    const b=parseInt(str[i],16);
    for(let k=0;k<4;k++) bits[i*4+k]=(b>>k)&1;
  }
  return bits;
}
export function newPlate(motif=MOTIFS[0], seed=42) {
  const width=112, height=72;
  return readPlate({format:'block-tide/1',width,height,phase:0,generation:0,motif,seed,ink:'Prussian tide',rule:[...RULES.Crosscurrent],origin:pack(makeOrigin(motif,seed,width,height)),strikes:[]});
}
export function readPlate(data) {
  if(data?.format!=='block-tide/1') throw Error('Expected a Block Tide session (version 1).');
  const {width:w,height:h,rule,origin,phase,generation,motif,seed,ink,strikes}=data;
  dimensions(w,h); checkRule(rule);
  integer(phase,0,1,'initial phase'); integer(generation,0,LIMIT,'generation'); integer(seed,0,9999,'seed');
  if(!MOTIFS.includes(motif) || typeof ink!=='string' || !Object.hasOwn(PALETTES,ink)) throw Error('Unknown plate or ink.');
  if(typeof origin!=='string' || origin.length!==w*h/4 || /[^0-9a-f]/.test(origin)) throw Error('Invalid mother plate bitmap.');
  if(!Array.isArray(strikes) || strikes.length>10000) throw Error('Invalid strike ledger (maximum 10,000).');
  const ledger=new Map();
  for(const row of strikes) {
    if(!Array.isArray(row)||row.length!==2) throw Error('Invalid strike entry.');
    const [t,i]=row; integer(t,0,LIMIT,'strike generation'); integer(i,0,w*h-1,'strike cell');
    if(!ledger.has(t)) ledger.set(t,new Set());
    if(ledger.get(t).has(i)) throw Error('Duplicate strike.');
    ledger.get(t).add(i);
  }
  const plate={w,h,rule:[...rule],inv:inverse(rule),origin,bits:unpack(origin),phase,t:0,motif,seed,ink,ledger};
  strikeLayer(plate,0);
  while(plate.t<generation) step(plate,1);
  return plate;
}
export function record(p) {
  const strikes=[];
  for(const [t,indices] of [...p.ledger].sort((a,b)=>a[0]-b[0])) for(const i of [...indices].sort((a,b)=>a-b)) strikes.push([t,i]);
  return {format:'block-tide/1',width:p.w,height:p.h,phase:p.phase,generation:p.t,motif:p.motif,seed:p.seed,ink:p.ink,rule:[...p.rule],origin:p.origin,strikes};
}
function strikeLayer(p,t) {
  for(const i of p.ledger.get(t) || []) p.bits[i]^=1;
}
export function step(p,dir) {
  if(dir!==1 && dir!==-1) throw Error('Step must be +1 or −1.');
  if(dir===1 && p.t<LIMIT) {
    transform(p.bits,p.w,p.h,(p.t+p.phase)%2,p.rule);
    strikeLayer(p,++p.t);
  } else if(dir===-1 && p.t>0) {
    strikeLayer(p,p.t--);
    transform(p.bits,p.w,p.h,(p.t+p.phase)%2,p.inv);
  }
}
export function strike(p,i) {
  integer(i,0,p.w*p.h-1,'strike cell');
  const group=p.ledger.get(p.t) || new Set();
  if(!group.delete(i)) {
    let count=0;
    for(const cells of p.ledger.values()) count+=cells.size;
    if(count>=10000) throw Error('Strike ledger is full.');
    group.add(i);
  }
  if(group.size) p.ledger.set(p.t,group); else p.ledger.delete(p.t);
  p.bits[i]^=1;
}
export function inspect(p,x,y) {
  const phase=(p.t+p.phase)%2;
  const ax=(x-((x+p.w-phase)%2)+p.w)%p.w, ay=(y-((y+p.h-phase)%2)+p.h)%p.h;
  const pos=positions(p.w,p.h,ax,ay), input=blockAt(p.bits,pos);
  return {pos,input,output:p.rule[input],phase};
}
