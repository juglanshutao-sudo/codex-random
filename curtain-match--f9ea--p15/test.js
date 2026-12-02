"use strict";
const assert = require("node:assert/strict");
const {solve,base,examples} = require("./planner");
const {svg} = require("./proof");
const {execFileSync,spawnSync} = require("node:child_process");
const tests=[];
function test(name,body){body();tests.push(name)}
// Independent brute oracle: inspect successive integer quarter-mm ticks rather
// than solving a modular start formula. No access to solver internals.
function brute(j) {
  const tick=4, R=j.repeat*tick, D=j.match==="quarter"?R/4:j.match==="half"?R/2:j.match==="straight"?0:j.shift*tick;
  const span=(j.heading+j.height+j.hem)*tick;
  function visit(used,cursor) {
    if(used.size===j.panels) return cursor;
    let best=Infinity;
    for(let i=0;i<j.panels;i++) if(!used.has(i)) {
      let s=cursor;
      while((j.initial*tick + s+j.heading*tick-j.anchor*tick-i*D)%R!==0) s++;
      best=Math.min(best,visit(new Set([...used,i]),s+span));
    }
    return best;
  }
  return visit(new Set(),0)/tick;
}
test("published worksheet, optimal reorder and exact roll-end boundary",()=>{
  const p=solve(examples.studio);
  assert.equal(p.used,11600);assert.equal(p.hangingOrderUsed,12320);assert.equal(p.gapTotal,1200);
  assert.equal(solve({...base,roll:11600}).fit,true);
  assert.equal(solve({...base,roll:11599.99}).shortage,0.01);
  assert.equal(p.seams.length,3);assert.ok(p.seams.every(s=>s.difference===0));
});
test("exhaustive permutation and tick-scan oracle (192 jobs)",()=>{
  for(const match of ["half","quarter","straight","custom"]) for(const repeat of [7,8,11])
    for(let heading=0;heading<4;heading++) for(const initial of [0,1,3,5]){
      const j={...base,match,repeat,heading,initial,anchor:1,shift:-3,panels:5,height:11.25,hem:1.5};
      const p=solve(j);assert.equal(p.used,brute(j));assert.ok(p.seams.every(s=>s.difference===0));
    }
});
test("all roll measurements conserved; folds, quarter and sign revalidated",()=>{
  for(const j of Object.values(examples)){
    const p=solve(j);let cursor=0;
    for(const c of p.cuts){
      assert.equal(c.start-cursor,c.gap);assert.equal(c.end-c.start,c.length);
      assert.equal(c.fold-c.start,j.heading);assert.equal(c.end-c.bottomFold,j.hem);
      assert.equal(c.bottomFold-c.fold,j.height);
      assert.equal((j.initial+c.fold)%j.repeat,c.left);cursor=c.end;
    }
    assert.equal(cursor,p.used);assert.equal(p.used+p.tail-p.shortage,j.roll);
    const xml=svg(j,p);assert.ok(xml.startsWith('<svg'));assert.ok(xml.includes('mm" viewBox'));
  }
});
test("real workroom near-whole and near-half examples use different schedules",()=>{
  const make=repeat=>solve({...base,repeat,height:1800,heading:150,hem:150,initial:0,anchor:150});
  assert.ok(make(550).saved>0);assert.equal(make(500).saved,0);
});
test("empty, malformed and oversized numeric jobs rejected",()=>{
  for(const value of [{}, {...base,panels:17},{...base,repeat:0},{...base,roll:NaN},{...base,shift:"1",match:"custom"},{...base,initial:720},{...base,heading:1.001}]) assert.throws(()=>solve(value));
});
test("single full width; precision of short fractional repeat",()=>{
  const p=solve({...base,panels:2,repeat:0.01,match:"quarter",initial:0,anchor:0,heading:0});
  assert.equal(p.shift,.0025);assert.equal(p.seams[0].difference,0);
  assert.deepEqual(solve({...base,panels:1}).seams,[]);
});
test("CLI exported schedule and proof round-trip",()=>{
  const j=examples.manila;
  assert.deepEqual(JSON.parse(execFileSync(process.execPath,["cut.js","examples/manila.json"])),solve(j));
  assert.ok(execFileSync(process.execPath,["cut.js","examples/manila.json","svg"],{encoding:"utf8"}).includes("Manila"));
  assert.equal(spawnSync(process.execPath,["cut.js","missing.json"]).status,1);
});
test("chalk proof independently recovers heading, signed mismatch, intersecting cuts and overrun",()=>{
  const check=starts=>require("./marks").check(base,starts,require("./planner"));
  assert.equal(check([0,6120,2880,9000]).ok,true);
  const slipped=check([0,6180,2880,9000]);
  assert.deepEqual(slipped.violations.map(v=>[v.kind,v.difference]),[["join",60],["join",-60]]);
  assert.deepEqual(check([5,6125,2885,9005]).violations,[{kind:"heading",panel:1,difference:5}]);
  assert.ok(check([0,6120,2880,9720]).violations.some(v=>v.kind==="overrun" && v.amount===320));
  assert.ok(check([0,6120,2880,8280]).violations.some(v=>v.kind==="overlap" && v.amount===440));
  for(const starts of [[1,2],[0,6120,2880,-1],[0,false,2880,9000],[0,.001,2880,9000]]) assert.throws(()=>check(starts));
  assert.equal(spawnSync(process.execPath,["cut.js","examples/chalk-error.json","checked-svg"]).status,2);
});
console.log(tests.map(s=>"PASS "+s).join("\n"));
