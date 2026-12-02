import assert from 'node:assert/strict';
import {writeFileSync} from 'node:fs';
import {solve,verifyCert,makeCert,apply,moves,trace,same} from '../src/engine.mjs';
import {levels} from '../src/levels.mjs';
import {topology} from '../src/chart.mjs';
const manifest=[];
for(const l of levels){
  const {path,examined,status}=solve(l);assert.equal(status,'found');assert.equal(path.length,l.par,l.id);
  const cert=makeCert(l,path),proof=verifyCert(levels,cert);assert.deepEqual(proof.states.at(-1),l.target);
  assert.throws(()=>verifyCert(levels,{...cert,states:[...cert.states.slice(0,-1),[]]}));
  assert.throws(()=>verifyCert(levels,{...cert,moves:[...path,{rule:'cancel',at:0}]}));
  assert.throws(()=>makeCert(l,Array(l.budget+1).fill({rule:'cancel',at:0})));
  if(l.insert) assert.notEqual(solve({...l,insert:false}).status,'found');
  manifest.push({level:l.id,shortest:path.length,examined,path});
  if(l.insert)writeFileSync(new URL('../evidence/tidal-lock.json',import.meta.url),JSON.stringify(cert,null,2)+'\n');
}
for(const g of [1,-1,2,-2,3,-3]){
  const lo=Math.abs(g)-1,[seg]=topology([g]),over=seg.find(s=>s.over);
  assert.equal(over.from,g>0?lo:lo+1);
  assert.equal(over.to,g>0?lo+1:lo);
  assert.deepEqual(topology([g,-g]).at(-1).slice().sort((a,b)=>a.to-b.to).map(x=>x.strand),[0,1,2,3]);
}
assert.throws(()=>verifyCert(levels,JSON.parse('{"format":"other"}')));
assert.throws(()=>verifyCert(levels,makeCert(levels[0],[])));
const l=levels.find(x=>x.insert);
assert.throws(()=>apply(l,l.start,{rule:'insert',at:4,gen:2}));
assert.throws(()=>apply(l,l.start,{rule:'insert',at:0,gen:0}));
assert.throws(()=>apply(l,[1,2,-1,1,-1],{rule:'insert',at:0,gen:1}));
assert.throws(()=>apply(levels[0],[],{rule:'insert',at:0,gen:-1}));
assert.equal(solve(l,l.start,2).status,'exhausted');
console.log(JSON.stringify({assertions:'passed',shortestRouteSearch:'FIFO breadth first, goal dequeued, equal costs',levels:manifest},null,2));
