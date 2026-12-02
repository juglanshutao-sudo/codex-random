const assert=require('node:assert/strict'),W=require('../weave.js');
// Independent grid oracle: enumerate adjacent-cell matchings without a shuffle or any directions.
function board(n){
  const out=[];
  for(let x=-n;x<n;x++)for(let y=-n;y<n;y++)if(Math.abs(2*x+1)+Math.abs(2*y+1)<=2*n) out.push([x,y].join(','));
  return out;
}
const pair=(a,b)=>[a,b].sort().join('/');
function oracle(free, matched=[], results=new Set()){
  if(!free.size){results.add(matched.slice().sort().join('|'));return results;}
  const a=free.values().next().value, [x,y]=a.split(',').map(Number);
  for(const [dx,dy] of [[0,1],[1,0],[-1,0],[0,-1]]){
    const b=[x+dx,y+dy].join(','); if(!free.has(b))continue;
    const rest=new Set(free); rest.delete(a);rest.delete(b);oracle(rest,[...matched,pair(a,b)],results);
  }
  return results;
}
function signature(tiles){return tiles.map(d=>pair(...W.cells(d).map(c=>c.join(',')))).sort().join('|');}
let states=[[]];
for(let n=1;n<=2;n++){
  const next=[];
  for(const s of states){
    const count=W.shuffle(s,n,()=>true).holes;
    for(let bits=0;bits<(1<<count);bits++){let i=0;next.push(W.shuffle(s,n,()=>((bits>>i++)&1)===1).full);}
  }
  const signatures=next.map(signature);
  assert.deepEqual(new Set(signatures),oracle(new Set(board(n))));
  assert.equal(signatures.length,new Set(signatures).size);
  console.log('order',n,'all equally probable outputs',signatures.length);
  states=next;
}
for(let j=0;j<15;j++)for(const s of W.history('case'+j,32)){
  const used=s.full.flatMap(d=>W.cells(d).map(c=>c.join(',')));
  assert.equal(used.length,2*s.order*(s.order+1));
  assert.deepEqual(new Set(used), new Set(board(s.order)));
  assert.equal(new Set(s.full.map(d=>d.id)).size,s.full.length);
}
assert.deepEqual(W.history('wind',16),W.history('wind',16));
assert.notEqual(signature(W.history('wind',16).at(-1).full),signature(W.history('salt',16).at(-1).full));
console.log('480 full boards; coverage, identities, replay, distinct seeds passed');
