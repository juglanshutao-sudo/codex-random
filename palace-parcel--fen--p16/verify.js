"use strict";
const assert=require("node:assert/strict");
const P=require("./engine");
let greatest=0,liars=0,honest=0;
function verify(seed,level){
  const g=P.create(seed,level);
  assert.deepEqual(g,P.create(seed,level));
  assert.equal(new Set(g.doors).size,9);
  const adj=P.all.map(()=>[]);
  for(const [a,b] of g.edges){adj[a].push(b);adj[b].push(a);}
  const bfs=adj.map((_,start)=>{
    const d=Array(9).fill(-1), queue=[start];d[start]=0;
    for(let i=0;i<queue.length;i++) for(const n of adj[queue[i]])if(d[n]===-1){d[n]=d[queue[i]]+1;queue.push(n);}
    assert.equal(queue.length,9);return d;
  });
  assert.deepEqual(g.distances,bfs);
  const report=(q,r)=>q===9?g.doors[r]%2:bfs[q][r];
  const contradictions=r=>g.claims.filter(c=>report(c.q,r)!==c.value).length;
  const pool=P.all.filter(r=>contradictions(r)<=1);
  assert.deepEqual(pool,P.candidates(g));assert.ok(pool.includes(g.target));assert.ok(pool.length>=3);
  contradictions(g.target)?liars++:honest++;
  // Independent exhaustive enumeration of survey outcomes. A policy has to work for every room.
  function guaranteed(rooms,options,budget){
    if(rooms.length===1)return true;
    return budget>0&&options.some(q=>{
      const answers=[...new Set(rooms.map(r=>report(q,r)))];
      return answers.length>1&&answers.every(a=>guaranteed(rooms.filter(r=>report(q,r)===a),options.filter(v=>v!==q),budget-1));
    });
  }
  assert.ok(guaranteed(pool,g.options,g.budget));
  const cert=P.certificate(g);greatest=Math.max(greatest,cert.asked.length);
  assert.ok(cert.asked.length<=g.budget);
  assert.deepEqual(pool.filter(r=>cert.asked.every(q=>report(q,r)===report(q,g.target))),[g.target]);
}
for(let i=0;i<3;i++)verify(P.campaign[i].seed,i);
for(let i=0;i<1000;i++)verify("registry-"+i,i%3);
console.log("1003 deterministic cases, independent BFS + adaptive decision-tree oracle accepted all.");
console.log("Truthful cases:",honest,"one-false cases:",liars,"longest sampled certificate:",greatest);
