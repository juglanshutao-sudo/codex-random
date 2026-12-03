const assert = require("node:assert/strict");
const {ids,sample,solve,encode,validate,digits} = require("../core.js");
const fs=require("node:fs"),path=require("node:path");
const root=path.resolve(__dirname,"..");
const summary={};
for(const s of ["partial","whole","layered","conflict","raw"]){
  const r=sample(s),v=solve(r);
  fs.writeFileSync(path.join(root,"examples",s+".json"),JSON.stringify(r,null,2)+"\n");
  summary[s]={status:v.status,count:v.count??null,witnesses:v.witnesses??[],conflict:v.conflict||[],unresolved:v.unresolved||[]};
}
let everything=sample();
for(const id of ids) everything.cords[id]=Array.from({length:3},()=>({kind:"lost"}));
everything.relations=[];
let sol=solve(everything);assert.equal(sol.count,1000**4);assert.equal(sol.filtered.P2.length,1000);
everything.relations=[{total:"T1",parts:["P1","P2","P1s1"]}];
sol=solve(everything);assert.equal(sol.count,1000*1001*1002/6);assert.equal(sol.filtered.T1.length,1000);
summary.allUnknown={unconstrained:1000**4,threeSummands:sol.count,witnesses:sol.witnesses};
const noAuto=sample();noAuto.relations=[];assert.equal(solve(noAuto).count,100);
const jointConflict=sample("whole");
jointConflict.cords.P2=encode(100);jointConflict.cords.P2[2]={kind:"lost"};
jointConflict.cords.P1s1=encode(102);
jointConflict.relations=[{total:"P2",parts:["P1"]},{total:"P2",parts:["P1s1"]}];
assert.equal(solve(jointConflict).conflict.length,2);
summary.jointConflict=solve(jointConflict);
for(const i of [0,1,2]) for(const n of [101,100,1,209]){
  const r=sample("whole");r.relations=[];r.cords.P1=encode(n);r.cords.P1[i]={kind:"covered"};
  const v=solve(r);assert.equal(v.domains.P1.length,10);assert.ok(v.domains.P1.includes(n));
}
let seed=2403;
function random(n){seed=(1664525*seed+1013904223)>>>0;return seed%n;}
let seen={unique:0,multiple:0,conflict:0},cases=0;
for(let j=0;j<85;j++){
  const r=sample("whole");
  const x=random(100),y=random(100),z=random(10);const nums=[x,y,z,x+y];
  ids.forEach((id,i)=>r.cords[id]=encode(nums[i]));
  for(let k=0;k<3;k++){const id=ids[random(4)],p=random(3);r.cords[id][p]={kind:"lost"};}
  if(j%3===0)r.relations=[];
  if(j%4===0)r.relations.push({total:"P1",parts:["P1s1"]});
  const got=solve(r),dom=got.domains;let count=0;
  const sets=Object.fromEntries(ids.map(id=>[id,new Set()]));
  for(const a of dom.P1)for(const b of dom.P2)for(const c of dom.P1s1)for(const d of dom.T1){
    const w={P1:a,P2:b,P1s1:c,T1:d};
    if(!r.relations.every(eq=>eq.parts.reduce((s,id)=>s+w[id],0)===w[eq.total]))continue;
    count++;ids.forEach(id=>sets[id].add(w[id]));
  }
  assert.equal(got.count,count);seen[got.status]++;
  if(count)for(const id of ids)assert.deepEqual(got.filtered[id],[...sets[id]].sort((a,b)=>a-b));
  for(const w of got.witnesses??[])assert.ok(r.relations.every(eq=>eq.parts.reduce((s,id)=>s+w[id],0)===w[eq.total]));
  cases++;
}
summary.differential={cases,outcomes:seen,seed:2403};
const invalid=[{}, {...sample(),format:"cord-accounts/2"}, {...sample(),relations:[{total:"P1",parts:["P1"]}]},
  {...sample(),relations:[{total:"P1",parts:["P2","P2"]}]}, {...sample(),cords:{P1:[]}}];
invalid.forEach(r=>assert.throws(()=>validate(r)));
for(const n of [-1,0.5,1000,NaN])assert.throws(()=>encode(n));
assert.deepEqual(digits({kind:"single",count:1},2),[]);
assert.equal(solve(sample("layered")).witnesses[0].P1s1,12);
assert.equal(solve(sample("raw")).status,"uninterpreted");
summary.rejectedRecords=invalid.length;
console.log(JSON.stringify(summary,null,2));
