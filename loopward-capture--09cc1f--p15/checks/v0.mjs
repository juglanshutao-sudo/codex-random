import assert from 'node:assert/strict';
import {diagram,trace,index,label,xy} from '../engine.mjs';

// Each independent track is a 24-stop itinerary. Arc boundaries are placed
// between consecutive six-stop straight runs. Crossing points occur twice.
const circuits=[1,2].map(k=>[
  ...Array.from({length:6},(_,i)=>6*k+i),
  ...Array.from({length:6},(_,i)=>6*i+5-k),
  ...Array.from({length:6},(_,i)=>6*(5-k)+5-i),
  ...Array.from({length:6},(_,i)=>(5-i)*6+k)
]);
function oracle(board,from,dir) {
  for(const c of circuits) for(let i=0;i<24;i++) {
    if(c[i]!==from) continue;
    for(const step of [-1,1]) {
      // Runs travel east, south, west, north in forward order, even when
      // the first transition leaves an endpoint via an arc.
      const forward=[1,2,3,0][Math.floor(i/6)];
      if((step===1 ? forward : (forward+2)%4)!==dir) continue;
      let pos=i, loops=0;
      for(let count=0;count<24;count++) {
        const following=(pos+step+24)%24;
        if(Math.floor(pos/6)!==Math.floor(following/6)) loops++;
        pos=following;
        if(c[pos]===from || !board[c[pos]]) continue;
        return loops && board[from]!==board[c[pos]] ? [c[pos],loops] : null;
      }
    }
  }
  return null;
}
let seed=731901;
const random=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/2**32);
let checked=0;
for(let k=0;k<800;k++) {
  const b=Array.from({length:36},()=>{const v=random();return v<.15?'J':v<.3?'R':null});
  for(let i=0;i<36;i++) if(b[i]) for(let d=0;d<4;d++) {
    const m=trace(b,i,d);
    assert.deepEqual(m?[m.to,m.loops]:null,oracle(b,i,d));
    checked++;
  }
}
console.log('Independent 24-stop circuits checked',checked,'directional traces across 800 seeded positions.');
const cases=[
 ['Single loop','B6','C5','B6',0,'C5',1],
 ['Multiple loops','B5','E1','B5',0,'E1',2],
 ['No loop before enemy','B5','B4','B5',2,null,0],
 ['Friendly obstruction','B5 A5','C5','B5',0,null,0],
 ['Stop on first enemy','B5','C5 D5','B5',0,'C5',1],
 ['Pass vacated origin','B5','C5','B5',0,'C5',1]
];
for(const [title,j,r,start,d,target,loops] of cases) {
  const board=diagram(j,r),from=index(start),m=trace(board,from,d);
  assert.equal(m?label(m.to):null,target,title);
  assert.equal(m?.loops??0,loops,title);
  if(title==='Pass vacated origin') assert(m.path.slice(0,-1).some(p=>p.to===from));
  console.log('\n'+title+' · '+start+' '+['N','E','S','W'][d]);
  for(let y=0;y<6;y++) console.log((6-y)+' '+board.slice(y*6,y*6+6).map(p=>p??'.').join(' '));
  console.log('  A B C D E F');
  console.log(m?m.path.map(p=>(p.arc?'('+p.arc.corner+' arc) ':'')+label(p.to)).join(' → '):'Capture rejected.');
}
