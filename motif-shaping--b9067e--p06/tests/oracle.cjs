'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {plan,defaults,methods}=require('../shaper.js');
// Enumerate subsets of old positions, independently of the planner's candidate list and recurrence.
function exhaustive(n,mask,method) {
  const winners=new Map();
  for(let bits=0;bits<2**n;bits++) {
    const sites=[], used=new Set();
    let valid=true;
    for(let i=0;i<n;i++) {
      if (!(bits & (1<<i))) continue;
      const pair=method!=='kfb', second=i+1;
      if ((mask&(1<<i)) || (pair && (second>=n || (mask&(1<<second)))) || used.has(i)) {valid=false;break;}
      if(method==='k2tog') used.add(second);
      sites.push(i+1);
    }
    if(!valid) continue;
    const d=sites.length;
    let sum=0;
    sites.forEach((a,k)=>{const x=a-(method==='kfb'?0.5:0); sum+=(2*d*x-(2*k+1)*n)**2;});
    const prior=winners.get(d);
    const at=prior?.sites.findIndex((v,i)=>v!==sites[i]);
    if(!prior || sum<prior.sum || (sum===prior.sum && at>=0 && sites[at]<prior.sites[at])) winners.set(d,{sum,sites});
  }
  return winners;
}
let yes=0,no=0;
for(let n=1;n<=8;n++) for(let mask=0;mask<2**n;mask++) for(const method of methods) {
  const best=exhaustive(n,mask,method);
  const list=Array.from({length:n},(_,i)=>i+1).filter(a=>(mask>>(a-1))&1);
  for(let d=0;d<=n;d++) {
    const target=n+(method==='k2tog'?-d:d);
    if(!target) continue;
    const cfg={...defaults,old:n,target,method,edges:0,motifs:list.join(',')};
    if(!best.has(d)) {assert.throws(()=>plan(cfg),/本行最多/); no++;continue;}
    const p=plan(cfg), opt=best.get(d);
    assert.deepEqual(p.anchors,opt.sites);
    assert.equal(p.score,d?opt.sum/(4*d*d):0);
    assert.equal(p.capacity,Math.max(...best.keys()));
    assert.deepEqual(p.units.flatMap(u=>u.inputs),Array.from({length:n},(_,i)=>i+1));
    assert.deepEqual(p.units.flatMap(u=>u.outputs),Array.from({length:target},(_,i)=>i+1));
    for(const a of list) assert.equal(p.oldToNew[a-1].length,1);
    for(const [i,outputs] of p.oldToNew.entries()) for(const out of outputs) assert.ok(p.newToOld[out-1].includes(i+1));
    yes++;
  }
}
console.log('1–8 old stitches, every protection mask, all three methods and all positive targets through a change of N: '+yes+' feasible and '+no+' infeasible cases matched.');
for(const name of ['double-cable','sleeve-gap','waist-decrease']) {
 const p=plan(JSON.parse(fs.readFileSync(__dirname+'/../examples/'+name+'.json')));
 assert.deepEqual(p.anchors,[4,12,20]); assert.equal(p.consumed,24);
 console.log(name+': '+p.consumed+' → '+p.produced+', anchors '+p.anchors+', squared deviation '+p.score);
}
for(const patch of [{old:''},{old:2.3},{old:401},{target:false},{target:801},{edges:13},{motifs:'2-30'},{motifs:'9-4'},{motifs:'6x'},{method:'yo'},{method:'k2tog'}]) assert.throws(()=>plan({...defaults,...patch}));
assert.doesNotThrow(()=>plan({...defaults,name:'<sample>',old:400,target:800,edges:0,motifs:''}));
assert.equal(plan({...defaults,old:8,target:11,edges:1,motifs:'3,5,7'}).produced,11);
assert.throws(()=>plan(JSON.parse(fs.readFileSync(__dirname+'/../examples/isolated-free.json'))),/最多可做 0 次/);
console.log('Invalid inputs rejected. 400→800 kfb, isolated-site recovery and zero capacity checked.');
