const assert=require('node:assert/strict'),G=require('../engine'),levels=require('../levels');
function query(level,start,budget){
  const search=G.search(level,start,budget);let answer;
  do{answer=search.next();}while(!answer.done);
  return answer.value;
}
// Exhaustive depth-limited DFS is a separate traversal from the product FIFO.
// Small first-plate prefixes let every shallower depth be checked cheaply.
function reaches(l,s,depth){
  if(s.printed===l.goals.length)return true;
  if(!depth)return false;
  return [...'NESW'].some(d=>{const next=G.step(l,s,d);return next&&reaches(l,next,depth-1);});
}
const l=levels[0];
for(const path of ['', 'E', 'N', 'EW', 'ENNES','NENEES','EWEWEWEWEW']){
  const start=G.walk(l,path),remaining=l.limit-path.length,proof=query(l,start,remaining);
  let exact=null;
  for(let depth=0;depth<=remaining;depth++){
    if(reaches(l,start,depth)){exact=depth;break;}
  }
  assert.equal(proof?.length??null,exact);
  if(proof)assert.equal(G.walk(l,path+proof.path).printed,l.goals.length);
  console.log(JSON.stringify({prefix:path,remaining,shortest:exact,witness:proof?.path??null}));
}
for(const level of levels){
  const optimum=G.solve(level).path;
  for(let i=0;i<=optimum.length;i++){
    const state=G.walk(level,optimum.slice(0,i)),finish=query(level,state,level.limit-i);
    assert.equal(finish.length,optimum.length-i);
    assert.equal(G.walk(level,optimum.slice(0,i)+finish.path).printed,level.goals.length);
  }
}
console.log('All 49 optimal-route prefixes agree with the certified remaining distance.');
