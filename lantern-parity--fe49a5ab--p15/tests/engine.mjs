import assert from 'node:assert/strict';
import {switches,solution,apply,board,weight} from '../engine.mjs';
// Independent oracle: physically visit each neighbor by Manhattan distance.
function physical(n,presses){
  let result=0;
  for(let p=0;p<n*n;p++) if(presses&(1<<p)){
    for(let q=0;q<n*n;q++){
      if(Math.abs(p%n-q%n)+Math.abs(Math.floor(p/n)-Math.floor(q/n))<=1) result^=1<<q;
    }
  }
  return result;
}
function brute(n){
  const best=new Map();
  for(let presses=0;presses<2**(n*n);presses++){
    const delta=physical(n,presses);
    if(!best.has(delta)||weight(presses)<weight(best.get(delta))) best.set(delta,presses);
  }
  return best;
}
for(const n of [2,3,4]){
  const oracle=brute(n), columns=switches(n);
  let checked=0;
  for(let d=0;d<2**(n*n);d+=n===4?53:1){
    const answer=solution(columns,d);
    assert.equal(answer,oracle.get(d)??null);
    if(answer!==null) assert.equal(physical(n,answer),d);
    checked++;
  }
  console.log(n+'×'+n,'enumerated masks',2**(n*n),'reachable',oracle.size,'reachability and minimum witnesses checked',checked);
}
for(let id=0;id<=3;id++){
  for(let seed=0;seed<(id===3?300:1);seed++){
    const b=board(id,seed);assert.deepEqual(b,board(id,seed));
    let d=b.initial^b.target, prev=Infinity;
    assert(d!==0);
    while(d){
      const w=solution(b.columns,d);assert(w!==null);
      assert(weight(w)<prev);prev=weight(w);
      assert.equal(apply(b.columns,w),d);
      d^=b.columns[Math.log2(w&-w)];
    }
    if(seed===0)console.log(b.title,'starting optimum',weight(solution(b.columns,b.initial^b.target)));
  }
}
console.log('300 generated fields: deterministic, nonterminal, monotonic hints to target');
