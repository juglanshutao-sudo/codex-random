"use strict";
const assert=require("node:assert/strict"), engine=require("./engine.js"), cases=require("./cases.js");
const expected={
 bell:{order:[0,3,4,5,2,1],witness:1,pair:[0,2]},
 salt:{order:[5,0,3,2,1,4],witness:0,pair:[1,2]},
 blue:{order:[3,6,1,4,5,0,7,2],witness:1,pair:[2,3]}
};
for(const c of cases){
 const {order,witness,pair}=expected[c.id];
 const all=[...engine.boards(c.sheets.length)].map(engine.leaves);
 assert.equal(all.length,c.sheets.length===3?48:384);
 assert.equal(new Set(all.map(JSON.stringify)).size,all.length);
 for(const arr of all)for(let i=0;i<arr.length;i++)assert.equal(arr[i]^1,arr.at(-1-i));
 // Validate that the modeled match set contains exactly the printed recto openings.
 const leaves=c.sheets.flatMap(s=>s.leaves);
 for(const rule of c.clues){
   if(rule.kind==="catchword"){
     const word=leaves[rule.leaf].catchword;
     const found=leaves.flatMap((l,i)=>l.recto.match(/^\p{L}+/u)[0]===word?[i]:[]);
     assert.deepEqual(found.sort(),[...rule.opens].sort());
   }
   if(rule.kind==="signature")assert.equal(leaves[rule.leaf].signature.split(" ")[1],["i","ii","iii"][rule.position-1]);
 }
 assert.deepEqual(engine.candidates(c.sheets.length,c.clues),[order]);
 assert.ok(!c.clues.every(r=>engine.fits(r,engine.leaves(c.start))));
 for(const arrangement of all)assert.notEqual(engine.fits(c.witnesses[0].claim,arrangement),engine.fits(c.witnesses[1].claim,arrangement));
 assert.equal(engine.fits(c.witnesses[witness].claim,order),true);
 const allowed=[];
 for(let i=0;i<c.clues.length;i++)for(let j=i+1;j<c.clues.length;j++)for(let w=0;w<2;w++) {
   if(engine.supports(c,[i,j],w))allowed.push([i,j,w]);
 }
 assert.deepEqual(allowed,[[...pair,witness]]);
 console.log(c.title+" — "+all.length+" assemblies; unique: "+JSON.stringify(order)+".");
 for(const [i,clue] of c.clues.entries()){
   const others=engine.candidates(c.sheets.length,c.clues.filter((_,j)=>i!==j));
   const rival=others.find(o=>o.join()!==order.join()); assert.ok(rival);
   console.log("  Withhold "+clue.title+": "+others.length+" candidates; alternative "+JSON.stringify(rival));
 }
 const claim=c.witnesses[witness].claim;
 for(const i of pair)assert.ok(engine.candidates(c.sheets.length,[c.clues[i]]).some(o=>!engine.fits(claim,o)));
 const supported=engine.candidates(c.sheets.length,pair.map(i=>c.clues[i]));
 console.log("  Only sufficient pair: "+pair.map(i=>c.clues[i].title).join(" + ")+"; "+supported.length+" possible assemblies, all support "+c.witnesses[witness].name+". Both individual observations admit the rival.");
  // Each listed pair combines a physical mark and the textual reference.
  // Independent leaf-permutation oracle counts appear in evidence/citations.txt.
  const splits = {
    bell:{"0,2":[0,4],"1,2":[1,3]},
    salt:{"0,1":[7,1],"1,2":[4,0]},
    blue:{"0,3":[32,16],"1,3":[14,2],"2,3":[0,24]}
  };
  for (const [ids,counts] of Object.entries(splits[c.id])) {
    const cited=ids.split(",").map(Number);
    const results=engine.compareReadings(c,cited,c.start);
    assert.deepEqual(results.map(r=>r.count),counts);
    results.forEach(({count,order},w)=>{
      if(count===0){assert.equal(order,null);return;}
      assert.ok(cited.every(i=>engine.fits(c.clues[i],order)));
      assert.ok(engine.fits(c.witnesses[w].claim,order));
    });
    console.log("  Witness comparison "+ids+": "+counts.join(" / "));
  }

}
