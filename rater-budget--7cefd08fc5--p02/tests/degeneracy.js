"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const model=require(process.argv[2] ? path.resolve(process.argv[2]) : "../model");
const cases={
  repeated7:Array.from({length:7},()=>[0,.1,.2]),
  repeated3:Array.from({length:3},()=>[.1,.2]),
  repeated15:Array.from({length:15},()=>[0,1,4]),
  columns:[0,.1,.2].map(x=>Array(7).fill(x)),
  tiny:[0,1,2].map(x=>[0,1,2].map(y=>(y+x*2**-44))),
  scaledTiny:[0,1,2].map(x=>[0,1,2].map(y=>2**-160*(y+x*2**-44)))
};
const results={};
for(const [id,matrix] of Object.entries(cases)){
  const result=model.study(matrix,20,.8);
  results[id]={raw:result.raw,single:result.curve[0],crossings:result.crossings};
}
console.log(JSON.stringify(results,null,2));
if(process.argv[3]==="observe") process.exit();
for(const id of ["repeated7","repeated3","repeated15"]){
  const {raw,single,crossings}=results[id];
  assert.equal(raw.subject,0); assert.equal(raw.residual,0);
  assert.equal(single.relative,null); assert.equal(single.absolute,0);
  assert.equal(crossings.relative.status,"undefined");assert.equal(crossings.absolute.status,"unreachable");
}
assert.equal(results.columns.raw.residual,0); assert.equal(results.columns.single.relative,1);
assert.equal(results.columns.single.absolute,1);
for(const [id,scale] of [["tiny",1],["scaledTiny",2**-160]]){
  assert.equal(results[id].raw.subject,scale**2*2**-88);
  assert.equal(results[id].raw.residual,0); assert.equal(results[id].single.relative,1);
  assert.ok(results[id].single.absolute>0 && results[id].single.absolute<1e-24);
}
