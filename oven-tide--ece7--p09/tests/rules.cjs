const assert=require("node:assert/strict"), g=require("../oven.js"), solve=require("./solve.cjs");
let initial=g.start(0);
for(const a of ["load:2","heat:180","load:99",null]) assert.throws(()=>g.step(initial,a));
let hot=g.step(initial,"heat:220");
assert.equal(hot.heat,190);
assert.equal(initial.t,0);
assert.match(g.reason(hot,0),/180/);
let expiry=g.replay(0,["wait","wait","wait"]);
assert.equal(expiry.jobs[0].state,"lost");assert.ok(!g.reason(expiry,1));
let occupied=g.replay(0,["load:1","load:0"]);
assert.equal(occupied.jobs.filter(j=>j.state==="oven").length,2);
assert.equal(occupied.jobs[1].slot,0);assert.equal(occupied.jobs[0].slot,1);
let retained=g.replay(0,["load:0","load:1"]);
assert.equal(retained.jobs[1].slot,1);assert.equal(retained.jobs[0].state,"sold");
let held=g.replay(2,["load:0","heat:180","wait","load:2","wait"]);
assert.equal(held.jobs[2].left,1); // 200 and 190 count while heating away
let paused=g.step(held,"wait");
assert.equal(paused.heat,180);assert.equal(paused.jobs[2].left,1);
for(let i=0;i<g.shifts.length;i++){
 const first=g.start(i),win=solve(first);
 const last=g.replay(i,win.actions);
 assert.ok(g.ended(last));assert.equal(g.score(last),first.jobs.length);assert.deepEqual(g.legal(last),[]);
 assert.throws(()=>g.step(last,"wait"));
 let lose=first;while(!g.ended(lose)) lose=g.step(lose,"wait");assert.equal(g.score(lose),0);
}
for(const x of [[],["load:23"],{},["wait","bad"]]){if(x.length!==0) assert.throws(()=>g.replay(0,x));}
console.log("Rules passed: three wins and losses, inclusive windows, thermal inertia and pause, two occupied slots, illegal actions and terminal state.");
