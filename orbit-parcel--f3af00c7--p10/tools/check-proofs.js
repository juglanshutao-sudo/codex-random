'use strict';
const assert=require('node:assert/strict'),E=require('../engine'),levels=require('../levels');
const known=['tidal-lock:3:D','tidal-lock:3:E','tidal-lock:5:D','libration:6:A','libration:9:F','occultation:8:H'];
const outcomes=[];
for(const p of levels){
  const coords=Array.from({length:p.w*p.h},(_,i)=>[i%p.w,Math.floor(i/p.w)]);
  const mates=(i,k)=>coords.findIndex(([x,y])=>x+coords[i][0]===p.cores[k][0]&&y+coords[i][1]===p.cores[k][1]);
  function legal(a,i){return p.cores.map((_,k)=>k).filter(k=>{const j=mates(i,k);return j>=0&&(a[j]===-1||a[j]===k);});}
  function put(a,i,k){assert.equal(a[i],-1);assert(legal(a,i).includes(k));const b=a.slice();b[i]=b[mates(i,k)]=k;return b;}
  function neighbors(i){return coords.map((_,j)=>j).filter(j=>Math.abs(coords[i][0]-coords[j][0])+Math.abs(coords[i][1]-coords[j][1])===1);}
  function check(t,a){
    if(t.type==='split'){
      assert.deepEqual(t.branches.map(b=>b.k),legal(a,t.i));assert.deepEqual(t.available,legal(a,t.i));
      for(const br of t.branches){assert.equal(br.j,mates(t.i,br.k));check(br.child,put(a,t.i,br.k));}
    }else if(t.type==='blocked'){assert.equal(a[t.i],-1);assert.deepEqual(legal(a,t.i),[]);}
    else{
      assert.equal(t.type,'cut');assert.equal(a[t.outside],t.k);assert.equal(a[t.root],t.k);
      assert(t.island.includes(t.outside));assert(!t.island.includes(t.root));
      let frontier=new Set();
      for(const i of t.island){
        assert(a[i]===t.k||a[i]===-1);
        for(const j of neighbors(i))if(!t.island.includes(j)){assert(a[j]>=0&&a[j]!==t.k);frontier.add(j);}
      }
      assert.deepEqual(new Set(t.walls),frontier);
    }
  }
  let a=E.base(p),step=0;
  while(a.includes(-1)){
    const h=E.hint(p,a);step++;
    for(const q of h.proofs){
      check(q.tree,put(a,q.i,q.k));
      const leaves=E.proofLeaves(p,a,q);outcomes.push(p.id+':'+step+':'+E.letter(q.k));
      console.log(JSON.stringify({puzzle:p.id,step,exclude:E.letter(q.k),coordinate:E.coord(p,q.i),leaves:leaves.map(l=>({steps:l.steps,end:l.conclusion}))}));
    }
    a=E.move(p,a,h.i,h.k).board;
  }
}
assert.deepEqual(outcomes,known);
