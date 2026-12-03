"use strict";
const assert=require("node:assert/strict");
const {readFileSync}=require("node:fs");
const {parse}=require("../data");
const {assign,comparePage,fastestRank}=require("../core");
const seven=parse(readFileSync(require.resolve("../examples/tied-starters.csv"),"utf8"),"SCM",50).people;
const main=assign(seven);
assert.deepEqual(comparePage(seven,main,1,0).map(r=>[r.ids.join(""),r.bench.map(p=>p.id).join(""),r.losses]),
  [["FDBC","E",[70,0,40,30]],["FEBC","A",[60,10,50,20]]]);
const cmp=(a,b)=>a[0]-b[0]||a[1]-b[1]||a[2]-b[2];
function minimum(allowed){
 let best=Infinity;
 for(const a of allowed)for(const b of allowed)for(const c of allowed)for(const d of allowed){
  const legs=[a,b,c,d];
  if(new Set(legs).size<4||legs.some((p,i)=>p.times[i]==null))continue;
  best=Math.min(best,legs.reduce((s,p,i)=>s+p.times[i],0));
 }
 return best;
}
let state=35114;function rand(n){state=(Math.imul(state,1664525)+1013904223)>>>0;return Math.floor(state/2**32*n);}
let compared=0;
for(let t=0;t<35;t++){
 const pool=Array.from({length:4+rand(4)},(_,i)=>({id:String(i),times:Array.from({length:4},()=>rand(4)?15+rand(3):null)}));
 const main=assign(pool);if(!main.complete)continue;
 const cap=t%3,offset=rand(main.count), page=comparePage(pool,main,cap,offset);
 for(const [i,row] of page.entries()){
  assert.equal(fastestRank(pool,main,row.ids),offset+i);
  const rest=pool.filter(p=>!row.legs.includes(p)),choices=[];
  for(let mask=0;mask<2**rest.length;mask++){
   const bench=rest.filter((_,k)=>mask&(1<<k));if(bench.length>cap)continue;
   const losses=row.legs.map(absent=>minimum([...row.legs.filter(x=>x!==absent),...bench])-main.sum);
   const live=losses.filter(Number.isFinite),score=[-live.length,live.length?Math.max(...live):0,live.reduce((a,b)=>a+b,0)];
   choices.push({score,losses:losses.map(s=>Number.isFinite(s)?s:null),bench:bench.map(x=>x.id).join("")});
  }
  choices.sort((a,b)=>cmp(a.score,b.score)||a.bench.length-b.bench.length||a.bench.localeCompare(b.bench));
  const winner=choices[0];
  assert.deepEqual([row.coverage,row.worst??0,row.total],[-winner.score[0],winner.score[1],winner.score[2]]);
  assert.deepEqual(row.losses,winner.losses);assert.equal(row.bench.map(p=>p.id).join(""),winner.bench);
  compared++;
 }
}
const dense=Array.from({length:40},(_,i)=>({id:String(i).padStart(2,"0"),times:[100,100,100,100]})),lots=assign(dense);
for(const offset of [0,1096680,2193356]){
 const start=performance.now(),rows=comparePage(dense,lots,2,offset);
 assert.equal(rows.length,4);
 assert.ok(rows.every((r,j)=>r.coverage===4 && r.worst===0 && fastestRank(dense,lots,r.ids)===offset+j));
 console.log("40 swimmers, cap 2, page ranks "+(offset+1)+"–"+(offset+4)+": "+Math.round(performance.now()-start)+" ms (local Node; includes rank checks)");
}
console.log("PASS both independent review candidate loss vectors & reserves. Independent four-loop oracle: "+compared+" random page rows, caps 0/1/2, and exact rank.");
