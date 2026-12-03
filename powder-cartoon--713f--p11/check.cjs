'use strict';
const assert=require('node:assert/strict');
const {createHash}=require('node:crypto');
const art=require('./art.js'), engine=require('./engine.js'), print=require('./print.js');
const checksum=s=>createHash('sha256').update(s).digest('hex');
const summary={};
for(const item of art.catalog){
  const r={...print.defaults,moth:item.id};
  const fine=print.paths({...r,spacing:.75}),coarse=print.paths({...r,spacing:2.5});
  const count=ls=>ls.reduce((n,l)=>n+l.holes.length,0);
  assert(count(fine)>count(coarse));
  for(const l of [...fine,...coarse]){
    assert(l.length>0 && l.holes.every(p=>p.every(Number.isFinite)));
    assert(l.closed || l.holes.length>=2);
  }
  const base=print.plate(r);
  assert.equal(checksum(base),checksum(print.plate(r)));
  const varied={...r,seed:999,spread:1.35,dx:-2,dy:3};
  assert.notEqual(checksum(base),checksum(print.plate({...r,seed:999})));
  assert.equal(print.plate(varied,'pinA'),print.plate(r,'pinA'));
  assert.equal(print.plate(varied,'pinB'),print.plate(r,'pinB'));
  assert.equal(print.plate({...r,spacing:2},'drawing'),print.plate(r,'drawing'));
  const marks=svg=>Array.from(svg.matchAll(/<circle cx="([^"]+)" cy="([^"]+)" r="[^"]+" opacity="/g),m=>Math.hypot(+m[1],+m[2]));
  const rms=a=>Math.sqrt(a.reduce((s,x)=>s+x*x,0)/a.length);
  const tight=rms(marks(print.plate({...r,spread:.2}))),wide=rms(marks(print.plate({...r,spread:.8})));
  assert(wide/tight>3.95 && wide/tight<4.05);
  summary[item.id]={fine:count(fine),coarse:count(coarse),default:count(print.paths(r)),tightRms:tight,wideRms:wide,sha256:checksum(base)};
}
assert.equal(print.validate({...print.defaults,spacing:1.273}).spacing,1.273);
assert(print.plate({...print.defaults,dx:.001}).includes('translate(0.0032 0)'));
for(const bad of [{spacing:1.2731},{spread:.42301},{dx:.00001},{seed:-2},{seed:1.2},{seed:NaN},{spread:0},{spacing:9},{dx:null},{moth:'x'},{format:'?'}]) assert.throws(()=>print.validate({...print.defaults,...bad}));
assert.throws(()=>engine.geometry({start:[0,0],segs:[]},0));
console.log(JSON.stringify(summary,null,2));
