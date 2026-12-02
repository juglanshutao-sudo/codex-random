"use strict";
const assert=require("node:assert/strict");
const crypto=require("node:crypto");
const fs=require("node:fs");
const {Field,W,H,plates,pixels}=require("./field.js");
function digest(f){
  const h=crypto.createHash("sha256");
  for(const a of [f.u,f.v,f.wall])h.update(Buffer.from(a.buffer));
  return h.digest("hex");
}
function ranges(f){return [Math.min(...f.u),Math.max(...f.u),Math.min(...f.v),Math.max(...f.v)];}
const blank=new Field();blank.grow(50);
assert.deepEqual(ranges(blank),[1,1,0,0]);
const scalar=new Field(),center=42*W+50;
scalar.u[center]=.5;scalar.v[center]=.25;scalar.grow();
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-6);
near(scalar.u[center],.5+.16*2-.5*.25*.25+.5*scalar.feed);
near(scalar.v[center],.25-.08+.5*.25*.25-(scalar.feed+scalar.kill)*.25);
near(scalar.v[center+1],.02);
for(let i=0;i<plates.length;i++){
  const f=new Field(i).start(),same=new Field(i).start(),other=new Field(i,plates[i].seed+1).start();
  assert.equal(digest(f),digest(same));assert.notEqual(digest(f),digest(other));
  assert(Math.max(...f.v)>.1);
  f.brush(55,49,4,"barrier");f.brush(55,49,2,"erase");f.brush(55,49,1,"reagent");
  const saved=JSON.parse(JSON.stringify(f.save())),restored=Field.open(saved);
  assert.equal(digest(f),digest(restored));f.grow(57);restored.grow(57);assert.equal(digest(f),digest(restored));
  console.log(plates[i].name,digest(f),ranges(f));
}
const blocked=new Field();
for(let y=0;y<H;y++)blocked.wall[y*W+99]=1;
blocked.neighbours();blocked.brush(96,70,2,"reagent");
blocked.grow(10);
function rightMax(f){return f.v.reduce((m,v,i)=>i%W>=100?Math.max(m,v):m,0);}
assert.equal(rightMax(blocked),0);
blocked.brush(99,70,1,"erase");blocked.grow(10);assert(rightMax(blocked)>0);
console.log("Right after opening one-cell passage:",rightMax(blocked));
for(const feed of [.020,.060]){
  for(const kill of [.050,.070]){
    const f=new Field();f.feed=feed;f.kill=kill;f.start();f.grow(500);
    const bounds=ranges(f);assert(bounds.every(v=>Number.isFinite(v)&&v>=0&&v<=1));
    console.log("1180 steps",feed,kill,bounds);
  }
}
const sample=JSON.parse(fs.readFileSync("evidence/ui/desktop-field.json","utf8"));
const recovered=Field.open(sample);assert(recovered.wall.some(v=>v));
for(const altered of [{format:"old"},{u:[]},{kill:Infinity},{seed:-1},{age:null}]){
  assert.throws(()=>Field.open({...sample,...altered}));
}
const p=pixels(recovered,1);assert.equal(p.length,W*H*4);assert(p.some((v,i)=>i%4===0&&v>210));
console.log("Single-step oracle, wall and erase, seeds, save/reopen, invalid input and render checks passed.");
