"use strict";
const E=Exchange, $=id=>document.getElementById(id);
const key="briarwick.cord-exchange.v1";
let shift=0, sessions=E.shifts.map(()=>[]), state, selected=null, feedback="", review=null, restoring=false, saved=true;
try {
  const raw=localStorage.getItem(key);
  if(raw) {
    const data=JSON.parse(raw);
    if(data.v!==1 || !Number.isInteger(data.shift) || !E.shifts[data.shift] || !Array.isArray(data.sessions)||![2,3].includes(data.sessions.length)) throw Error();
    data.sessions.forEach((actions,i)=>E.replay(i,actions));
    sessions=E.shifts.map((_,i)=>data.sessions[i]||[]); shift=data.shift;
  }
} catch {restoring=true;}
state=E.replay(shift,sessions[shift]);
function persist() {
  try { localStorage.setItem(key,JSON.stringify({v:1,shift,sessions}));saved=true; }
  catch {saved=false;}
}
const station=p=>E.stations[p][1], num=n=>String(n).padStart(2,"0");
const pair=c=>c.circuit===0?"A":"B";
const live = c=>c && c.circuit!==null;
const status={calling:"Calling",heard:"On hold",patched:"Patched",ringing:"Ringing",talking:"Talking",oneDown:"One end down",clear:"Clear cord"};
const callbackCount = n=>n+" callback"+(n===1?"":"s");
function focusCall(s) {
  const c=s.calls.find(c=>live(c)&&c.id===selected);
  return c || s.calls.find(c=>c.stage==="heard"||c.stage==="patched") || s.calls.find(c=>c.stage==="clear") || s.calls.find(live);
}
function suggestions(s) {
  const c=focusCall(s), opening=s.calls.find(c=>c.stage==="calling");
  if (E.finished(s)) return ["Shift report", "Shift complete", s.calls.filter(c=>c.stage==="done").length+" of "+s.calls.length+" served · "+callbackCount(s.calls.reduce((n,c)=>n+c.retries,0))+". "+(s.shift===2?"Compare your decisions with a 22-beat dispatch.":"Review the exchange beat by beat."),"Review shift","history"];
  if (c) {
    const tag="Pair "+pair(c)+" · "+station(c.from);
    switch(c.stage) {
      case "heard": return [tag,"“"+station(c.to)+", please.”", E.lock(s,c.to)?"The requested line is busy. Work another cord or wait for it to clear.":"Tap jack "+E.stations[c.to][0]+" to patch this caller to "+station(c.to)+".","Wait one beat","wait"];
      case "patched": return [tag,"Ring "+station(c.to)+".","Both plugs are in place. Send the ringing signal to the requested subscriber.","Ring subscriber","ring",c.id];
      case "clear": return [tag,"Clear the cord.", "Both parties have hung up. Pull the plugs to free both jacks and serve another caller.","Clear pair "+pair(c),"clear",c.id];
    }
  }
  if(opening && E.freePair(s)!==undefined)
    return ["Incoming call",station(opening.from)+" is calling.","Tap the lit jack to answer and hear the requested subscriber.","Wait one beat","wait"];
  if(c) return ["Pair "+pair(c)+" · "+station(c.from),{ringing:"Subscriber ringing.",talking:"Call in progress.",oneDown:"One party hung up."}[c.stage],
    c.stage==="oneDown"?"Keep both plugs in until the other party hangs up.":"The pair is occupied. Attend another call or advance a beat.","Wait one beat","wait"];
  return ["Stand by","The board is quiet.","Advance a beat to bring the next caller to the desk.","Wait one beat","wait"];
}
function act(a) {
  if(review!==null) return;
  const result=E.move(state,a);
  feedback=result.error||"";
  if(!result.error) {
    state=result.state;sessions[shift]=state.actions;
    if(a.type==="answer" || a.type==="patch") selected=a.call;
    else if(a.type==="clear") selected=null;
    persist();
  }
  render(); $("announce").textContent=feedback||suggestions(state).slice(1,3).join(" ");
}
function portClick(p) {
  const c=E.lock(state,p), active=focusCall(state);
  if(c?.stage==="calling" && E.freePair(state)!==undefined) return act({type:"answer",call:c.id});
  if(active?.stage==="heard"&&p===active.to) return act({type:"patch",call:active.id,port:p});
  if(c?.stage==="calling") return act({type:"answer",call:c.id});
  if(live(c)) {selected=c.id;feedback="";render();return;}
  if(active?.stage==="heard") return act({type:"patch",call:active.id,port:p});
  feedback="No incoming call at "+station(p)+". Choose a lit calling jack.";
  render();$("announce").textContent=feedback;
}
const jacks=E.stations.map(([id,name],p)=>{
  const b=document.createElement("button");b.className="jack";b.dataset.port=p;
  b.innerHTML='<span class="port-label"><i class="lamp"></i>'+id+'</span><span class="socket"></span><span class="jack-name">'+name+'</span><span class="jack-state"></span>';
  b.onclick=()=>portClick(p);$("jacks").append(b);return b;
});
const colors=["#d57a4d","#8eb7c9"];
const cords=colors.map((color,i)=>{
  const b=document.createElement("button");b.className="cord";b.dataset.pair=i;
  b.style.setProperty("--c",color);
  b.innerHTML='<i class="plug"></i><i class="plug"></i><span><strong>PAIR '+(i?"B":"A")+'</strong><small>Available</small></span>';
  b.onclick=()=>{
    const c=state.calls.find(c=>c.circuit===i);if(c){selected=c.id;feedback="";}
    else feedback="Pair "+(i?"B":"A")+" is ready. Tap a calling jack to answer.";
    render();$("announce").textContent=feedback||suggestions(state)[1];
  };$("cords").append(b);return b;
});
function wireDisplay(){
  const plate=$("wires").getBoundingClientRect();if(!plate.width)return;
  const loc=el=>{const r=el.getBoundingClientRect();return [r.left-plate.left+r.width/2,r.top-plate.top+r.height/2];};
  const array=[];
  for(let i=0;i<2;i++) {
    const c=state.calls.find(c=>c.circuit===i);
    Array.from(cords[i].querySelectorAll(".plug")).forEach((plug,k)=>{
      const docks=loc(plug),target=c&&(k===0||c.stage!=="heard")?loc(jacks[k===0?c.from:c.to].querySelector(".socket")):null;
      plug.classList.toggle("in-use",!!target);
      if(!target) return;
      const [x,y]=target, [x2,y2]=docks;
      const bend=(k?1:-1)*Math.min(24,plate.width*.05);
      // Keep the cord's slack inside the cabinet and terminate at its own ferrule.
      const path='M'+x+' '+y+' C'+(x+bend)+' '+(y+32)+' '+(x2+bend)+' '+(y2+30)+' '+x2+' '+y2;
      array.push('<path d="'+path+'" fill="none" stroke="#122d23" stroke-width="8"/><path d="'+path+'" fill="none" stroke="'+colors[i]+'" stroke-width="5.5"/>');
      array.push('<circle cx="'+x+'" cy="'+y+'" r="8" fill="'+colors[i]+'" stroke="#eadcb3" stroke-width="2"/>');
    });
  }
  $("wires").innerHTML=array.join("");
}
function render() {
  const active=focusCall(state), s=suggestions(state);
  $("shift").value=shift;$("slipno").textContent="SHIFT 0"+(shift+1);
  $("beat").textContent=num(state.beat);$("score").textContent=state.calls.filter(c=>c.stage==="done").length+"/"+state.calls.length;
  $("misses").textContent=state.calls.filter(c=>c.stage==="missed").length;
  $("context").textContent=s[0];$("cue").textContent=s[1];
  $("detail").textContent=feedback||s[2];$("detail").classList.toggle("error",!!feedback);
  $("primary").textContent=s[3];$("primary").onclick=()=>s[4]==="history"?showReview():act({type:s[4],...(s[5]!==undefined?{call:s[5]}:{})});
  jacks.forEach((b,p)=>{
    const c=E.lock(state,p), label=c?status[c.stage]:"Idle";
    const deadline=c && c.due!==null ? " · "+(c.due-state.beat)+"b" : "";
    b.className="jack "+(c?["calling","clear"].includes(c.stage)?c.stage:"engaged":"");
    b.querySelector(".jack-state").textContent=label+deadline;
    b.setAttribute("aria-label","Jack "+E.stations[p][0]+", "+station(p)+", "+label+(deadline?", "+(c.due-state.beat)+" beats left":""));
  });
  cords.forEach((b,i)=>{
    const c=state.calls.find(c=>c.circuit===i);
    b.querySelector("small").textContent=c?status[c.stage]:"Available";
    b.setAttribute("aria-pressed",String(!!c&&c===active));
  });
  $("log").replaceChildren(...state.events.slice(-3).reverse().map(([t,m])=>{const li=document.createElement("li"),time=document.createElement("time");time.textContent=num(t);li.append(time,m);return li;}));
  $("saved").textContent=restoring?"Unreadable save · fresh desk opened":saved?"Progress saved on this device":"Storage unavailable · playing in memory";
  $("challengeBrief").hidden=shift!==2;
  $("defer").hidden=!["ring","clear"].includes(s[4]);$("defer").onclick=()=>act({type:"wait"});
  $("boardline").textContent=feedback || s[1];
  $("compactAction").textContent=s[3];
  $("compactAction").onclick=$("primary").onclick;
  requestAnimationFrame(wireDisplay);
}
const boardcue=document.createElement("div");boardcue.id="boardcue";boardcue.innerHTML='<span id="boardline"></span><button type="button" id="compactAction"></button>';document.querySelector(".plate-head").after(boardcue);
function modal(title,content) {
  $("modalTitle").textContent=title;$("modalBody").replaceChildren();
  $("modalBody").innerHTML=content;
  if(!$("dialog").open)$("dialog").showModal();
}
function describeAction(past) {
  const action=past.actions.at(-1);
  if(!action)return "Shift begins.";
  if(action.type==="wait")return "Wait one beat.";
  const c=past.calls[action.call];
  const verbs={answer:"Answer",patch:"Patch",ring:"Ring",clear:"Clear"};
  return verbs[action.type]+" "+station(action.type==="ring"?c.to:c.from)+(action.type==="patch"?" → "+station(c.to):"")+".";
}
function showReview() {
  review=state.actions.length;
  modal("Shift playback",'<p id="playStatus"></p><label class="micro" for="scrub">Recorded beat</label><div class="replay-controls"><button id="prev" aria-label="Previous beat">←</button><input id="scrub" type="range" min="0"><button id="next" aria-label="Next beat">→</button></div><p id="playAction"></p><div id="playPairs"></div>');
  const compare=shift===2 && E.finished(state);
  const lastBeat=compare?Math.max(state.actions.length,closingBellBenchmark.length):state.actions.length;
  $("scrub").max=lastBeat;
  if(compare){
    const box=document.createElement("section");box.className="benchmark";
    box.innerHTML='<h3>Dispatch comparison</h3><p id="benchTotals"></p><p id="benchAction"></p><p id="benchResult"></p>';
    $("modalBody").append(box);
    const callbacks=state.calls.reduce((n,c)=>n+c.retries,0);
    $("benchTotals").textContent="Your shift: "+state.beat+" beats, "+callbackCount(callbacks)+". Reference: 4 served in 22 beats, 0 callbacks.";
    const first=state.events.find(([,m])=>m.includes("One callback"));
    $("benchResult").textContent=first?"First timeout at beat "+first[0]+". "+first[1]:"Your callers all reached a ring before their first deadline.";
  }
  function frame(at) {
    review=Math.max(0,Math.min(lastBeat,at));$("scrub").value=review;
    const past=E.replay(shift,state.actions.slice(0,review));
    $("playStatus").textContent="Beat "+num(review)+" of "+num(lastBeat)+" · "+past.calls.filter(c=>c.stage==="done").length+" served · "+past.calls.filter(c=>c.stage==="missed").length+" missed";
    $("playAction").textContent="Your desk · "+describeAction(past);
    if(compare){
      const reference=E.replay(shift,closingBellBenchmark.slice(0,review));
      $("benchAction").textContent="Reference at beat "+num(review)+" · "+(review>closingBellBenchmark.length?"Shift complete.":describeAction(reference));
    }
    $("playPairs").replaceChildren(...[0,1].map(i=>{const p=document.createElement("p"),c=past.calls.find(c=>c.circuit===i);p.textContent="Pair "+(i?"B":"A")+" · "+(c?station(c.from)+" → "+station(c.to)+" · "+status[c.stage]:"Available");return p;}));
    $("prev").disabled=review===0;$("next").disabled=review===lastBeat;
  }
  $("prev").onclick=()=>frame(review-1);$("next").onclick=()=>frame(review+1);$("scrub").oninput=()=>frame(Number($("scrub").value));
  frame(review);
}
$("help").onclick=()=>modal("Operator's guide",'<ol class="guide"><li><b>Answer.</b> Tap a calling jack. A free pair is assigned and the caller names the subscriber.</li><li><b>Patch and ring.</b> Tap the requested jack, then ring from the operator’s slip. Tap an occupied pair to inspect its call.</li><li><b>Supervise.</b> Both jacks stay occupied through ringing and talking. Wait or handle the other pair.</li><li><b>Clear.</b> After both parties hang up, clear the pair. Each successful action advances one beat. Invalid actions cost no time.</li></ol><p>A caller whose patience expires tries again once, three beats later. A second timeout counts as missed. Shift playback lets you inspect every recorded beat. Use Tab and Enter or tap the controls.</p>');
$("history").onclick=showReview;
$("restart").onclick=()=>{
  modal("Restart this shift?",'<p>The current shift and its action record will start over. Your other shift is saved separately.</p><button id="confirm" class="primary">Restart '+E.shifts[shift].name+'</button>');
  $("confirm").onclick=()=>{state=E.start(shift);sessions[shift]=[];selected=null;feedback="";restoring=false;persist();render();$("dialog").close();};
};
$("close").onclick=()=>$("dialog").close();$("dialog").onclose=()=>{review=null;};
$("shift").onchange=()=>{shift=Number($("shift").value);state=E.replay(shift,sessions[shift]);selected=null;feedback="";restoring=false;persist();render();};
new ResizeObserver(wireDisplay).observe(document.querySelector(".plate"));render();
