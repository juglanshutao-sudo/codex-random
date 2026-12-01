import {record,restore,score} from './engine.mjs';

export function sameRoute(a,b) {
  return a.seed===b.seed && a.history.length===b.history.length &&
    a.history.every((action,index)=>action===b.history[index]);
}

// Rebuild scores from legal actions, so older exports and stale derived fields
// use the same scoring rules as the visible game.
export function seedRecords(seed,saved,current) {
  const runs=[];
  for(const data of Array.isArray(saved)?saved.slice(0,2):[]) {
    try {
      const state=restore(data);
      if(state.seed===seed && state.status!=='walking' && !runs.some(r=>sameRoute(r,state))) runs.push(state);
    } catch { /* A corrupt local record does not discard the other route. */ }
  }
  if(current?.seed===seed && current.status!=='walking' && !runs.some(r=>sameRoute(r,current))) runs.push(current);
  return runs.sort((a,b)=>score(b)-score(a) || a.turn-b.turn || b.energy-a.energy).slice(0,2);
}
export function readRecords(seed,current,storage) {
  const key='cairn-courier-record-1:'+seed;
  let payload=[];
  try {payload=JSON.parse(storage.getItem(key) || '[]');} catch { /* New shelf or unavailable storage. */ }
  const ranked=seedRecords(seed,payload,current);
  if(current?.status!=='walking' && ranked.length) {
    try {storage.setItem(key,JSON.stringify(ranked.map(record)));} catch { /* Export remains usable. */ }
  }
  return ranked;
}
