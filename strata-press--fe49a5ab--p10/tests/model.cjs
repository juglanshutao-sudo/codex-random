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
test('archived format reproduces all eight V1 preview hashes in sequence',()=>{
  const legacy=S.validate({...S.defaults(),format:'strata-press/1'});
  const digest=require('node:crypto').createHash('sha256');
  for(let step=0;step<=7;step++)digest.update(S.print(legacy,step));
  assert.equal(digest.digest('hex'),'7fbdd440a62210c094bad0460a3e6ca418b8fabcf0cc8434fea98d9e3e0afac1');
});
test('a younger bed drapes smoothly away from the actual fault plane',()=>{
  function curvature(format){
    const r=S.defaults();r.format=format;r.events=r.events.slice(0,5);
    const surface=S.model(r).surface;
    const reference=S.model({...r,events:r.events.filter(e=>e.type!=='fault')}).surface;
    const offset=surface.map((v,i)=>v-reference[i]);
    return Math.max(...Array.from({length:31},(_,j)=>j+97).filter(i=>i!==111&&i!==112)
      .map(i=>Math.abs(offset[i-1]-2*offset[i]+offset[i+1])));
  }
  assert.ok(curvature('strata-press/1')>14);
  assert.ok(curvature('strata-press/2')<.5);
});
