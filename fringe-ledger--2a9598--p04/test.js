"use strict";
const assert=require('node:assert/strict');
const P=require('./phase.js');
const {test}=require('node:test');
const fixture=(width,height,truth,visible=truth.map(()=>true))=>({width,height,truth,visible,wrapped:truth.map(P.wrap)});
test('canonical half turn and converse when traversing an edge backwards',()=>{
  assert.equal(P.wrap(128),-128);assert.equal(P.wrap(-128),-128);
  assert.equal(P.gradient([0,-128],0,1),-128);assert.equal(P.gradient([0,-128],1,0),128);
});
test('elementary charge and masked loop',()=>{
  const data=fixture(2,2,[0,110,0,180]);
  assert.deepEqual(P.charges(data),[{x:0,y:0,value:1}]);
  data.visible[1]=false;assert.deepEqual(P.charges(data),[]);
});
test('strict Itoh condition on rectangular planes including negatives, high slopes and masks',()=>{
  for(const [dx,dy] of [[127,-127],[-111,1],[9,-4],[0,0]]) for(const mask of ['none','hole','split']) {
    const {visible}=P.scene({width:17,height:11,mask});
    const truth=Array.from({length:187},(_,i)=>i%17*dx+Math.floor(i/17)*dy-651);
    const d=fixture(17,11,truth,visible);
    for(const method of ['scan','quality']){
      const t=P.forest(d,method);assert.equal(P.evaluate(d,t).wrong,0);
      assert.equal(t.components,mask==='split'?2:1);
    }
    assert.equal(P.charges(d).length,0);
  }
});
test('disconnected anchors, 1-cell, empty mask and integer-period free offset',()=>{
  for(const method of ['scan','quality']) {
    for(const vis of [[false,false,false],[true,false,false],[true,false,true]]) {
      const d=fixture(3,1,[17,89,1253],vis), t=P.forest(d,method);
      assert.equal(t.components,vis.filter(Boolean).length);
      const score=P.evaluate(d,t);assert.equal(score.wrong,0);
      assert.equal(score.rate,vis.some(Boolean)?0:null);
    }
  }
});
test('one-turn jump is invisible, jointly anchored/independently anchored outcomes differ',()=>{
  for(const mask of ['none','split']){
    const a=P.run({amplitude:0,mask}),b=P.run({amplitude:0,mask,step:256});
    assert.deepEqual(b.data.wrapped,a.data.wrapped);assert.equal(b.charges.length,0);
    for(const key of ['scan','quality']) {
      assert.deepEqual(a[key].estimate,b[key].estimate);
      assert.equal(b[key+'Score'].wrong,mask==='none'?1600:0);
    }
  }
});
test('quality loses on fixed 4x4 counterexample',()=>{
  const truth=[-55,-81,37,-32,-28,-95,8,-54,82,118,97,29,31,89,41,-61];
  const d=fixture(4,4,truth);
  assert.equal(P.evaluate(d,P.forest(d,'scan')).wrong,0);
  assert.equal(P.evaluate(d,P.forest(d,'quality')).wrong,11);
});
test('unwrapper sees only observations, emits congruent values; path localizes first error',()=>{
  const d=P.scene({seed:7});
  const {truth,clean,...input}=d;
  for(const method of ['scan','quality']){
    const t=P.forest(input,method),score=P.evaluate(d,t);
    for(let i=0;i<truth.length;i++)assert.equal(P.wrap(t.estimate[i]),d.wrapped[i]);
    const bad=score.error.findIndex(n=>n!==0);
    assert.ok(bad>=0);
    const {path,first}=P.trace(d,t,bad);
    assert.equal(path[0],t.anchor[bad]);assert.equal(path.at(-1),bad);
    assert.ok(first);assert.notEqual(d.truth[first[1]]-d.truth[first[0]],P.gradient(d.wrapped,...first));
  }
});
test('column scan matches vertical accumulation and the independent per-scene anchors',()=>{
  for(const mask of ['none','split','hole']) {
    const d=P.scene({mask}),col=P.forest(d,'column'),row=P.forest(d,'scan');
    assert.deepEqual(col.anchor,row.anchor);
    if(mask==='none') {
      for(let i=1;i<d.truth.length;i++) assert.equal(col.parent[i],i<d.width?i-1:i-d.width);
    }
    const clean=P.run({mask,amplitude:0},'column');
    assert.equal(clean.scanScore.wrong,0);
  }
});
test('inspectable witnesses give exact counts with and without a masked separating column',()=>{
  assert.deepEqual(P.witnesses({amplitude:120,mask:'none'}),{observed:3200,observationsChanged:0,truthsChanged:1600});
  assert.deepEqual(P.witnesses({amplitude:120,mask:'split'}),{observed:3160,observationsChanged:0,truthsChanged:1560});
});
test('phase around masked hole may wind even when no 2x2 cell has a charge',()=>{
  const ring=[0,1,2,5,8,7,6,3],truth=Array(9).fill(0);
  ring.forEach((i,k)=>truth[i]=32*k);
  const d=fixture(3,3,truth,truth.map((_,i)=>i!==4));
  assert.deepEqual(P.charges(d),[]);
  assert.equal(ring.reduce((s,v,k)=>s+P.gradient(d.wrapped,v,ring[(k+1)%8]),0),256);
});
