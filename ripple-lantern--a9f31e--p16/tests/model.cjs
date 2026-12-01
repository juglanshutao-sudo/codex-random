const assert=require("node:assert/strict");
const o=require("../optics.js");
const s=o.initial(), flat={...s,angle:0,sources:[]};
function stats(a) {
  const mean=a.reduce((p,v)=>p+v,0)/a.length;
  return {mean,sd:Math.sqrt(a.reduce((p,v)=>p+(v-mean)**2,0)/a.length),peak:Math.max(...a)};
}
const base=stats(o.field(flat,120,80));
assert.ok(Math.abs(base.mean-1)<0.001 && base.sd<0.001);
const theta=35*Math.PI/180;
const hit=o.project(0,0,[0,0,0],[Math.sin(theta),-Math.cos(theta)]);
const expected=0.72*Math.tan(Math.asin(Math.sin(theta)/1.333));
assert.ok(Math.abs(hit[0]-expected)<1e-12 && hit[1]===0);
const wave=o.field(s,120,80), observed=stats(wave);
assert.ok(Math.abs(observed.mean-1)<0.001 && observed.sd>0.2);
assert.deepEqual(wave,o.field(JSON.parse(JSON.stringify(s)),120,80));
assert.notDeepEqual(wave,o.field({...s,time:s.time+1},120,80));
assert.notDeepEqual(wave,o.field({...s,seed:s.seed+1},120,80));
assert.throws(()=>o.check({...s,sources:[{x:"0.3",y:0.5}]}));
assert.throws(()=>o.check({...s,palette:"constructor"}));
assert.throws(()=>o.check({...s,palette:["Ember"]}));
assert.deepEqual(o.check(s),s);
console.log(JSON.stringify({grid:[120,80],flat:base,incidence_degrees:35,hit:hit[0],snell:expected,wave:observed,repeats:true},null,2));
