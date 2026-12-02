/* Die Atelier. Ruleset 1. State is rebuilt exclusively from the seed and legal decisions. */
export const MATERIAL = { b: 'Brass', g: 'Glass' };
export const FACES = {
  b: {name:'Brass', b:1}, g: {name:'Glass', g:1},
  bb: {name:'Twin brass', b:2}, gg: {name:'Twin glass', g:2},
  p: {name:'Prism', b:1, g:1}
};
export const REFITS = ['bb','gg','p'];
export const CATALOG = [
  ['Harbour lantern','lantern'], ['Pocket heliostat','sun'], ['Transit sextant','sextant'],
  ['Meridian compass','compass'], ['Tideglass','hourglass'], ['Lunar astrolabe','orbit'],
  ['Survey lens','lens'], ['Sidereal clock','clock']
];
export const LIMIT = 4;
export const ROUNDS = 5;
const requireRule = (ok, message) => { if (!ok) throw Error(message); };
function random(seed) {
  let h = 2166136261;
  for (const ch of seed) h = Math.imul(h ^ ch.charCodeAt(0), 16777619);
  return max => {
    let n;
    do {
      h = (h + 0x6d2b79f5) | 0;
      let t = Math.imul(h ^ h >>> 15, 1 | h);
      t ^= t + Math.imul(t ^ t >>> 7, 61 | t);
      n = (t ^ t >>> 14) >>> 0;
    } while (n >= 4294967296 - 4294967296 % max);
    return n % max;
  };
}
export function plan(seed) {
  requireRule(typeof seed === 'string' && /^[a-zA-Z0-9 _-]{1,40}$/.test(seed) && seed.trim() === seed, 'Use 1–40 letters, digits, spaces, dashes or underscores.');
  const orders = random('orders/' + seed), dice = random('casts/' + seed);
  const catalog = CATALOG.slice();
  return Array.from({length:ROUNDS}, (_, i) => {
    const [name,art] = catalog.splice(orders(catalog.length),1)[0];
    const total = [3,4,4,5,5][i];
    const major = [[2],[3,2],[3,2],[4,3],[4,3]][i];
    const n = major[orders(major.length)];
    const b = orders(2) ? n : total - n;
    return {name, art, b, g:total-b, casts:Array.from({length:LIMIT}, () => [dice(6), dice(6)])};
  });
}
export function start(seed) {
  return {seed, orders:plan(seed), round:0, rolls:0, phase:'ready', pair:null, given:{b:0,g:0},
    faces:['b','g','b','g','b','g'], shims:2, book:[], events:[]};
}
export const current = s => s.orders[s.round];
export const complete = s => ['b','g'].every(m=>s.given[m] >= current(s)[m]);
export const seals = s => s.book.filter(line => line.done).length;
export function options(s, die) {
  const face = FACES[s.faces[s.pair[die]]];
  return Object.keys(MATERIAL).filter(m => face[m] && s.given[m]<current(s)[m]);
}
function closeCast(s) {
  s.pair=null;
  if (!complete(s) && s.rolls<LIMIT) { s.phase='ready'; return; }
  const done=complete(s);
  s.book.push({name:current(s).name, done, given:{...s.given}, rolls:s.rolls});
  if (done) s.shims++;
  s.phase=s.round===ROUNDS-1 ? 'end' : 'shop';
}
export function act(previous, event) {
  requireRule(Array.isArray(event), 'Decision must be an array.');
  const [type,a,b]=event;
  const s={...previous,given:{...previous.given},faces:previous.faces.slice(),book:previous.book.slice(),events:previous.events.concat([event.slice()])};
  if(type==='roll' && event.length===1 && s.phase==='ready') {
    s.pair=current(s).casts[s.rolls]; s.rolls++; s.phase='choose';
  } else if(type==='give' && event.length===3 && s.phase==='choose' && (a===0||a===1) && options(s,a).includes(b)) {
    s.given[b]=Math.min(current(s)[b], s.given[b]+FACES[s.faces[s.pair[a]]][b]); closeCast(s);
  } else if(type==='melt' && event.length===1 && s.phase==='choose') {
    s.shims++; closeCast(s);
  } else if(s.phase==='shop' && ((type==='hold' && event.length===1) ||
    (type==='fit' && event.length===3 && Number.isInteger(a) && a>=0 && a<6 && REFITS.includes(b) && s.faces[a]!==b && s.shims>=2))) {
    if(type==='fit') {s.shims-=2; s.faces[a]=b;}
    s.phase='ready'; s.round++; s.rolls=0; s.given={b:0,g:0}; s.pair=null;
  } else {
    throw Error('Illegal decision for the current casting bench.');
  }
  return s;
}
export function encode(s) { return JSON.stringify({version:1,seed:s.seed,events:s.events},null,2); }
export function decode(raw) {
  requireRule(typeof raw==='string' && raw.length<=16000, 'Run file exceeds 16,000 characters.');
  let r; try {r=JSON.parse(raw);} catch {throw Error('Run file must contain valid JSON.');}
  requireRule(r && r.version===1 && Array.isArray(r.events) && r.events.length<=44, 'Unknown version or invalid decision list.');
  return r.events.reduce((s,e,i)=>{try{return act(s,e);}catch{throw Error('Invalid decision '+(i+1)+'.');}},start(r.seed));
}
export function tally(s) {
  return s.book.reduce((a, x)=>a+x.given.b+x.given.g+(x.done?3:0),s.shims);
}
// Bellman recursion on remaining material and casts. Each ordered pair has weight 1/36.
// The player observes the pair before selecting one useful material.
export function chance(faces, b, g, rolls) {
  const cache = new Map(), counts = {};
  for(const f of faces) counts[f]=(counts[f]||0)+1;
  const kinds=Object.keys(counts);
  function visit(b,g,n) {
    if (!b&&!g) return 1;
    if (!n||b+g>2*n) return 0;
    const key=[b,g,n].join('/');
    if(cache.has(key)) return cache.get(key);
    const skip=visit(b,g,n-1), best={};
    for(const f of kinds) {
      const v=FACES[f];
      best[f]=Math.max(skip, v.b&&b?visit(Math.max(0,b-v.b),g,n-1):0,
        v.g&&g?visit(b,Math.max(0,g-v.g),n-1):0);
    }
    let sum=0;
    for(const x of kinds) for(const y of kinds) sum+=Math.max(best[x],best[y])*counts[x]*counts[y];
    const p=sum/36; cache.set(key,p); return p;
  }
  return visit(b,g,rolls);
}
// Display conditional forecast while two drawn faces are visible.
export function forecast(s) {
  const b=current(s).b-s.given.b, g=current(s).g-s.given.g, left=LIMIT-s.rolls;
  if(s.phase!=='choose') return chance(s.faces,b,g,left);
  let p=chance(s.faces,b,g,left);
  for(const d of [0,1]) for(const m of options(s,d)) {
    const v=FACES[s.faces[s.pair[d]]][m];
    p=Math.max(p,chance(s.faces,m==='b'?Math.max(0,b-v):b,m==='g'?Math.max(0,g-v):g,left));
  }
  return p;
}
