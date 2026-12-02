import {board, trace, legalMasks, nearest, solutions} from './engine.js';
export const charts = [
  {name:"Pilot’s Reach",n:3,fixed:[2,6],par:2,rings:0,start:35,pairs:[[0,11],[1,4],[2,3],[5,6],[7,10],[8,9]],selected:1},
  {name:"Lantern Inlet",n:3,fixed:[0,8],par:3,rings:1,start:271,pairs:[[0,11],[1,4],[2,3],[5,6],[7,10],[8,9]],selected:2},
  {name:"The Narrows",n:4,fixed:[0,3,5,10,12,15],par:4,rings:0,start:33847,pairs:[[0,15],[1,6],[2,5],[3,4],[7,8],[9,14],[10,13],[11,12]],selected:2},
  {name:"Twin Anchorages",n:4,fixed:[1,6,9,14],par:5,rings:2,start:33965,pairs:[[0,15],[1,8],[2,3],[4,5],[6,7],[9,10],[11,12],[13,14]],selected:3},
  {name:"Last Sounding",n:4,fixed:[0,5,10,15],par:6,rings:1,start:33967,pairs:[[0,15],[1,14],[2,13],[3,12],[4,5],[6,9],[7,8],[10,11]],selected:1}
];
const cache = new Map();
export function openChart(index, seed = 0) {
  if (!Number.isInteger(index) || !charts[index]) throw new RangeError('Unknown chart.');
  if (!Number.isInteger(seed) || seed < 0 || seed > 0xffffffff) throw new RangeError('Invalid seed.');
  const original = charts[index];
  if (!cache.has(index)) {
    const b = board(original.n), answers = solutions(original,b);
    cache.set(index,{b,answers});
  }
  const common = cache.get(index);
  if (!seed) return {...original,...common,index,seed};
  if (!common.variations) {
    common.variations = legalMasks(original).filter(mask => mask !== original.start && nearest(mask,common.answers).distance === original.par);
  }
  const start = common.variations[(Math.imul(seed,2654435761)>>>0) % common.variations.length];
  const routes = trace(common.b,start).paths;
  const selected = routes.filter(p=>!original.pairs.some(([a,b])=>a===p.start && b===p.end)).sort((a,b)=>b.arcs.length-a.arcs.length)[0]?.start ?? 0;
  return {...original,...common,start,selected,seed,index};
}
export function restore(level, record) {
  if (!record || record.version !== 1 || record.index !== level.index || record.seed !== level.seed ||
      !Array.isArray(record.history) || record.history.some(tile => !Number.isInteger(tile) || tile < 0 || tile >= level.n**2 || level.fixed.includes(tile)) ||
      !Number.isSafeInteger(record.hints) || record.hints < 0) return null;
  let mask = level.start;
  for (const tile of record.history) {
    if (level.answers.includes(mask)) return null;
    mask ^= 1 << tile;
  }
  return {mask,history:record.history.slice(),hints:record.hints};
}
