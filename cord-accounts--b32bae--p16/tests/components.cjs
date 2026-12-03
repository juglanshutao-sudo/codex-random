const assert=require("node:assert/strict");
const fs=require("node:fs"), path=require("node:path");
const {ids,sample,solve,encode,candidates,compareReading}=require("../core.js");
const out={};
const other=()=>({kind:"other",raw:"双轴状，数值不明"});
function brief(r){
  const s=solve(r);
  return {status:s.status,fullCount:s.count??null,unresolved:s.unresolved,deferred:s.deferred,
    groups:s.groups.map(g=>({members:g.members,relations:g.relations,count:g.count,witnesses:g.witnesses,conflict:g.conflict??[]}))};
}
function group(s,id){return s.groups.find(g=>g.members.includes(id));}
for(const key of ["localConflict","localReadings"]){
  const r=sample(key);
  fs.writeFileSync(path.join(__dirname,"../examples",key+".json"),JSON.stringify(r,null,2)+"\n");
  assert.deepEqual(solve(JSON.parse(JSON.stringify(r))),solve(r));
  out[key]=brief(r);
}
const broken=sample("localConflict"),b=solve(broken);
assert.equal(b.count,0);assert.equal(b.conflict.length,1);assert.equal(group(b,"P1s1"),undefined);
assert.equal(compareReading(broken,{P1:101,P2:29,P1s1:null,T1:131}).status,"conflict");
const mixed=sample("localReadings"),m=solve(mixed);
assert.equal(m.status,"uninterpreted");assert.equal(m.count,undefined);assert.deepEqual(m.witnesses,[]);
assert.equal(group(m,"P1").count,10);assert.deepEqual(group(m,"T1").witnesses,[{T1:130}]);
assert.equal(m.deferred.length,1);
const data={P1:100,P2:100,P1s1:null,T1:130};
assert.equal(compareReading(mixed,data).status,"partial");
assert.equal(compareReading(mixed,data).statements[1].matches,null);
assert.equal(compareReading(mixed,{...data,P1s1:30}).status,"conflict"); // P1s1 tens observation is 1.
assert.equal(compareReading(mixed,{...data,P1s1:12}).status,"conflict"); // Hypothesized sum differs.
assert.equal(solve(mixed).status,"uninterpreted");
const inherited=sample("localConflict");
inherited.cords.T1=encode(130);inherited.cords.P1[2]={kind:"lost"};inherited.cords.P2[2]={kind:"covered"};
assert.equal(group(solve(inherited),"P1").count,9);
inherited.cords.P1[2]={kind:"eight"};
assert.equal(group(solve(inherited),"P2").filtered.P2[0],29);
out.recoveredOutsideUnresolved=brief(inherited);
const joint=sample("whole");
joint.cords.P2=encode(100);joint.cords.P2[2]={kind:"lost"};
joint.cords.P1s1=encode(102);joint.cords.T1[1]=other();
joint.relations=[{total:"P2",parts:["P1"]},{total:"P2",parts:["P1s1"]}];
assert.equal(solve(joint).count,0);
assert.equal(solve(joint).conflict.length,2);
for(const rel of joint.relations)assert.equal(group(solve({...joint,relations:[rel]}),"P2").count,1);
out.jointKnownContradiction=brief(joint);
const both=sample("whole");
both.relations=[{total:"P1",parts:["P2"]},{total:"T1",parts:["P1s1"]}];
assert.equal(solve(both).groups.filter(g=>g.count===0).length,2);
both.cords.T1=encode(12);
assert.equal(group(solve(both),"T1").count,1);
assert.equal(solve(both).count,0);
const none=sample("whole");ids.forEach(id=>none.cords[id][0]=other());
assert.deepEqual(solve(none).groups,[]);assert.equal(solve(none).count,undefined);

let seed=671391;
function pick(n){seed=(Math.imul(1664525,seed)+1013904223)>>>0;return Math.floor(seed/2**32*n);}
const tallies={unique:0,multiple:0,conflict:0,uninterpreted:0,partialWithConflict:0,groups:0,multipleLocal:0};
for(let i=0;i<180;i++){
  const r=sample("whole");r.relations=[];
  for(const id of ids){
    r.cords[id]=encode(pick(25));
    if(pick(2))r.cords[id][2]={kind:"covered"};
    if(pick(4)===0)r.cords[id][pick(3)]=other();
  }
  const possible=[{total:"T1",parts:["P1","P2"]},{total:"T1",parts:["P2"]},
    {total:"P2",parts:["P1s1"]},{total:"P1",parts:["P1s1"]},{total:"P2",parts:["P1"]}];
  r.relations=possible.filter(()=>pick(2));
  const s=solve(r), vals=Object.fromEntries(ids.map(id=>[id,candidates(r.cords[id])]));
  const usable=r.relations.filter(eq=>[...eq.parts,eq.total].every(id=>vals[id].length));
  const blocks=ids.filter(id=>vals[id].length).map(id=>[id]);
  for(const eq of usable){
    const touched=blocks.filter(b=>[...eq.parts,eq.total].some(id=>b.includes(id)));
    const merged=touched.flat();
    for(const b of touched)blocks.splice(blocks.indexOf(b),1);
    blocks.push(merged);
  }
  assert.equal(s.groups.length,blocks.length);
  let product=1;
  for(const members of blocks){
    const g=group(s,members[0]);
    assert.deepEqual([...g.members].sort(),[...members].sort());
    const localRules=usable.filter(eq=>members.includes(eq.total));
    const tuples=members.reduce((prev,id)=>prev.flatMap(w=>vals[id].map(n=>({...w,[id]:n}))),[{}]);
    const solutions=tuples.filter(w=>localRules.every(eq=>eq.parts.reduce((v,id)=>v+w[id],0)===w[eq.total]));
    assert.equal(g.count,solutions.length);
    if(g.count)for(const id of members)assert.deepEqual(g.filtered[id],[...new Set(solutions.map(w=>w[id]))].sort((a,b)=>a-b));
    assert.equal(g.witnesses.length,Math.min(2,g.count));
    for(const witness of g.witnesses){
      assert.deepEqual(Object.keys(witness).sort(),[...members].sort());
      assert.ok(solutions.some(w=>members.every(id=>w[id]===witness[id])));
    }
    product*=g.count;tallies.groups++;if(g.count>1)tallies.multipleLocal++;
  }
  const unread=ids.some(id=>!vals[id].length);
  assert.equal(s.count,product===0?0:unread?undefined:product);
  assert.equal(s.deferred.length,r.relations.length-usable.length);
  tallies[s.status]++;
  if(unread&&s.count===0)tallies.partialWithConflict++;
}
out.differential={seed:671391,cases:180,...tallies};
console.log(JSON.stringify(out,null,2));
