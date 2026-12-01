"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const U = require("../engine.js");
function close(a,b) {assert.ok(Math.abs(a-b)<1e-12, a+" ≠ "+b);}
function enumerated(mix,masks) {
  const grains=mix.flatMap((n,i)=>Array(n).fill(i));
  function branch(deck,step) {
    if(step===masks.length)return 1;
    let compatible=0;
    deck.forEach((v,i)=>{
      if(masks[step]&(1<<v))compatible+=branch([...deck.slice(0,i),...deck.slice(i+1)],step+1);
    });
    return compatible/deck.length;
  }
  return branch(grains,0);
}
test("mixed observations and retrospective assays match enumeration of labeled 12-grain decks",()=>{
 for(const recipe of U.cases[0].mixes)for(const a of [1,2,3,4,6])for(const b of [1,2,3,4,6]){
   const m=[a,b,3];
   close(U.likelihood(recipe,m),enumerated(recipe,m));
 }
});
test("all campaign decks are finite permutations of the corresponding recipe",()=>{
 for(let seed=0;seed<80;seed++)for(let r=0;r<3;r++){
   const result=U.sealed("test"+seed,r);
   assert.deepEqual([0,1,2].map(i=>result.deck.filter(x=>x===i).length),U.cases[r].mixes[result.truth]);
   assert.deepEqual(U.sealed("test"+seed,r),result);
 }
 assert.notDeepEqual(U.sealed("abc",1).deck,U.sealed("abd",1).deck);
});
test("all grains may be scanned; impossible files drop out and a historical refinement is counted once",()=>{
 const s=U.start("PELAGIC-07");
 for(let j=0;j<12;j++)U.apply(s,{kind:"scan",arg:0});
 assert.throws(()=>U.apply(s,{kind:"scan",arg:0}));
 const obs=s.scans.findIndex(x=>!x.hit);
 U.apply(s,{kind:"assay",arg:obs});
 assert.equal(s.credits,2);
 assert.throws(()=>U.apply(s,{kind:"assay",arg:obs}));
 const b=U.belief(0,U.masks(s.scans));
 close(b[U.sealed(s.seed,0).truth],1);
 close(b.reduce((a,x)=>a+x,0),1);
});
test("budgets, scores, phase guards and maximal event-log replay",()=>{
 const s=U.start("FULL-TRACE");
 assert.throws(()=>U.apply(s,{kind:"file",arg:0}));
 assert.throws(()=>U.apply(s,{kind:"advance",arg:0}));
 for(let r=0;r<3;r++){
   for(let j=0;j<12;j++)U.apply(s,{kind:"scan",arg:0});
   let assays=0;
   while(s.credits){
     const unresolved=s.scans.findIndex(x=>!x.hit&&x.assay===null);
     U.apply(s,{kind:"assay",arg:unresolved});assays++;
   }
   assert.throws(()=>U.apply(s,{kind:"assay",arg:s.scans.findIndex(x=>!x.hit&&x.assay===null)}));
   const truth=U.sealed(s.seed,r).truth, choice=r===1?(truth+1)%3:truth;
   U.apply(s,{kind:"file",arg:choice});
   assert.equal(s.results[r].points,r===1?0:160-48-15*assays);
   assert.throws(()=>U.apply(s,{kind:"scan",arg:1}));
   if(r<2)U.apply(s,{kind:"advance",arg:0});
 }
 assert.equal(s.events.length,44);assert.deepEqual(U.read(U.record(s)),s);
 assert.throws(()=>U.apply(s,{kind:"advance",arg:0}));
});
test("replay rejects invalid seed text, forged phase transitions and oversized records",()=>{
 for(const seed of ["",null,"a b","<script>","x".repeat(33)])assert.throws(()=>U.start(seed));
 const rec=U.record(U.start("ok"));
 for(const events of [[{kind:"assay",arg:0}],[{kind:"scan",arg:.5}],[{kind:"sealed",arg:0}],Array(45).fill({kind:"scan",arg:0})])
   assert.throws(()=>U.read({...rec,events}));
});
test("prospective information gain uses only public evidence and obeys a hand-derived first-draw identity",()=>{
  const a=U.forecast(1,[]);
  // Moraine amber counts 6,6,2. Entropy(Bern(mean p)) - mean entropy(Bern(p)).
  function binary(p){return -p*Math.log2(p)-(1-p)*Math.log2(1-p);}
  close(a[0].hit,14/36);
  close(a[0].gain,binary(14/36)-(2*binary(.5)+binary(2/12))/3);
  const s=U.start("FULL-TRACE");
  for(let j=0;j<12;j++){
    const pred=U.forecast(0,U.masks(s.scans));
    assert.ok(pred.every(p=>p.hit>=0&&p.hit<=1+1e-12&&p.gain>=0));
    U.apply(s,{kind:"scan",arg:0});
  }
  assert.deepEqual(U.forecast(0,U.masks(s.scans)),[]);
});
