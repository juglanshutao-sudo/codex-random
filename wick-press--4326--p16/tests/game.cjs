"use strict";
const assert=require("node:assert/strict");
const w=require("../engine.js");
for(const seed of [0,1,1729,0xffffffff]){
  const pat=w.secret(seed);
  assert.match(pat,/^[1-6]{4}$/);
  assert.deepEqual(w.verify(w.play(w.fresh(seed),pat)).turns[0],{guess:pat,exact:4,near:0,remaining:1});
  assert.throws(()=>w.play(w.play(w.fresh(seed),pat),pat));
  let log=w.fresh(seed);
  const wrong=pat==="1111"?"2222":"1111";
  while(w.phase(log)==="playing")log=w.play(log,wrong);
  assert.equal(log.turns.length,8);assert.equal(w.phase(w.verify(log)),"lost");
  for(const field of ["exact","near","remaining"]){
    const fake=structuredClone(log);fake.turns[0][field]++;assert.throws(()=>w.verify(fake));
  }
  assert.throws(()=>w.verify({...log,turns:[...log.turns,log.turns[0]]}));
}
for(const seed of [-1,"1",1.2,4294967296])assert.throws(()=>w.fresh(seed));
assert.throws(()=>w.play(w.fresh(1),"1172"));
assert.equal(w.secret(0),"1111");
assert.equal(w.candidates([{guess:"1122",exact:0,near:4}]).join(","),"2211");
assert.equal(w.hint(w.codes),"1122");
const pool=w.narrow(w.codes,"1122",5);
assert.equal(pool.length,256);
assert.equal(w.distribution(pool,"1344").reduce((a,b)=>a+b),256);
console.log("种子极值、重复色、胜负八幕、胜后续写、三类记录篡改、非法码及候选分桶通过。");
// Paper's three-observation example prepares a seven-candidate state.
// No surviving candidate separates all seven, but an excluded probe does.
const seven=w.candidates([
  {guess:"1122",exact:1,near:0},
  {guess:"1344",exact:0,near:1},
  {guess:"3526",exact:1,near:2}
]);
assert.equal(seven.length,7);
assert.equal(w.forecast(seven,w.candidateHint(seven)).worst,2);
assert.equal(w.hint(seven),"1462");
assert.equal(w.forecast(seven,"1462").worst,1);
assert(!seven.includes("1462"));
const blind=w.forecast(pool,"1344");
assert.equal(blind.sizes[1],44);
assert.equal(blind.sizes.reduce((sum,n)=>sum+n),256);
console.log("七候选难例：候选内最坏剩 2，候选外探针 1462 将七种可能完全分开；公开分支总数与候选池一致。");
