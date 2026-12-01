'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),S=require('../engine.js');
test('serialized recipes reconstruct every prefix exactly',()=>{
  const r=S.defaults(),copy=S.validate(JSON.parse(JSON.stringify(r)));
  for(let i=0;i<=r.events.length;i++) assert.equal(S.print(r,i),S.print(copy,i));
});
test('fault age affects a later draping contact; beds below a new fault move together',()=>{
  const r=S.defaults(),events=r.events.slice(0,5),last=events.pop(),fault=events.pop();
  const old=S.model({...r,events:[...events,fault,last]}),young=S.model({...r,events:[...events,last,fault]});
  const base=S.model({...r,events}),moved=S.model({...r,events:[...events,fault]});
  const offsets=moved.surface.map((n,i)=>Math.round(n-base.surface[i]));
  assert.deepEqual([...new Set(offsets)],[0,-fault.amount]);
  assert.ok(Math.max(...old.surface.map((n,i)=>Math.abs(n-young.surface[i])))>20);
});
test('erosion truncates bedding, removes a thin unit and exposes older material',()=>{
  const r={...S.defaults(),events:[{id:1,type:'deposit',amount:7,material:'sand'},{id:2,type:'erosion',amount:90,position:50}]};
  const before=S.model(r,1),out=S.model(r),i=90;
  assert.equal(out.beds[1].top[i],out.beds[1].bottom[i]);
  assert.ok(out.beds[0].top[i]<before.beds[0].top[i]);
  assert.equal(out.beds[1].birth[i],before.beds[1].birth[i]);
});
test('seed, empty history, bounds and foreign data',()=>{
  const r=S.defaults(); assert.notEqual(S.print(r),S.print({...r,seed:0}));
  assert.match(S.print({...r,events:[]}),/EVENT 00/);
  for(const bad of [{seed:-1},{events:Array(25).fill(r.events[0])},{events:[r.events[0],r.events[0]]},{events:[{id:2,type:'fault',amount:0,position:20}]},{events:[{id:2,type:'deposit',amount:12,material:'constructor'}]}]) assert.throws(()=>S.validate({...r,...bad}));
});

test('import rejects array-valued material even when its string conversion names a rock',()=>{
  const r=S.defaults();r.events[0].material=['shale'];assert.throws(()=>S.validate(r),/material/);
});
