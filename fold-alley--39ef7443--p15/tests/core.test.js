'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),A=require('../core');
const sample=()=>structuredClone(A.sample),close=(a,b)=>assert.ok(Math.abs(a-b)<1e-9,`${a} differs from ${b}`);
test('five elevations, 181 hinge positions, shared endpoints and rigid parallelogram diagonal',()=>{
  for(const b of sample().buildings)for(let angle=0;angle<=180;angle++){
    const {back,ridge,foot}=A.pose(b,angle),a=angle*Math.PI/180;
    close(Math.hypot(...back),b.h);close(Math.hypot(ridge[0]-back[0],ridge[1]-back[1]),b.d);
    close(Math.hypot(ridge[0]-foot[0],ridge[1]-foot[1]),b.h);
    close(ridge[0]-back[0],foot[0]);close(ridge[1]-back[1],foot[1]);
    close(Math.hypot(...ridge),Math.sqrt(b.d**2+b.h**2+2*b.h*b.d*Math.cos(a)));
    if(angle===0)assert.deepEqual(ridge,[b.h+b.d,0]);
    if(angle===90)assert.deepEqual(ridge,[b.d,b.h]);
    if(angle===180)assert.deepEqual(ridge,[b.d-b.h,0]);
  }
});
test('unsupported or invalid projects reject without mutation',()=>{
  for(const patch of [{x:4},{w:13},{h:11},{d:5},{d:99},{x:260},{x:65},{x:17.3},{h:NaN},{name:'   '},{type:['arcade']},{id:'atelier'},{type:'constructor'}]){
    const s=sample();Object.assign(s.buildings[0],patch);assert.throws(()=>A.validate(s));
  }
  for(const patch of [{version:2},{angle:-1},{angle:181},{angle:2.1},{title:'a'.repeat(65)},{buildings:null}])assert.throws(()=>A.validate({...sample(),...patch}));
});
test('3 mm webs, 8 mm margins, minimum tab, largest free bay and empty card',()=>{
  const b={...sample().buildings[0],x:8,w:14,h:12,d:6},s={...sample(),buildings:[b,{...b,id:'second',x:25}]};A.validate(s);
  s.buildings[1].x--;assert.throws(()=>A.validate(s));s.buildings=[];assert.deepEqual(A.gapFor(s),{x:8,w:42});
  s.buildings=[{...b,w:281}];assert.equal(A.gapFor(s),null);
  const empty={...s,buildings:[]};assert.equal(A.pattern(empty).filter(l=>l.kind==='valley').length,1);
});
test('only the standalone SVG declares the A4 print page', () => {
  const street = sample();
  const printRule = /<style>@page\s*\{\s*size:\s*A4 landscape;\s*margin:\s*0;\s*\}<\/style>/;
  const download = A.svg(street);
  const preview = A.svg(street, { standalone: false });
  assert.match(download, printRule);
  assert.doesNotMatch(preview, /@page/);
  assert.equal(download.replace(printRule, ''), preview);
});
