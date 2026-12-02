"use strict";
const byId = id => document.getElementById(id);
const portId = port => String(port + 1).padStart(2,"0");
const key = "portglass.bench.1";
let shelf = {level:0,pages:{}}, storageWorks = true;
try {
  const saved = JSON.parse(localStorage.getItem(key));
  if (saved && Number.isInteger(saved.level) && saved.level>=0 && saved.level<plates.length &&
      saved.pages && typeof saved.pages === "object") shelf = saved;
} catch { storageWorks = false; }
let state, last, hint, trace;
function save() {
  shelf.pages[shelf.level] = {ports:state.log.map(p=>p.port), draft:state.draft.join(""), solved:state.solved};
  try { localStorage.setItem(key, JSON.stringify(shelf)); storageWorks=true; } catch { storageWorks=false; }
  byId("save-info").textContent = storageWorks ? "Notes saved on this browser." : "Notes available in this session.";
}
function loadChamber(index) {
  shelf.level = index;
  state = Optics.start(plates[index]);
  const page = shelf.pages[index];
  if (page) {
    try {
      for (const p of page.ports) Optics.probe(state,p);
      if (typeof page.draft === "string" && page.draft.length===state.draft.length && /^[?\/\\]+$/.test(page.draft))
        state.draft = [...page.draft];
      if (page.solved) Optics.guess(state,state.draft.join(""));
    } catch { state = Optics.start(plates[index]); }
  }
  trace = null;
  last = state.log.at(-1);
  hint = null;
  byId("feedback").textContent="";
  byId("advice").hidden=true;
  byId("level").value=String(index);
  render(); save();
}
function positioned(element,col,row) {
  element.style.gridColumn=String(col+1);
  element.style.gridRow=String(row+1);
  byId("board").append(element);
}
function board() {
  const {g} = state.model;
  const board = byId("board");
  // Keep the height of a single chamber cell similar across the four plates.
  board.style.setProperty("--cols",g.w);
  board.style.setProperty("--rows",g.h);
  board.style.setProperty("--width",g.w*84+76+"px");
  board.style.setProperty("--ratio",(g.w*84+76)+"/"+(g.h*84+76));
  board.replaceChildren();
  for (const [x,y] of [[0,0],[0,g.h+1],[g.w+1,0],[g.w+1,g.h+1]]) {
    const mark=document.createElement("span");
    mark.className="cornermark"; mark.textContent="⊕"; mark.setAttribute("aria-hidden","true");
    positioned(mark,x,y);
  }
  const observed = new Set(state.log.flatMap(p=>[p.port,p.exit]));
  g.ports.forEach(([x,y,d],port)=>{
    const btn=document.createElement("button");
    btn.className="port";
    btn.classList.toggle("known",observed.has(port));
    btn.classList.toggle("flash",!!last && (last.port===port || last.exit===port));
    btn.classList.toggle("suggest",hint?.port===port);
    btn.id="p"+port;
    btn.setAttribute("aria-label","Probe port "+portId(port)+(observed.has(port)?", recorded":""));
    const label=document.createElement("span"); label.textContent=portId(port); btn.append(label);
    btn.onclick=()=>{
      trace=null;
      last=Optics.probe(state,port); hint=null; byId("advice").hidden=true;
      byId("feedback").textContent=last.repeated ? "This pair is already in the log. Its reverse gives the same evidence." : "";
      render(); save(); byId("p"+port).focus({preventScroll:true});
    };
    positioned(btn,x+1+[0,-1,0,1][d],y+1+[1,0,-1,0][d]);
  });
  g.rows.forEach((row,y)=>[...row].forEach((ch,x)=>{
    const cell=document.createElement("div");
    cell.className="cell"+(y===0?" top":"")+(x===0?" first":"");
    if (ch==="?") {
      const i=g.sockets.indexOf(y*g.w+x), letter=String.fromCharCode(65+i), value=state.draft[i];
      const button=document.createElement("button"); button.id="s"+i;
      button.className="socket "+(value==="/"?"slash":value==="\\"?"back":"");
      button.setAttribute("aria-label","Socket "+letter+", "+(value==="?"?"unset":value==="/"?"slash":"backslash"));
      button.disabled=state.solved;
      const id=document.createElement("span");id.className="letter";id.textContent=letter;button.append(id);
      if (value==="?") { const q=document.createElement("span");q.className="q";q.textContent="?";button.append(q); }
      button.onclick=()=>{
        trace=null;
        state.draft[i]=({"?":"/","/":"\\","\\":"?"})[value];
        byId("feedback").textContent="";render();save();byId("s"+i).focus({preventScroll:true});
      };
      cell.append(button);
    } else if (ch===".") { cell.classList.add("emptycell"); }
    else {
      const mirror=document.createElement("span");mirror.className="fixedmirror"+(ch==="\\"?" back":"");
      mirror.setAttribute("role","img");mirror.setAttribute("aria-label","Fixed "+(ch==="/"?"slash":"backslash")+" mirror, row "+(y+1)+", column "+(x+1));cell.append(mirror);
    }
    if (trace) {
      const steps=trace.steps.filter(step=>step.x===x && step.y===y);
      if (steps.length) {
        const ns="http://www.w3.org/2000/svg", tips=["50,0","100,50","50,100","0,50"];
        const overlay=document.createElementNS(ns,"svg");
        overlay.setAttribute("viewBox","0 0 100 100");
        overlay.setAttribute("preserveAspectRatio","none");
        overlay.setAttribute("aria-hidden","true");
        overlay.classList.add("ray");
        for (const step of steps) {
          const path=document.createElementNS(ns,"polyline");
          path.setAttribute("points",[tips[(step.incoming+2)%4],"50,50",tips[step.outgoing]].join(" "));
          overlay.append(path);
        }
        cell.append(overlay);
      }
    }
    positioned(cell,x+1,y+1);
  }));
}
function render() {
  const id=shelf.level, {model,survivors,log}=state;
  const n=survivors.length, behaviors=Optics.behaviorCount(survivors);
  byId("folio").textContent=id===3?"BONUS CHAMBER  /  EQUIVALENCE":"CAMPAIGN  /  CHAMBER "+portId(id)+" OF 03";
  byId("name").textContent=model.name;
  byId("size").textContent=model.g.w+" × "+model.g.h+"  /  "+model.g.ports.length+" PORTS";
  byId("reading").textContent=last ? "Port "+portId(last.port)+" returned at "+portId(last.exit) : "Ready to probe";
  byId("count").textContent=String(n).padStart(2,"0");
  byId("total").textContent="of "+model.candidates.length;
  byId("meter").style.width=100*n/model.candidates.length+"%";
  byId("insight").textContent=state.solved ? (n>1?"Equivalent solution accepted. Every surviving layout has the same exits.":"Layout confirmed. Your mirrors account for every port.") :
    n===1?"One layout fits the evidence. Set the mirrors and test your deduction." :
    behaviors===1?"Optical ambiguity. All "+n+" remaining layouts give identical exits. Any matching layout solves this chamber." :
    log.length ? "Each recorded pair rules out layouts with different exits." : "Fire your first probe to begin ruling out mirror layouts.";
  byId("hint").disabled=behaviors===1;
  byId("submit").textContent=state.solved?(id===3?"Back to first chamber →":"Next chamber →"):"Test layout →";
  byId("drafthelp").textContent=state.solved?"Chamber solved.":state.draft.filter(v=>v!=="?").length+" of "+state.draft.length+" set · Tap a socket to turn it.";
  byId("pairs").textContent=log.length+(log.length===1?" PAIR":" PAIRS");
  const entries=byId("logs");entries.replaceChildren();
  if (!log.length) {
    const blank=document.createElement("div");blank.className="empty";blank.textContent="Incoming and returning ports will appear here.";entries.append(blank);
  }
  [...log].reverse().forEach((p,i)=>{
    const line=document.createElement("div");line.className="logline";
    const ordinal=document.createElement("span");ordinal.textContent=String(log.length-i).padStart(2,"0");
    const pair=document.createElement("b");pair.append(portId(p.port)+" ");
    const arrow=document.createElement("em");arrow.textContent="↔";pair.append(arrow," "+portId(p.exit));
    const count=document.createElement("small");count.textContent=p.count+" left";
    const test=document.createElement("button");
    test.className="trace-btn";test.textContent="Trace";
    test.setAttribute("aria-label","Trace your layout from port "+portId(p.port));
    test.disabled=state.draft.includes("?");
    test.onclick=()=>{
      trace=Optics.hypothesis(model.g,state.draft.join(""),p.port);
      board();
      const steps=trace.steps.map(s=>"("+[s.y+1,s.x+1].join(",")+")").join(" → ");
      byId("feedback").textContent="Your layout: "+portId(p.port)+" → "+portId(trace.exit)+
        ". Recorded exit: "+portId(p.exit)+". Cells (row,column): "+steps+".";
    };
    line.append(ordinal,pair,count,test);entries.append(line);
  });
  board();
}
plates.forEach((p,i)=>{const opt=document.createElement("option");opt.value=i;opt.textContent=(i===3?"Bonus":portId(i))+" · "+p.name;byId("level").append(opt);});
byId("level").onchange=e=>loadChamber(Number(e.target.value));
byId("help").onclick=()=>byId("rules").showModal();
byId("reset").onclick=()=>byId("reset-dialog").showModal();
byId("reset-dialog").onclose=e=>{if(e.target.returnValue==="restart"){delete shelf.pages[shelf.level];loadChamber(shelf.level);} e.target.returnValue="";};
byId("hint").onclick=()=>{
  hint=Optics.rankings(state.survivors)[0];
  if (!hint) return;
  byId("advice").textContent="Try port "+portId(hint.port)+". Its "+hint.buckets.length+" possible exits leave at most "+hint.worst+" "+(hint.worst===1?"layout.":"layouts.");
  byId("advice").hidden=false;board();
};
byId("submit").onclick=()=>{
  if(state.solved){loadChamber((shelf.level+1)%plates.length);window.scrollTo(0,0);return;}
  let message;
  try {
    const r=Optics.guess(state,state.draft.join(""));
    switch(r.kind) {
      case "conflict":message="Your layout sends port "+portId(r.port)+" to "+portId(r.predicted)+". The recorded exit is "+portId(r.exit)+".";break;
      case "open":message="This layout fits your log. Take another probe to distinguish the remaining exit patterns.";break;
      case "ambiguous":message="Several layouts give the same exits. An exact answer cannot be proved.";break;
      case "equivalent":message="Equivalent layout accepted. You have accounted for every boundary response.";break;
      case "exact":message="Layout confirmed. Every hidden mirror is determined by your observations.";break;
    }
  } catch(error){message=error.message;}
  render();save();byId("feedback").textContent=message;
  if (window.matchMedia("(max-width:760px)").matches) byId("feedback").scrollIntoView({block:"nearest"});
};
loadChamber(shelf.level);
