(() => {
  "use strict";
  const E = Counterseal;
  const $ = id => document.getElementById(id);
  const storageKey = "counterseal.workshop.v1";
  const fresh = () => ({level:0, runs:E.plates.map(()=>[]), best:E.plates.map(()=>null)});
  let data = fresh(), durable = true, notice = "", replay = null;
  const unlocked = () => {
    const unfinished = data.best.findIndex(run => run === null);
    return unfinished < 0 ? E.plates.length-1 : unfinished;
  };
  try {
    const raw = localStorage.getItem(storageKey);
    if (raw) {
      const old = JSON.parse(raw);
      for (let i=0;i<E.plates.length;i++) {
        if (E.validMoves(i,old.runs?.[i])) data.runs[i]=old.runs[i];
        if (i<=unlocked() && E.validMoves(i,old.best?.[i],true)) data.best[i]=old.best[i];
      }
      if (Number.isInteger(old.level)) data.level=Math.max(0,Math.min(unlocked(),old.level));
    }
  } catch {notice = "The saved ledger could not be read. A fresh press is ready.";}
  function persist() {
    try {localStorage.setItem(storageKey,JSON.stringify(data));durable=true;}
    catch {durable=false;}
    $("saved").textContent=durable ? "Ledger saved on this device" : "Session only · storage unavailable";
  }
  const number = i => String(i+1).padStart(2,"0");
  const describe = action => typeof action==="number" ? "Ink row "+(action+1) : ({L:"Turn left",R:"Turn right",X:"Swap top"})[action];
  const title = text => {const h=document.createElement("h2");h.textContent=text;return h;};
  const para = text => {const p=document.createElement("p");p.textContent=text;return p;};
  function button(label,fn,cls="action") {
    const b=document.createElement("button");b.className=cls;b.textContent=label;b.addEventListener("click",fn);return b;
  }
  const plate = () => E.plates[data.level];
  const run = () => data.runs[data.level];
  const state = () => E.trace(plate(),run()).at(-1);
  function changeLevel(i) {
    if (i>unlocked()) return;
    $("modal").close();data.level=i;notice="";persist();render();
    window.scrollTo({top:0,behavior:"instant"});
  }
  function apply(move) {
    const i=data.level, p=plate(), moves=run(), s=state();
    if (moves.length>=E.budget(i) || !E.step(p,s,move)) return;
    moves.push(move);notice="";
    if (E.complete(p,state()) && (!data.best[i] || moves.length<data.best[i].length)) data.best[i]=[...moves];
    persist();render();
  }
  function undo() {if(run().length){run().pop();notice="";persist();render();}}
  function openModal(content) {
    const dlg=$("modal");$("dialogBody").replaceChildren(...content);
    if (!dlg.open) dlg.showModal();
    dlg.scrollTop=0;
  }
  function showLedger() {
    const best=data.best.filter(Boolean);
    const nodes=[title("Plate ledger"),para(best.length+" of "+E.plates.length+" commissions printed.")];
    E.plates.forEach((p,i)=>{
      const b=button(number(i)+"  "+p.title,()=>changeLevel(i),"ledger-row");
      const status=document.createElement("span");status.textContent=data.best[i] ?
        data.best[i].length+" steps"+(data.best[i].length===E.routes[i].length?" · perfect":"") :
        i<=unlocked() ? (data.runs[i].length ? "Resume" : "Open") : "Locked";
      b.disabled=i>unlocked();b.append(status);nodes.push(b);
    });
    if(best.length===E.plates.length)nodes.push(button("Edition certificate",showEnding));
    openModal(nodes);
  }
  function showEnding() {
    const total=data.best.reduce((n,path)=>n+(path?.length || 0),0);
    const par=E.routes.reduce((n,path)=>n+path.length,0);
    const perfect=data.best.filter((path,i)=>path?.length===E.routes[i].length).length;
    openModal([title("Edition complete."),para("All eight plates bear your workshop mark. The final proof is ready for binding."),
      para("Best combined run: "+total+" steps. Workshop optimum: "+par+". "+perfect+" of 8 perfect plates."),
      button("Open plate ledger",showLedger)]);
  }
  function replayFrame() {
    const {i,index,path,kind}=replay;
    const states=E.trace(E.plates[i],path);
    const canvas=document.createElement("canvas");canvas.className="replay-plate";
    const previous=button("← Back",()=>{replay.index--;replayFrame();},"action secondary");previous.disabled=index===0;
    const next=button("Next step →",()=>{replay.index++;replayFrame();});next.disabled=index===path.length;
    const controls=document.createElement("div");controls.className="button-row";controls.append(previous,next);
    const label=para(index===0?"Starting position":describe(path[index-1])+" · "+index+" / "+path.length);label.className="replay-caption";
    const printed=E.plates[i].orders.map((_,j)=>states[index].mask & (1<<j)?j+1:null).filter(Boolean);
    openModal([title(kind+" replay"),para(E.plates[i].title+" · "+path.length+" steps"),canvas,label,
      para("Printed rows: "+(printed.join(", ") || "none")),controls]);
    Engraving.wheel(canvas,states[index]);
    if(index>0)(next.disabled?previous:next).focus();
  }
  function showReplay(kind) {
    replay={kind,i:data.level,index:0,path:kind==="Optimal"?E.routes[data.level]:data.best[data.level]};
    replayFrame();
  }
  function showProof() {
    const canvas=Engraving.printProof(data.level,run());
    const download=button("Download proof PNG",()=>{
      const link=document.createElement("a");
      link.download="counterseal-proof-"+number(data.level)+".png";
      link.href=canvas.toDataURL("image/png");link.click();
    });
    openModal([title("Press proof"),canvas,download]);
  }
  function guide() {
    openModal([title("How to play"),para("Each commission lists pairs to print. Read the two dies inside the red brackets from left to right. Ink a matching row to complete it."),
      para("Turn the four dies a quarter-turn in either direction. Swap exchanges only the two dies under the read head. Every turn, swap or impression costs one step."),
      para("Print rows in any order. “Any” accepts any die in that position. Finish within the step limit to open the next commission. A perfect run uses the fewest possible steps."),
      para("Use Tab and Enter for all controls. Arrow keys turn the wheel, S swaps the top dies and Z undoes one step."),
      button("Return to press",()=>$("modal").close())]);
  }
  function hint() {
    const path=E.solve(plate(),state());
    if(!path?.length)return;
    const left=E.budget(data.level)-run().length;
    if(path.length<=left) {
      notice="Try "+describe(path[0]).toLowerCase()+". Shortest finish: "+path.length+" more "+(path.length===1?"step.":"steps.");
    } else {
      const history=E.trace(plate(),run());
      let recover=history.length-2;
      while(recover>0 && E.solve(plate(),history[recover]).length>E.budget(data.level)-recover) recover--;
      const n=run().length-recover;
      notice="This position needs "+path.length+" steps. "+left +(left===1?" remains. Undo ":" remain. Undo ")+n+" "+(n===1?"step":"steps")+" to get back within budget.";
    }
    render();
  }
  function die(id) {
    const label=document.createElement("span");label.className="die";
    const image=document.createElement("canvas");image.dataset.die=id;image.setAttribute("aria-hidden","true");
    label.append(image,E.names[id]);return label;
  }
  function render() {
    const i=data.level,p=plate(),moves=run(),s=state(),done=E.complete(p,s),over=!done && moves.length>=E.budget(i);
    $("edNum").textContent=number(i);$("plateNo").textContent="Commission "+number(i)+" / "+number(E.plates.length-1);
    $("plateTitle").textContent=p.title;$("brief").textContent=p.brief;
    $("headSummary").textContent=E.names[s.ring[0]]+" → "+E.names[s.ring[1]];
    Engraving.wheel($("wheel"),s);
    const filled=p.orders.filter((_,j)=>s.mask & (1<<j)).length;
    $("orderCount").textContent=filled+" / "+p.orders.length+" printed";
    $("steps").textContent=moves.length+" / "+E.budget(i);$("par").textContent=E.routes[i].length+" steps";
    const activeRow=document.activeElement?.dataset?.order;
    const rows=p.orders.map((pair,j)=>{
      const row=document.createElement("div");row.className="order";
      const group=document.createElement("span");group.className="pair";
      const arrow=document.createElement("span");arrow.className="arrow";arrow.textContent="→";
      group.append(die(pair[0]),arrow,die(pair[1]));
      const printed=!!(s.mask&(1<<j)),ready=!printed && !over && !done && E.matches(pair,s.ring);
      const b=ready?button("Ink row",()=>apply(j),"stamp"):document.createElement("span");
      if(ready) {
        b.dataset.order=j;
        b.setAttribute("aria-label","Row "+(j+1)+", "+E.names[pair[0]]+" then "+E.names[pair[1]]+", ink row");
      } else {
        b.className="row-status"+(printed?" done":"");
        b.textContent=printed?"✓ Inked":over?"Out of steps":"Needs alignment";
      }
      row.append(group,b);return row;
    });
    $("orders").replaceChildren(...rows);
    const options=p.orders.map((_,j)=>j).filter(j=>!over && !done && E.step(p,s,j));
    const quick=$("quickInk");quick.replaceChildren();
    if(options.length===1) {
      quick.append(button("Ink row "+(options[0]+1),()=>apply(options[0]),"stamp"));
    } else if(options.length>1) {
      quick.append(button("Choose row ↓",()=>$("orders").querySelector("button").focus(),"stamp"));
    }
    document.querySelectorAll("[data-die]").forEach(c=>Engraving.icon(c,c.dataset.die));
    document.querySelectorAll("[data-move]").forEach(b=>b.disabled=done||over);
    $("undo").disabled=!moves.length;$("restart").disabled=!moves.length;$("hint").disabled=done;
    $("notice").textContent=notice;
    const result=$("outcome");result.replaceChildren();
    if(done || over){
      const h=document.createElement("h3");h.textContent=done?(moves.length===E.routes[i].length?"Perfect impression.":"Commission complete."):"Step limit reached.";
      const buttons=document.createElement("div");buttons.className="button-row";
      if(done){
        buttons.append(button(i===E.plates.length-1?"Finish edition →":"Next commission →",i===E.plates.length-1?showEnding:()=>changeLevel(i+1)));
      } else {buttons.append(button("Undo last step",undo));}
      buttons.append(button("Optimal replay",()=>showReplay("Optimal"),"action secondary"));
      if(done)buttons.append(button("Best replay",()=>showReplay("Best"),"action secondary"),button("Pull proof",showProof,"action secondary"));
      result.append(h,buttons);
    }
    if(activeRow!==undefined){
      const available=$("orders").querySelector('[data-order="'+activeRow+'"]:enabled') || $("orders").querySelector("button:enabled")
        || result.querySelector("button") || document.querySelector("[data-move]:enabled");
      available?.focus({preventScroll:true});
    }
  }
  $("ledger").onclick=showLedger;$("guide").onclick=guide;$("close").onclick=()=>$("modal").close();
  $("modal").addEventListener("close",()=>{replay=null;});
  $("undo").onclick=undo;$("hint").onclick=hint;
  $("restart").onclick=()=>{data.runs[data.level]=[];notice="";persist();render();};
  document.querySelectorAll("[data-move]").forEach(b=>b.addEventListener("click",()=>apply(b.dataset.move)));
  document.addEventListener("keydown",e=>{
    if($("modal").open||e.repeat||e.ctrlKey||e.altKey||e.metaKey)return;
    const action={ArrowLeft:"L",ArrowRight:"R",s:"X",z:"undo"}[e.key];
    if(action){e.preventDefault();action==="undo"?undo():apply(action);}
  });
  const resize=()=>{Engraving.wheel($("wheel"),state());if(replay && $("modal").open){const cv=document.querySelector(".replay-plate");if(cv)Engraving.wheel(cv,E.trace(E.plates[replay.i],replay.path)[replay.index]);}};
  new ResizeObserver(resize).observe($("wheel"));
  persist();render();
})();
