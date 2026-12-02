import {begin,act,actions,routes,score} from './engine.mjs';
export function solve(seed) {
  const queue=[begin(seed)], seen=new Set();
  for(let index=0;index<queue.length;index++){
    const s=queue[index];
    if(s.status==='won') return s;
    if(s.status!=='walking') continue;
    const key=[s.place,s.turn,s.energy,s.rations,[...s.receipts].sort()].join('|');
    if(seen.has(key)) continue;
    seen.add(key);
    for(const a of actions(s)) {
      if(a.startsWith('walk:') && routes(s).find(r=>'walk:'+r.to===a).cost>s.energy) continue;
      queue.push(act(s,a));
    }
  }
}
if(import.meta.url===new URL('file:'+process.argv[1]).href){
  const s=solve(process.argv[2] || 'MOSS-17');
  console.log(JSON.stringify({seed:s.seed,route:s.history,score:score(s),watch:s.turn,energy:s.energy,outcome:s.status},null,2));
}
