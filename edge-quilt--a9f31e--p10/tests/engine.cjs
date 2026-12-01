"use strict";
const assert=require("node:assert/strict");
const {solve,sample,validate}=require("../engine.js");
let state=0x5372;
const pick=n=>((state=(Math.imul(state,1664525)+1013904223)>>>0)>>>8)%n;
function reference(p) {
  const row=[],{tiles,width,height,pins}=p;
  function place(i){
    if(i===width*height)return true;
    for(const t of tiles){
      if(pins[i] && pins[i]!==t.id)continue;
      if(i%width && row[i-1].edges[1]!==t.edges[3])continue;
      if(i>=width && row[i-width].edges[2]!==t.edges[0])continue;
      row[i]=t;
      if(place(i+1))return true;
    }
    return false;
  }
  return place(0);
}
function checkMap(p,got) {
  assert.equal(got.length,p.width*p.height);
  const tiles=got.map(id=>p.tiles.find(t=>t.id===id));
  for(let i=0;i<tiles.length;i++){
    if(p.pins[i]) assert.equal(tiles[i].id,p.pins[i]);
    if(i%p.width)assert.equal(tiles[i-1].edges[1],tiles[i].edges[3]);
    if(i>=p.width)assert.equal(tiles[i-p.width].edges[2],tiles[i].edges[0]);
  }
}
const results={trials:0,feasible:0,impossible:0,backtrackExample:null};
for(let i=0;i<700;i++){
  const p=sample();p.width=2+pick(2);p.height=2+pick(2);p.seed="probe-"+i;
  p.tiles=p.tiles.slice(0,2+pick(4)).map(t=>({...t,edges:Array.from({length:4},()=>pick(2))}));
  if(pick(2))p.pins[pick(p.width*p.height)]=p.tiles[pick(p.tiles.length)].id;
  const r=solve(p),expected=reference(p);
  assert.equal(r.status,expected?"solved":"conflict");
  assert.deepEqual(r,solve(p));
  if(expected){
    checkMap(p,r.map);results.feasible++;
    if(r.stats.backtracks && !results.backtrackExample)results.backtrackExample={input:p,output:r};
  }else{assert.ok(r.witness);results.impossible++;}
  results.trials++;
}
assert.ok(results.backtrackExample);
const p=sample();
p.pins={0:"t4",1:"t1"};
const w=solve(p);assert.equal(w.status,"conflict");assert.equal(w.witness.from,0);assert.equal(w.witness.to,1);
p.pins={};
assert.equal(solve(p,0).status,"limit");
for(const dims of [[18,18],[2,18],[18,2]]){
  [p.width,p.height]=dims;checkMap(p,solve(p).map);
}
const j=JSON.parse(JSON.stringify(p));assert.deepEqual(validate(j),p);
for(const patch of [{width:0},{height:19},{tiles:[]},{pins:{"-1":"t1"}},{seed:""},{pins:{0:"missing"}}])assert.throws(()=>validate({...p,...patch}));

// A coordinate-placement recommendation uses fixed neighbours, not the disposable fill.
const {placementAt}=require("../engine.js");
const local=sample();local.width=3;local.height=3;
local.tiles=["0000","0100","1000","0001","0010","1212","2121"].map((e,i)=>({
  id:"a"+i,name:"specimen "+i,motif:"reed",edges:[...e].map(Number)
}));
local.pins={1:"a4",5:"a6",7:"a2",3:"a6"};
// N from top.S=1, E from right.W=1, S from bottom.N=1, W from left.E=1.
assert.deepEqual(placementAt(local,4).seams.map(s=>s.edge),[1,1,1,1]);
assert.deepEqual(placementAt(local,4).choices,[]);
local.pins={2:"a5"};
assert.equal(placementAt(local,3).seams.length,0); // no row wrap
assert.deepEqual(placementAt(local,1).seams,[{direction:1,neighbor:2,edge:2}]);
assert.deepEqual(placementAt(local,1).choices,["a5"]);
console.log(JSON.stringify({...results,pinnedConflict:w.witness,maximumSheet:"18 by 18 valid",zeroDecisions:"limit"},null,2));
