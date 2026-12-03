/* Explore an isolated copy of a dispatch. Only Use this queue publishes a change. */
(function (root) {
  "use strict";
  const letter=i=>String.fromCharCode(65+i);
  const mark=n=>String(n).padStart(2,"0");
  const itemName=id=>id===null?"Empty":id===0?"Letter":"Parcel";
  function open({modal,openDialog,level,queue,fixedDial,draw,onApply}) {
    const original=[...queue];
    let plan=[...queue], cursor=0;
    const build=()=>PostScore.beats(level,plan,Hands.trace(level,plan));
    let beats=build();
    modal.classList.add("bench-modal");
    openDialog("Route workbench",`
      <p class="bench-intro">Inspect the handoffs. At departure or arrival, try another card to change the rest of the route.</p>
      <div class="bench-plan"><strong>Trial queue</strong><span id="trial"></span></div>
      <div class="bench-body">
        <div class="bench-board"><svg id="benchdial" viewBox="0 0 440 420" role="img"></svg>
          <div class="manifest"><span class="blue" id="blue-load"></span><span class="red" id="red-load"></span></div>
        </div>
        <div class="bench-score"><div class="rubric" id="beat-index"></div>
          <div id="beat-info" aria-live="polite" aria-atomic="true"><h3 id="beat-title"></h3><p id="beat-detail"></p><p id="next-stops"></p></div>
          <div class="step-controls"><button id="prevbeat">← Previous</button><button id="nextbeat">Next →</button></div>
        </div>
      </div>
      <section class="branching"><h3 id="branch-title"></h3><p id="branch-note"></p><div id="options"></div></section>
      <div class="bench-foot"><button id="restore">Restore opening queue</button><button id="adopt" class="dialogbutton">Use this queue</button></div>`);
    const get=id=>modal.querySelector("#"+id);
    const board=get("benchdial");
    fixedDial(board);

    function replaceAfter(keep,id) {
      // Earlier cards are fixed; discarded suffix cards re-enter the hand.
      const retained=plan.slice(0,keep);
      if(retained.includes(id))return;
      plan=[...retained,id];beats=build();
      cursor=beats.findIndex(e=>e.leg===plan.length);
      display();
      const next=get("nextbeat");
      (next.disabled ? get("prevbeat") : next).focus();
    }
    function display() {
      const e=beats[cursor], atBoundary=e.kind!=="exchange", finished=Hands.solved(e);
      const dirty=plan.join(",")!==original.join(",");
      get("trial").textContent=plan.length?plan.map(letter).join("  ›  "):"Empty";
      get("beat-index").textContent="EVENT "+(cursor+1)+" / "+beats.length+(e.card===null?"":"　·　CARD "+letter(e.card)+"　·　t = "+e.time);
      get("beat-title").textContent=e.title;
      get("beat-detail").textContent=e.detail;
      get("next-stops").textContent=level.routes.map((r,c)=>{
        const n=r[e.progress[c]];
        return (c===0?"Letter":"Parcel")+(n===undefined?" delivered":" → "+mark(n));
      }).join("　/　");
      draw(e.pos,e.load,e.progress,board);
      board.setAttribute("aria-label",e.title+". "+PostScore.owners(e.load));
      get("blue-load").textContent="↻ Blue · "+itemName(e.load[0]);
      get("red-load").textContent="↺ Red · "+itemName(e.load[1]);
      get("prevbeat").disabled=cursor===0;
      get("nextbeat").disabled=cursor===beats.length-1;
      get("restore").disabled=!dirty;
      get("adopt").disabled=!dirty;
      const end=atBoundary && !finished;
      get("branch-title").textContent=finished?"Dispatch complete":atBoundary?(e.leg?"Branch after "+letter(e.card):"Choose a first card"):"Between stops";
      const exhausted=e.leg===level.deck.length;
      get("branch-note").textContent=finished?"Both delivery slips are complete in this trial.":
        !atBoundary?"Continue to arrival to try a different next card.":
        exhausted?"All cards have been used. Step back to an earlier arrival.":
        e.leg<plan.length?"A new card replaces the remaining trial queue.":"Choose an unused card to extend the trial.";
      const options=get("options");options.replaceChildren();
      if(end && !exhausted){
        level.deck.forEach((card,id)=>{
          if(plan.slice(0,e.leg).includes(id))return;
          const b=document.createElement("button");b.type="button";b.className="card";
          b.setAttribute("aria-label","Try card "+letter(id)+", blue clockwise "+card.move[0]+", red counterclockwise "+card.move[1]);
          b.innerHTML='<small>'+letter(id)+'</small><span class="blue">↻'+card.move[0]+'</span><span class="red">↺'+card.move[1]+'</span>';
          b.onclick=()=>replaceAfter(e.leg,id);
          options.append(b);
        });
      }
    }
    function step(delta) {
      cursor=Math.min(beats.length-1,Math.max(0,cursor+delta));
      display();
    }
    get("prevbeat").onclick=()=>step(-1);
    get("nextbeat").onclick=()=>step(1);
    get("restore").onclick=()=>{
      plan=[...original];
      beats=build();
      cursor=0;
      display();
      const next=get("nextbeat");
      (next.disabled ? get("options").querySelector("button") : next)?.focus();
    };
    get("adopt").onclick=()=>{const result=[...plan];modal.close();onApply(result);};
    function arrows(event) {
      if(event.key!=="ArrowLeft"&&event.key!=="ArrowRight")return;
      event.preventDefault();step(event.key==="ArrowLeft"?-1:1);
    }
    modal.addEventListener("keydown",arrows);
    modal.addEventListener("close",()=>{
      modal.removeEventListener("keydown",arrows);
      modal.classList.remove("bench-modal");
    },{once:true});
    display();
  }
  root.PostBench={open};
})(globalThis);
