"use strict";
function assess(P,R,E,C,cases) {
  const out={};
  function demand(ok,why){if(!ok)throw Error(why);}
  const routes={};
  for(const mode of ["safe","high"]){
    routes[mode]=R[mode].map((route,n)=>{
      let state=P.start(n);
      for(const action of route){const old=state,chosen=P.step(old,action);demand(chosen.ok,"record won't replay");
        state=chosen.state;demand(state.beat===old.beat+1,"beat must advance once");
        const held=state.plates.filter(x=>x.where==="hand");demand(held.length===Number(state.held!==null),"plate-hand count");
        demand(!held.length||held[0].id===state.held,"plate identity");}
      const end=P.curtain(state);demand(end.served===P.acts[n].orders.length&&end.broken===0,"record failed");return end.score;
    });
  }
  let frontier=[P.play(0,"FFRRTWWW")],only=new Set();
  for(let beat=9;beat<=24;beat++){const next=new Map();for(const old of frontier){for(const a of P.actions){let tried=P.step(old,a);if(!tried.ok)continue;
    only.add(a);const t=tried.state;next.set(JSON.stringify([t.pos,t.held,t.plates]),t);}}
    frontier=[...next.values()];}
  out.P14={routes,missedStart:"FFRRTWWW",legalAfter:[...only].sort(),finalPlatesDelivered:[...new Set(frontier.map(t=>P.curtain(t).served))],finalStates:frontier.length,act2Lost:P.play(1,"WWWWW").plates[2].where};
  let seed=814016;function rnd(n){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%n;}
  let runs=0,jobsChecked=0,traces=0,replays=0;
  for(let sample=0;sample<120;sample++) {
    const tapes=["A","B","C","D"].slice(0,3+rnd(2)), jobs=[];
    const count=1+rnd(12);
    for(let j=0;j<count;j++){const at=rnd(12);jobs.push({id:"J"+j,at,tape:tapes[rnd(tapes.length)],pos:rnd(13),size:1+rnd(5),due:at+rnd(32)});}
    const scene={name:"audit-"+sample,tapes,jobs,params:{mount:1+rnd(3),unload:1+rnd(2),read:1+rnd(3),seek:1+rnd(3),aging:1+rnd(12)}};
    for(const mode of ["fifo","batch"]) {
      const st=E.run(E.start(scene),mode);runs++;demand(E.view(st).done,"unfinished");
      for(const resource of ["ARM","D1","D2"]) {
        const spans=st.spans.filter(x=>x.resource===resource);let last=0;
        for(const sp of spans){demand(last<=sp.start&&sp.start<sp.end&&sp.end<=st.t,"resource collision");last=sp.end;}
        if(resource==="ARM")for(const x of spans){const[tape,drive]=x.item.split("/");
          demand(st.spans.some(y=>y.resource===drive&&y.op===x.op&&y.start===x.start&&y.end===x.end&&y.item===tape),"arm and drive scopes");}
      }
      const replay=E.replay(E.save(st));demand(JSON.stringify(replay.events)===JSON.stringify(st.events),"replay changed events");replays++;
      for(const q of scene.jobs){const j=E.stats(st).jobs.find(x=>x.id===q.id),s=st.spans.filter(x=>x.op==="read"&&x.item===q.id);
        demand(s.length===1&&s[0].end-s[0].start===q.size*scene.params.read,"read work");
        demand(j.first===s[0].start&&j.end===s[0].end&&j.first>=q.at&&j.miss===(j.end>q.due?q.due+1:null),"job metrics");jobsChecked++;}
      traces+=st.spans.length;
    }
  }
  const single={name:"late",tapes:["A","B","C"],params:{mount:1,unload:1,read:1,seek:1,aging:2},jobs:[{id:"Reader",tape:"A",at:0,pos:0,size:1,due:0}]};
  let v=C.session(single);v.dispatch("wait");const offered=E.choices(E.view(v.state.s));let reply;try{reply=v.dispatch("wait").split("\n")[0];}catch(err){reply=err.message;}
  let x=C.session(cases.hold);x.dispatch("auto fifo");x.dispatch("rewind 14 fifo");let before;try{x.dispatch("unload D2");before="accepted";}catch(err){before=err.message;}
  const recovery=C.session(null,E.save(x.state.s));let after;try{recovery.dispatch("unload D2");after="accepted";}catch(err){after=err.message;}
  x.dispatch("wait");x.dispatch("finish fifo");const results=x.dispatch("compare").split("\n").slice(0,3);
  let reopened;try{reopened=C.session(null,E.save(x.state.s)).dispatch("compare");}catch(err){reopened=err.message;}
  out.P16={runs,jobsChecked,traces,replays,singleWait:{offered,reply,time:v.state.s.t},forkAt14:{before,after,results,reopened}};return out;
}

const path = require("node:path");
const root = path.resolve(process.argv[2] || ".");
const get = (folder, file) => require(path.join(root, folder, file));
const p14="wobblewaiter--aab35e--p14", p16="spoolshift--aab35e--p16";
const result=assess(get(p14,"engine.js"),get(p14,"routes.js"),get(p16,"engine.js"),get(p16,"console.js"),get(p16,"cases.js"));
console.log(JSON.stringify(result,null,2));
