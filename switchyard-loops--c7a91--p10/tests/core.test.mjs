import test from 'node:test';
import assert from 'node:assert/strict';
import {trace,nearest,popcount} from '../src/engine.js';
import {charts,openChart,restore} from '../src/charts.js';
for(const [i,chart] of charts.entries()) test(chart.name+' has an exact minimum and multiple equivalent outcomes',()=>{
  const level=openChart(i), {b,answers,start}=level;
  assert(answers.length>=2);assert.equal(nearest(start,answers).distance,level.par);
  for(const seed of [1,89,0xffffffff]){
    const variant=openChart(i,seed);
    assert.equal(variant.start,openChart(i,seed).start);
    assert.notEqual(variant.start,start);assert.equal(nearest(variant.start,answers).distance,level.par);
  }
  for(const answer of answers){
    assert.deepEqual(trace(b,answer).pairs,level.pairs);assert.equal(trace(b,answer).loops.length,level.rings);
    for(const fixed of level.fixed)assert.equal((start^answer)&(1<<fixed),0);
  }
  let mask=start;
  for(let left=level.par;left;left--){
    const {tile,distance}=nearest(mask,answers);assert.equal(left,distance);assert(!level.fixed.includes(tile));
    mask^=1<<tile;
  }
  assert(answers.includes(mask));assert.equal(popcount(mask^start),level.par);
});
test('save validation rejects illegal flips, malformed history, and play after completion',()=>{
  const l=openChart(0),valid={index:0,seed:0,version:1,hints:0,history:[0,0]};
  assert.equal(restore(l,valid).mask,l.start);
  for(const change of [{index:3},{seed:1},{version:2},{history:[2]},{history:[99]},{history:['0']},{hints:-1},{history:null}])assert.equal(restore(l,{...valid,...change}),null);
  const history=[];let mask=l.start;
  while(!l.answers.includes(mask)){const {tile}=nearest(mask,l.answers);history.push(tile);mask^=1<<tile;}
  assert.equal(restore(l,{...valid,history}).mask,mask);assert.equal(restore(l,{...valid,history:[...history,0]}),null);
});
test('unknown chart / seed rejected',()=>{for(const [i,s] of [[8,0],[0,-1],[1,.5],[1,2**32]])assert.throws(()=>openChart(i,s),RangeError);});
