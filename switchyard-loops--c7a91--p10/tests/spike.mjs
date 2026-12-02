import {strict as assert} from 'node:assert';
import {gzipSync} from 'node:zlib';
import {writeFileSync} from 'node:fs';
import {board, trace, legalMasks, nearest, signature} from '../src/engine.js';

function unionOracle(n, mask) {
  const count = 4*n*n, parent = Array.from({length:count}, (_,i)=>i);
  function root(i) { while(i !== parent[i]) i=parent[i]; return i; }
  function join(i,j) { parent[root(i)] = root(j); }
  const endpoints = new Map();
  for(let r=0;r<n;r++) for(let c=0;c<n;c++) {
    const i=r*n+c, h=4*i;
    if(mask & (1 << i)) { join(h,h+3); join(h+1,h+2); }
    else { join(h,h+1); join(h+2,h+3); }
    if(c) join(h+3,h-3);
    if(r) join(h,h-4*n+2);
    if(r===0) endpoints.set(c,h);
    if(c===n-1) endpoints.set(n+r,h+1);
    if(r===n-1) endpoints.set(3*n-1-c,h+2);
    if(c===0) endpoints.set(4*n-1-r,h+3);
  }
  const groups=new Map();
  for(let h=0;h<count;h++) groups.set(root(h),[]);
  for(const [p,h] of endpoints) groups.get(root(h)).push(p);
  const parts=[...groups.values()], pairs=parts.filter(p=>p.length).map(p=>p.sort((a,b)=>a-b)).sort((a,b)=>a[0]-b[0]);
  assert(pairs.every(p=>p.length===2));
  return signature(pairs,parts.filter(p=>p.length===0).length);
}
const rows=['size,mask,trace,union_oracle'], summary=[];
for(const [n, fixed] of [[3,[]],[4,[0,3,12,15]]]) {
  const b=board(n), masks=legalMasks({n,fixed,start:0}), groups=new Map(), byPorts=new Map();
  for(const mask of masks) {
    const actual=trace(b,mask).key, oracle=unionOracle(n,mask);
    assert.equal(actual,oracle);
    rows.push([n,mask,'"'+actual+'"','"'+oracle+'"'].join(','));
    if(!groups.has(actual)) groups.set(actual,[]);
    groups.get(actual).push(mask);
    const [pairs,loops]=actual.split('/');
    if(!byPorts.has(pairs)) byPorts.set(pairs,new Map());
    byPorts.get(pairs).set(loops,mask);
  }
  const [example,answers]=[...groups].find(([,g])=>g.length>1);
  const [ports, variants]=[...byPorts].find(([,v])=>v.size>1);
  let hintChecks=0;
  if(n===3) {
    const dist=new Map(answers.map(x=>[x,0])), queue=[...answers];
    for(let i=0;i<queue.length;i++) for(let cell=0;cell<9;cell++) {
      const alt=queue[i] ^ (1<<cell);
      if(!dist.has(alt)) { dist.set(alt,dist.get(queue[i])+1); queue.push(alt); }
    }
    for(const mask of masks) {
      const {tile,distance}=nearest(mask,answers); assert.equal(distance,dist.get(mask));
      if(tile!==null) assert.equal(dist.get(mask^(1<<tile)),distance-1);
      hintChecks++;
    }
  }
  summary.push({n,fixed,verifiedStates:masks.length,signatures:groups.size,equivalent:{example,masks:answers},loopCounterexample:{ports,loopCountToMask:Object.fromEntries(variants)},hintChecks});
}
writeFileSync('evidence/v0-states.csv.gz',gzipSync(rows.join('\n')+'\n'));
writeFileSync('evidence/v0-summary.json',JSON.stringify(summary,null,2)+'\n');
console.log(JSON.stringify(summary));
