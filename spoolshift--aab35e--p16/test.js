"use strict";
const E=require("./engine.js"), C=require("./console.js"), cases=require("./cases.js");
function check(test, message="assertion failed") {if(!test) throw new Error(message);}
function eq(a,b) {
  if(JSON.stringify(a)!==JSON.stringify(b)) throw new Error("expected "+JSON.stringify(b)+", got "+JSON.stringify(a));
}
function fails(fn) {let rejected=false;try{fn();}catch(err){rejected=true;}check(rejected,"operation should fail");}
const p={mount:2,unload:1,seek:1,read:1,aging:10}, tapes=["A","B","C"];
const job=(id,at,tape,pos,size,due)=>({id,at,tape,pos,size,due});
const scene=(jobs,params=p)=>({name:"fixture",tapes,params,jobs});
function script(s,commands) {for(const cmd of commands) E.apply(s,cmd);return s;}
const tests=[];
function test(name,fn) {fn();tests.push(name);console.log("PASS "+name);}

test("one tape / two files: first 3,6 and delivery 5,7",()=>{
  const s=E.start(scene([job("X",0,"A",1,2,50),job("Y",0,"A",4,1,50)]));
  script(s,["mount D1 A","wait","read D1 X","wait","wait","read D1 Y","wait","wait"]);
  eq(s.jobs.map(j=>[j.first,j.end]),[[3,5],[6,7]]);
  eq(s.spans.map(x=>[x.resource,x.op,x.start,x.end]),[["ARM","mount",0,2],["D1","mount",0,2],
    ["D1","seek",2,3],["D1","read",3,5],["D1","seek",5,6],["D1","read",6,7]]);
});
test("two tapes serialize the arm while both drives can read",()=>{
  const s=E.start(scene([job("X",0,"A",0,4,10),job("Y",0,"B",0,1,10)]));
  script(s,["mount D1 A"]);
  fails(()=>E.apply(s,"mount D2 A"));fails(()=>E.apply(s,"mount D2 B"));
  fails(()=>E.apply(s,"read D1 X"));
  script(s,["wait","mount D2 B","read D1 X","wait","read D2 Y","wait","wait"]);
  eq(s.jobs.map(j=>[j.first,j.end]),[[2,6],[4,5]]);
  eq(s.spans.filter(x=>x.resource==="ARM").map(x=>[x.start,x.end]),[[0,2],[2,4]]);
});
test("release → drive → row-ordered arrivals → miss at one tick; due is inclusive",()=>{
  const s=E.start(scene([job("X",0,"A",0,2,3),job("Y",0,"B",0,1,5),
    job("LateRow",4,"A",0,1,30),job("NextRow",4,"B",0,1,30)]));
  script(s,["mount D1 A","wait","read D1 X","mount D2 B","wait"]);
  eq(s.events.filter(e=>e.t===4).map(e=>[e.kind,e.detail]),[["mount-end","D2 B"],["complete","X on D1"],
    ["arrival","LateRow"],["arrival","NextRow"],["deadline-miss","X"]]);
  script(s,["read D2 Y","wait"]);
  eq([s.jobs[0].late,s.jobs[1].end,s.jobs[1].late],[4,5,null]);
});
test("one tape location throughout unloading; rejected action is atomic",()=>{
  const s=E.start(scene([job("X",0,"A",0,1,20),job("Y",0,"B",0,1,20)]));
  script(s,["mount D1 A","wait","unload D1"]);
  const before=JSON.stringify(s);
  for(const cmd of ["read D1 X","mount D2 A","mount D2 B","mount D1 B","unload D2"]) fails(()=>E.apply(s,cmd));
  eq(JSON.stringify(s),before);eq(s.drives[0].tape,"A");
  E.apply(s,"wait");eq(s.drives[0].tape,null);
});
test("hidden arrivals never change the exposed state or either policy",()=>{
  const common=[job("X",0,"A",0,1,12)];
  const a=E.start(scene([...common,job("FutureZ",2,"B",7,2,20)]));
  const b=E.start(scene([job("FutureY",9,"C",4,3,15),...common]));
  eq(E.view(a),E.view(b));
  for(const mode of ["fifo","batch"]) eq(E.policy(E.view(a),mode),E.policy(E.view(b),mode));
  fails(()=>E.apply(a,"mount D2 B"));check(!C.board(a).includes("FutureZ"));
});
test("aging gives the older singleton precedence over a newer group",()=>{
  const a=E.start(scene([job("Elder",0,"C",0,1,100),job("New1",9,"A",0,1,100),job("New2",9,"A",1,1,100)]));
  E.apply(a,"wait");eq(E.policy(E.view(a),"batch"),"mount D1 A");
  const v=E.view(a);v.t=10;eq(E.policy(v,"batch"),"mount D1 C");
});
test("two opposite trade-offs at the reader level",()=>{
  const play=(c,m)=>E.stats(E.run(E.start(cases[c]),m));
  const f=play("burst","fifo"), b=play("burst","batch");
  eq([f.mounts,b.mounts,f.missed,b.missed],[5,3,1,0]);
  eq([f.jobs.find(j=>j.id==="A2").end,b.jobs.find(j=>j.id==="A2").end],[23,9]);
  const u=play("urgent","fifo"),v=play("urgent","batch");
  eq([u.missed,v.missed,u.jobs[0].end,v.jobs[0].end],[0,1,5,16]);
});
test("first miss, blind rewind, one changed decision, reproducible comparison",()=>{
  const d=C.session(cases.hold);d.dispatch("auto fifo");eq(d.state.s.t,22);
  const original=E.run(E.start(cases.hold),"fifo");
  d.dispatch("rewind 14 fifo");eq(d.state.s.t,11);
  fails(()=>d.dispatch("unload D2"));fails(()=>d.dispatch("compare"));fails(()=>d.dispatch("step fifo"));
  d.dispatch("wait");d.dispatch("finish fifo");
  const changed=d.state.s,c=E.compare(original,changed);
  eq(c.index,14);eq([original.mounts,changed.mounts],[4,3]);
  eq(c.jobs.map(x=>[x.id,x.endDelta]),[["J1",0],["J2",0],["J3",1],["J4",0],["J5",-8],["J6",1]]);
  check(d.dispatch("compare").includes("原班 资源时间图 [11,"));
  const r=E.save(original);
  eq(E.save(E.fork(r,14,"wait","fifo")),E.save(changed));
  eq(E.replay(E.save(changed)),changed);
  const corrupt=E.save(original);corrupt.actions[0].t=1;fails(()=>E.replay(corrupt));
});
test("terminal numbers, one-step mode, CSV and configuration validation",()=>{
  const d=C.session(cases["night-shift"]);d.dispatch("1");eq(d.state.s.log[0].command,"mount D1 A");
  d.dispatch("step fifo");eq(d.state.s.log.length,2);
  const csv="id,at,tape,pos,size,due\r\nX,0,A,2,1,20";
  eq(E.parseCSV(csv,tapes,p).jobs[0].pos,2);
  for(const bad of ["x","id,at,tape,pos,size,due\nX,,A,2,1,3",csv+"\nX,1,A,0,2,9",
    "id,at,tape,pos,size,due\nX,1,A,5,0,5"]) fails(()=>E.parseCSV(bad,tapes,p));
  fails(()=>E.start({...cases.hold,params:{...p,mount:0}}));
});
test("80 seeded shifts × two policies: locks, chronology, deadlines and independent replay",()=>{
  let seed=45191;
  const next=n=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return Math.floor(seed/4294967296*n);};
  for(let sample=0;sample<80;sample++) {
    const jobs=Array.from({length:2+next(9)},(_,i)=>{
      const at=next(18);return job("R"+i,at,tapes[next(3)],next(8),1+next(4),at+next(24));
    });
    const c=scene(jobs,{...p,mount:1+next(5),aging:2+next(18)});
    for(const mode of ["fifo","batch"]) {
      const s=E.start(c);
      while(!E.view(s).done) {
        check(s.log.length<600,"failed to finish small shift");
        E.apply(s,E.policy(E.view(s),mode));
        const mounted=s.drives.map(d=>d.tape).filter(Boolean);
        eq(mounted.length,new Set(mounted).size);
        for(const d of s.drives) {
          if(d.phase==="mount" || d.phase==="unload") check(s.arm && s.arm.drive===d.id && !d.job);
          if(d.job) check(s.jobs.find(j=>j.id===d.job).tape===d.tape && ["read","seek"].includes(d.phase));
        }
      }
      for(const res of ["ARM","D1","D2"]) {
        const spans=s.spans.filter(x=>x.resource===res);
        for(let i=0;i<spans.length;i++)check(spans[i].start<spans[i].end &&
          (!i || spans[i-1].end<=spans[i].start),"overlap on "+res);
      }
      for(const j of s.jobs) {
        check(j.first>=j.at && j.end>=j.first);
        eq(j.end-j.first,j.size*c.params.read);eq(j.late,j.end>j.due?j.due+1:null);
      }
      eq(E.replay(E.save(s)),s);
    }
  }
});
test("wait is legal exactly when the public clock can advance, without future request details",()=>{
  const j=job("Reader",0,"A",0,1,0);
  const a=E.start(scene([j]));E.apply(a,"wait");
  eq(E.choices(E.view(a)),["mount D1 A","mount D2 A"]);
  fails(()=>E.apply(a,"wait"));
  const b=E.start(scene([j,job("Hidden",4,"C",1,1,5)]));E.apply(b,"wait");
  const c=E.start(scene([j,job("Surprise",8,"B",5,2,12)]));E.apply(c,"wait");
  eq(E.view(b),E.view(c));check(E.choices(E.view(b)).includes("wait"));
  for(const mode of ["fifo","batch"])eq(E.policy(E.view(a),mode),E.policy(E.view(b),mode));
  E.apply(b,"wait");eq(b.t,4);eq(E.view(b).jobs.at(-1).id,"Hidden");
});
test("portable experiment restores the pending constraint, live fork, finished fork and V1",()=>{
  const d=C.session(cases.hold);d.dispatch("auto fifo");d.dispatch("rewind 14 fifo");
  const round=desk=>C.session(null,JSON.parse(JSON.stringify(desk.save())));
  const pending=round(d);
  eq(pending.save(),d.save());eq(pending.state.s.t,11);
  check(pending.dispatch("status").includes("等待改判 #14"));
  check(!pending.options().includes("unload D2"));fails(()=>pending.dispatch("unload D2"));
  fails(()=>pending.dispatch("step batch"));fails(()=>pending.dispatch("compare"));
  pending.dispatch(String(pending.options().indexOf("wait")+1));
  const live=round(pending);eq(live.state.s.t,12);eq(live.save().branch.changed,"wait");
  fails(()=>live.dispatch("compare"));live.dispatch("finish fifo");
  const finished=round(live);eq(finished.dispatch("compare"),live.dispatch("compare"));
  eq(finished.save(),live.save());
  const old=C.session(null,E.save(finished.state.s));
  eq(old.state.s,finished.state.s);eq(old.save().branch,null);fails(()=>old.dispatch("compare"));
  eq(round(old).state.s,old.state.s);
});
test("corrupt experiment timestamps, fork identity, alternate command and missing baseline are rejected",()=>{
  const d=C.session(cases.hold);d.dispatch("auto fifo");d.dispatch("rewind 14 fifo");
  function reject(mutate) {const r=d.save();mutate(r);fails(()=>C.session(null,r));}
  reject(r=>r.actions[0].t++);reject(r=>r.branch.originalActions[0].t++);
  reject(r=>r.branch.t++);reject(r=>r.branch.original="unload D1");
  reject(r=>r.branch.index--);reject(r=>r.branch.changed="wait");reject(r=>r.branch.originalActions.pop());
  d.dispatch("wait");reject(r=>r.branch.changed=null);
  reject(r=>r.actions[r.branch.index].command=r.branch.original);
  d.dispatch("finish fifo");reject(r=>r.branch.index++);
  const f=d.save();delete f.branch;fails(()=>C.session(null,f));
});
console.log(tests.length+" checks passed");
