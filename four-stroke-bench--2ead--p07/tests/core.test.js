"use strict";
const assert=require("node:assert/strict");
const {plan,assign}=require("../core");
const p=(id,times)=>({id,times});
const people=[p("A",[2700,3000,null,null]),p("B",[2800,4000,null,null]),p("C",[null,null,2600,null]),
  p("D",[null,null,null,2500]),p("E",[2900,3300,2700,2600])];
const sol=plan(people);
assert.equal(sol.main.legs.map(x=>x.id).join(""),"BACD");
assert.equal(sol.main.sum,10900);
assert.equal(sol.winner.cards.find(c=>c.absent.id==="A").sum,11200);
assert.equal(sol.winner.cards.find(c=>c.absent.id==="B").sum,11000);
const sparse=[0,1,2,3].map((stroke)=>p(String(stroke),[0,1,2,3].map(i=>i===stroke?2000:null)));
sparse.push(p("X",[2100,2100,null,null]),p("Y",[null,null,2100,2100]));
assert.deepEqual(plan(sparse,1).options.map(x=>x.coverage),[0,2,4]);
assert.equal(plan(sparse,1).winner.allTies,2);
assert.equal(plan(sparse,0).winner.worst,null);
assert.equal(plan(sparse,2).winner.bench.length,2);
assert.equal(assign(people.slice(0,2)).complete,false);
assert.equal(assign(Array.from({length:5},(_,i)=>p(String(i),[1,1,1,1]))).count,120);
// Independent brute force: explicitly enumerate all ordered 4-tuples and eligible reserve subsets.
function brute(swimmers) {
  const ranks=[];
  function walk(legs,sum) {
    if (legs.length===4) {ranks.push([sum,legs.map(p=>p.id).join("")]);return;}
    for(const who of swimmers) if (!legs.includes(who) && who.times[legs.length]!=null)
      walk([...legs,who],sum+who.times[legs.length]);
  }
  walk([],0); ranks.sort(([a,s],[b,t])=>a-b || (s<t?-1:s>t?1:0));
  return {sum:ranks[0]?.[0],key:ranks[0]?.[1],ties:ranks.filter(x=>x[0]===ranks[0][0]).length};
}
let state=3881;
function rand(n){state=(Math.imul(state,1664525)+1013904223)>>>0;return Math.floor(state/2**32*n);}
for(let test=0;test<160;test++) {
  const pool=Array.from({length:4+rand(4)},(_,i)=>p(String(i),Array.from({length:4},()=>rand(3)?10+rand(4):null)));
  const actual=plan(pool,2), expected=brute(pool);
  assert.equal(actual.main.complete,expected.sum!==undefined);
  if(!actual.main.complete) continue;
  assert.deepEqual([actual.main.sum,actual.main.legs.map(x=>x.id).join(""),actual.main.count],[expected.sum,expected.key,expected.ties]);
  const starters=pool.filter(x=>expected.key.includes(x.id)), reserves=pool.filter(x=>!expected.key.includes(x.id));
  const groups=[[],[],[]];
  for(let mask=0;mask<2**reserves.length;mask++) {
    const picked=reserves.filter((_,i)=>mask&(1<<i));
    if(picked.length>2) continue;
    const deltas=starters.map(who=>brute([...starters.filter(x=>x!==who),...picked]).sum)
      .filter(x=>x!==undefined).map(x=>x-expected.sum);
    groups[picked.length].push({score:[-deltas.length,deltas.length?Math.max(...deltas):0,deltas.reduce((a,b)=>a+b,0)],key:picked.map(x=>x.id).join("")});
  }
  groups.forEach((group,k)=>{
    if(!group.length){assert.equal(actual.options[k],null);return;}
    group.sort((a,b)=>a.score[0]-b.score[0] || a.score[1]-b.score[1] || a.score[2]-b.score[2] || (a.key<b.key?-1:1));
    const {score,key}=group[0], best=actual.options[k];
    assert.deepEqual([-best.coverage,best.worst??0,best.total],score);
    assert.equal(best.bench.map(x=>x.id).join(""),key);
    assert.equal(best.ties,group.filter(g=>g.score.every((v,i)=>v===score[i])).length);
    best.cards.forEach(card=>{
      const roster=new Set([...starters,...best.bench].filter(x=>x!==card.absent));
      const ids=card.legs.filter(Boolean);
      assert.equal(new Set(ids).size,ids.length);
      assert.ok(ids.every(x=>roster.has(x)));
      if (card.complete) assert.equal(card.sum,brute([...roster]).sum);
    });
  });
}
console.log("PASS hand example: BACD 109.00; A absent 112.00; B absent 110.00");
console.log("PASS shared reserves: coverage 0/2/4; tied one-reserve sets 2; zero coverage worst null");
console.log("PASS 160 seeded independent exhaustive comparisons (seed 3881), roster invariants and tie counts");
