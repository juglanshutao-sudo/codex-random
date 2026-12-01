import assert from "node:assert/strict";
import {BELLS,EMPTY,GROVES,renderScore,valid,solutions,hint,equalScore} from "../engine.mjs";
function oracle(slots) {
  const res=Array.from({length:3},()=>Array(slots.length).fill(0));
  const prev=[-10,-10,-10];
  for(let t=0;t<slots.length;t++) {
    const i=slots[t]; if(i===EMPTY)continue;
    const b=BELLS[i];
    if(t-prev[i]<b.gap || t+b.delay>=slots.length)return null;
    prev[i]=t;res[b.direct][t]++;res[b.echo][t+b.delay]++;
  }
  return res;
}
for(const n of [5,6,7]) {
  const scores=new Map();let legal=0;
  for(let state=0;state<4**n;state++) {
    let k=state;
    const slots=Array.from({length:n},()=>{const i=k%4-1;k=Math.floor(k/4);return i;});
    const out=oracle(slots);assert.equal(valid(slots,n),!!out);
    if(!out)continue;
    legal++;const key=JSON.stringify(out);
    if(!scores.has(key))scores.set(key,[]);
    scores.get(key).push(slots.join(","));
  }
  for(const [key,answer] of scores) {
    const actual=solutions(JSON.parse(key)).map(s=>s.join(",")).sort();
    assert.deepEqual(actual,answer.sort());
  }
  console.log(n+" beats: "+legal+" legal schedules, "+scores.size+" target scores exhaustively matched.");
}
for(const g of GROVES){
  const slots=Array(g.n).fill(EMPTY);
  for(let i=0;i<=g.rings;i++){
    const next=hint(g.target,slots);if(!next)break;
    slots[next.t]=next.id;assert(valid(slots,g.n));
  }
  assert(equalScore(renderScore(slots),g.target));
  const wrong=[...slots];
  const start=wrong.findIndex(x=>x!==EMPTY);wrong[start]=EMPTY;
  assert.equal(hint(g.target,wrong).t,start);
}
const broken=[1,-1,-1,-1,-1,-1];
assert.deepEqual(hint(GROVES[0].target,broken),{t:0,id:-1});
assert.equal(renderScore(solutions(GROVES[2].target)[0])[0][1],2);
console.log("Six groves solved by exact hints. Wrong placement, correction and unison multiplicity verified.");
