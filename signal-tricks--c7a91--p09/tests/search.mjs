// Deterministic discovery of small, playable deals with several meaningful choices.
import {solve,analyze,compatible,bits} from '../src/solver.mjs';
let seed=73091;
function rng(){seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/2**32;}
for(const n of [5,6,7]) {
  for(let t=0;t<10000;t++) {
    let deck=[...'FTR'].flatMap(s=>Array.from({length:9},(_,i)=>s+(i+1)));
    for(let j=deck.length-1;j>0;j--){let k=Math.floor(rng()*(j+1));[deck[k],deck[j]]=[deck[j],deck[k]];}
    let d={hand:deck.slice(0,n).sort(),leads:deck.slice(n,2*n)};
    if(d.leads[0][0]!=='F'||d.hand.filter(c=>c[0]==='F').length<2 || new Set(d.hand.map(c=>c[0])).size!==3) continue;
    let b=solve(d);if(b.size<5 || (n===7 && b.size<10))continue;
    let done=false;
    for(let [target,v] of b) {
      let a=analyze(b,target);
      if(a.minimum < 2 || a.masks.length<2 || v.count<2 || target[0]!=='W')continue;
      const larger=Array.from({length:1<<n},(_,i)=>i).find(m=>bits(m)>a.minimum && compatible(b,target,m).length===1 && [...target].every((_,i)=>!(m&(1<<i)) || compatible(b,target,m^(1<<i)).length>1));
      if(n===7 && !larger)continue;
      console.log(JSON.stringify({...d,target},null,0));done=true;break;
    }
    if(done)break;
  }
}
