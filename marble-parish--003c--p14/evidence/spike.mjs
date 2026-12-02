import assert from 'node:assert/strict';
import {parseBoard,certify,solve,jump,legal,count} from '../engine.mjs';
const b=parseBoard('oo*#\n#...');
// Independent coordinate-set baseline. Enumerate all positions and candidate finishes.
function baseline(s,t) {
  const queue=[s],seen=new Set(queue);
  for (const m of queue) {
    if (m===(1<<t)) return true;
    for (const [a,h] of b.holes.entries()) if ((m >> a)&1) {
      for (const [c,k] of b.holes.entries()) if (!((m>>c)&1) && Math.abs(h.x-k.x)+Math.abs(h.y-k.y)===2 && (h.x===k.x || h.y===k.y)) {
        const mid=b.holes.findIndex(p=>2*p.x===h.x+k.x && 2*p.y===h.y+k.y);
        if(mid<0 || !((m>>mid)&1)) continue;
        const nxt=m-(1<<a)-(1<<mid)+(1<<c);
        if (!seen.has(nxt)) {seen.add(nxt);queue.push(nxt);}
      }
    }
  }
  return false;
}
let total=0,excluded=0,ambiguous=0;
for(let s=1;s<1<<b.holes.length;s++) for(let t=0;t<b.holes.length;t++) {
  const reachable=baseline(s,t),result=solve(b,s,t);
  assert.equal(result.status==='solved',reachable);
  if(result.status==='excluded') {
    excluded++;
    assert(b.moves.every(m=>count(result.certificate.witness&m.flip)%2===0));
  }
  if(!reachable && !certify(b,s,t)) ambiguous++;
  let end=s;
  for (const m of result.path??[]) {assert(legal(end,m));end=jump(end,m);}
  if (reachable) assert.equal(end,1<<t);
  total++;
}
assert(excluded>0 && ambiguous>0);
console.log(JSON.stringify({holes:b.holes.length,occupancyEndpointPairs:total,parityRejections:excluded,sameClassButUnreachable:ambiguous}));
