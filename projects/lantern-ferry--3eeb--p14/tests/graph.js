// Independent list-of-banks model. Bottom-up dynamic programming checks BFS.
const assert=require('node:assert/strict');
const {levels}=require('../levels');
const Ferry=require('../ferry');
function enumerated(level,banks,boat,bell){
  const edges=new Map();
  if(bell>=level.deadline||banks.every(b=>b===1))return edges;
  for(let m=0;m<2**banks.length;m++){
    const passengers=banks.map((_,i)=>i).filter(i=>Math.floor(m/2**i)%2);
    if(passengers.some(i=>banks[i]!==boat))continue;
    if(passengers.reduce((a,i)=>a+level.people[i].weight,0)>level.tides[bell%level.tides.length])continue;
    const next=banks.map((b,i)=>passengers.includes(i)?1-b:b);
    const moored=passengers.length?1-boat:boat;
    let valid=true;
    for(const b of [0,1]){
      let surplus=b===moored?level.boatLamp:0;
      for(const [i,p] of level.people.entries())if(next[i]===b){
        surplus-=p.need;
        if(p.until>bell+1)surplus+=p.light;
      }
      if(surplus<0)valid=false;
    }
    if(valid)edges.set(m,{across:next.reduce((a,v,i)=>a+(v*2**i),0),boat:moored,bell:bell+1});
  }
  return edges;
}
const report=[];
for(const l of levels()){
  const n=l.people.length,total=2**n,memo=new Map(),idx=s=>[s.bell,s.boat,s.across].join('/');
  let edges=0,transitions=0;
  for(let b=l.deadline;b>=0;b--)for(const boat of [0,1])for(let a=0;a<total;a++){
    const s={across:a,boat,bell:b},banks=Array.from({length:n},(_,i)=>Math.floor(a/2**i)%2);
    const available=enumerated(l,banks,boat,b);
    for(let mask=0;mask<total;mask++){
      assert.deepEqual(Ferry.step(l,s,mask),available.get(mask)||null);
      transitions++;
    }
    edges+=available.size;
    memo.set(idx(s),a===total-1?0:Math.min(...[...available.values()].map(next=>1+memo.get(idx(next)))));
  }
  const p=Ferry.solve(l),origin={across:0,boat:0,bell:0};
  assert.equal(p.length,memo.get(idx(origin)));
  let cursor=origin;
  for(const move of p){
    const banks=Array.from({length:n},(_,i)=>(cursor.across>>i)&1);
    cursor=enumerated(l,banks,cursor.boat,cursor.bell).get(move);
    assert.ok(cursor);
  }
  assert.equal(cursor.across,total-1);
  assert.equal(Ferry.replay(l,[total]),null);
  assert.equal(Ferry.replay(l,[...p,0]),null);
  assert.equal(Ferry.replay(l,['0']),null);
  assert.deepEqual(Ferry.replay(l,p).at(-1),cursor);
  const opening=enumerated(l,Array(n).fill(0),0,0);
  report.push({id:l.id,people:n,checkedTransitions:transitions,legalEdges:edges,minimum:p.length,path:p,
    firstLegal:opening.size,firstDoomed:[...opening.values()].filter(s=>!Number.isFinite(memo.get(idx(s)))).length});
}
console.log(JSON.stringify(report,null,2));
