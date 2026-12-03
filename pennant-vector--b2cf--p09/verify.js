const assert=require("node:assert/strict"),fs=require("node:fs");
const E=require("./engine"),T=require("./tracks");
const write=process.argv.includes("--write");
const certificates=[];
const record=(t,actions)=>({format:"pennant/1",course:t.id,actions});
const race=(t,actions)=>E.replay(T,record(t,actions)).frames;
for(const t of T){
  const route=E.solve(t);const frames=race(t,route.actions);
  assert.equal(frames.at(-1).state.status,"finished");
  assert.equal(frames.at(-1).state.turn,[6,6,14][T.indexOf(t)]);
  assert.equal(frames.flatMap(f=>f.gates).length,t.stages.length);
  let cert={course:t.id,turns:route.actions.length,layerStates:route.layers,actions:route.actions,
    splits:frames.flatMap(f=>f.gates.map(g=>[g.stage,f.state.turn,g.lock])),positions:frames.map(f=>[f.state.x,f.state.y])};
  certificates.push(cert);
  const sample=record(t,route.actions);
  if(write) fs.writeFileSync("demo/"+t.id+".json",JSON.stringify(sample,null,2)+"\n");
  assert.deepEqual(JSON.parse(fs.readFileSync("demo/"+t.id+".json")),sample);
  console.log(t.id,cert.turns,"turns, BFS layers:",route.layers.join(","));
}
const alternatives=T[1].stages[0].map(g=>{
  const t=structuredClone(T[1]);t.stages[0]=[g];const route=E.solve(t);
  const f=race(T[1],route.actions);
  assert.equal(f.flatMap(x=>x.gates)[0].lock,g.lock);
  assert.equal(f.at(-1).state.status,"finished");
  return {gate:g.lock,minimum:route.actions.length,actions:route.actions,layers:route.layers};
});
assert.deepEqual(alternatives.map(p=>p.minimum),[7,6]);
const hook=T[2],hcert=certificates[2],hf=race(hook,hcert.actions);
let brake=null;
for(let i=1;i<hf.length-1&&!brake;i++){
  const s=hf[i].state, best=hcert.actions[i];
  if(best[0]>=0||s.vx<1)continue;
  const dc=E.step(hook,s,[0,0]).state;
  const later=E.solve(hook,dc);
  if(later&&1+later.actions.length>hcert.turns-i)
    brake={atTurn:i,position:[s.x,s.y],velocity:[s.vx,s.vy],brake:best,brakeRemaining:hcert.turns-i,coastRemaining:1+later.actions.length,coastThen:later.actions};
}
assert.ok(brake);console.log("split alternatives:",alternatives.map(p=>p.gate+"="+p.minimum).join(", "),"brake:",JSON.stringify(brake));
const report={version:1,certificates,alternatives,brake};
if(write)fs.writeFileSync("evidence/optimal.json",JSON.stringify(report,null,2)+"\n");
assert.deepEqual(JSON.parse(fs.readFileSync("evidence/optimal.json")),report);
const v=(x,lock="")=>({axis:"x",at:x,lo:-2.5,hi:2.5,dir:1,lock});
const testTrack={start:[0,0],polygon:[[-.5,-2.5],[5.5,-2.5],[5.5,2.5],[-.5,2.5]],stages:[[v(2.5,"X")],[v(3.5,"Y")],[v(4.5)]]};
const s0=E.initial(testTrack);
const sprint=E.step(testTrack,{...s0,vx:8},[0,0]);
assert.deepEqual(sprint.gates.map(g=>g.stage),[1,2,3]);assert.equal(sprint.state.status,"finished");assert.equal(sprint.state.x,4.5);
const east=E.step(testTrack,{...s0,vx:4},[0,0]);
assert.equal(east.state.lock,"Y");assert.throws(()=>E.step(testTrack,east.state,[0,1]),/锁/);
const reverse=E.step(testTrack,{...s0,x:4,vx:-3},[0,0]);assert.equal(reverse.state.stage,0);
const noGate={...testTrack,stages:[[v(20)]]};
const crash=E.step(noGate,{...s0,vx:8},[0,0]);assert.equal(crash.state.x,5.5);assert.equal(crash.state.status,"crashed");
const corner=E.step(noGate,{...s0,x:3,vx:3,vy:3},[0,0]);assert.equal(corner.state.status,"crashed");assert.deepEqual([corner.state.x,corner.state.y],[5.5,2.5]);
const edge=E.lineEvent({x:0,y:0},[1,1],{axis:"x",at:.5,lo:.5,hi:2.5,dir:1},false);assert.equal(edge,null);
const release=E.step(testTrack,{...s0,lock:"X"},[0,1]);assert.equal(release.state.lock,"");
assert.throws(()=>race(T[0],[[1.1,0]]));assert.throws(()=>race(T[0],[null]));assert.throws(()=>race(T[0],[...certificates[0].actions,[0,0]]),/结束/);
console.log("Geometry, flags, ordered crossings, terminal state, record validation: passed.");
