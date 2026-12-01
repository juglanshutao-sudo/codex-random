"use strict";
(() => {
  const E = Fanorona, $ = id => document.getElementById(id);
  const svg = "http://www.w3.org/2000/svg";
  const xy = n => [70 + n % 9 * 95,65 + Math.floor(n / 9) * 95];
  const word = {A:"Approach",W:"Withdraw",P:"Slide"};
  const sideName = side => side === 1 ? "Ivory" : "Basalt";
  let edition, board, side, chain, selected, choices, history, viewed, result, quiet, repetitions;
  let aiBusy = false, generation = 0, focusPoint = 22;
  function draw(tag, attrs, parent = $("diagram")) {
    const el = document.createElementNS(svg,tag);
    for (const [k,v] of Object.entries(attrs)) el.setAttribute(k,v);
    parent.append(el);
    return el;
  }
  function makeBoard() {
    const diagram = $("diagram");
    // Original etched grain. Seeded parallel curves sit underneath every grid line.
    let seed = 419;
    function random() { seed = (1664525 * seed + 1013904223) >>> 0; return seed / 2**32; }
    const grain = draw("g",{fill:"none",stroke:"#a87543","stroke-opacity":.18});
    for (let y = 0; y < 510; y += 3 + random()*7) {
      const wobble = random()*12;
      draw("path",{d:"M0 "+y+" Q200 "+(y-wobble)+" 440 "+(y+2)+" T900 "+y,
        "stroke-width":.6+random()*.8},grain);
    }
    draw("rect",{x:12,y:12,width:876,height:486,rx:2,fill:"none",stroke:"#7e633d","stroke-width":1});
    const edges = draw("g",{stroke:"#765f3e","stroke-width":1.6});
    for (let n=0;n<45;n++) {
      for(const link of E.links[n]) {
        if (link.to <= n) continue;
        const [x1,y1] = xy(n), [x2,y2] = xy(link.to);
        draw("line",{x1,y1,x2,y2},edges);
      }
    }
    const path = draw("polyline",{id:"relay-path",fill:"none",stroke:"#9e3e28","stroke-width":4,"stroke-dasharray":"7 5"});
    for (let n=0;n<45;n++) {
      const [x,y]=xy(n);
      draw("circle",{cx:x,cy:y,r:n%2 ? 2.6 : 3.8,fill:"#6b5335"});
      const btn=document.createElement("button");
      btn.style.left=x/9+"%";btn.style.top=y/5.1+"%";btn.dataset.point=E.name(n);
      btn.addEventListener("click",()=>{focusPoint=n; press(n);});
      btn.addEventListener("keydown",event=>{
        const delta={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[event.key];
        if (!delta) return;
        event.preventDefault();
        const x=Math.max(0,Math.min(8,n%9+delta[0])), y=Math.max(0,Math.min(4,Math.floor(n/9)+delta[1]));
        focusPoint = 9*y+x;updateTab();$("points").children[focusPoint].focus();
      });
      $("points").append(btn);
    }
    const labels=draw("g",{fill:"#584e36","font-size":16,"font-family":"Georgia,serif","text-anchor":"middle"});
    for (let i=0;i<9;i++) draw("text",{x:xy(i)[0],y:34},labels).textContent=E.name(i)[0].toUpperCase();
    for (let i=0;i<5;i++) draw("text",{x:36,y:xy(9*i)[1]+6},labels).textContent=5-i;
    for (const [x,y] of [[32,32],[868,32],[32,478],[868,478]]) {
      draw("path",{d:"M"+(x-4)+" "+y+"l4 -4 4 4 -4 4Z",fill:"#886540"});
    }
    path.setAttribute("points","");
    diagram.setAttribute("focusable","false");
  }
  function updateTab() {
    Array.from($("points").children).forEach((b,n)=>b.tabIndex = n === focusPoint ? 0 : -1);
  }
  function snapshot(label, path = []) {
    history.push({board:board.slice(),side,label,path:[...path]});
    viewed = history.length-1;
  }
  function reset() {
    generation++; aiBusy = false;
    edition = Editions.find(p=>p.id === $("edition").value);
    board = edition.light ? E.position(edition.light,edition.dark) : E.opening();
    side=1;chain=null;choices=[];history=[];result="";quiet=0;
    repetitions=new Map([[board.join(",")+"/"+side,1]]);
    selectDefault();focusPoint=selected ?? E.pos("d3");
    $("title").textContent=edition.title;$("goal").textContent=edition.goal;
    snapshot("Opening position · Ivory to play.");render();
  }
  function selectDefault() {
    const sources = new Set(E.moves(board,side,chain).map(m=>m.from));
    selected = chain ? chain.at : sources.size === 1 ? [...sources][0] : null;
  }
  function press(n) {
    if (result || aiBusy || viewed !== history.length-1) return;
    const legal = E.moves(board,side,chain);
    if (chain === null && legal.some(m=>m.from===n)) {
      selected=n;choices=[];render();return;
    }
    const options=legal.filter(m=>m.from===selected && m.to===n);
    if(options.length===1) commit(options[0]);
    else if(options.length>1){choices=options;render();$("choices").firstElementChild.focus({preventScroll:true});}
  }
  function record(m) {
    board=E.advance(board,m);
    chain=E.follow(chain,m);selected=m.to;choices=[];
    const suffix=m.taken.length ? " · took "+m.taken.map(E.name).join(", ") : " · quiet step";
    snapshot(sideName(side)+" · "+E.notation(m)+" · "+word[m.mode]+suffix,chain.path);
  }
  function commit(m) {
    record(m);
    if (!board.includes(-side)) {
      result = edition.light && side === 1 ? "Study solved" : sideName(side)+" wins";
      render();return;
    }
    if (!m.taken.length || !E.moves(board,side,chain).length) {endTurn();return;}
    render();
  }
  function endTurn() {
    const didCapture = history[viewed].label.includes(" · took ");
    quiet=didCapture ? 0 : quiet+1;
    chain=null;choices=[];selected=null;
    if (edition.light) {result="Study incomplete";render();return;}
    side=-side;
    const key=board.join(",")+"/"+side,count=(repetitions.get(key)||0)+1;
    repetitions.set(key,count);
    if (!E.moves(board,side).length) result=sideName(-side)+" wins";
    else if(count>=3) result="Draw by repetition";
    else if(quiet>=80) result="Draw after 80 quiet turns";
    if (!result && side===-1) {computerTurn();return;}
    if (!result) selectDefault();
    render();
  }
  function computerTurn() {
    aiBusy=true;const token=generation;
    render();
    setTimeout(()=>{
      if(token!==generation)return;
      const reply=E.choose(board,side);
      let i=0;
      function next() {
        if(token!==generation)return;
        const m=reply.steps[i++];record(m);render();
        if(!board.includes(-side)){aiBusy=false;result="Basalt wins";render();return;}
        if(i<reply.steps.length){setTimeout(next,150);return;}
        aiBusy=false;endTurn();
      }
      next();
    },100);
  }
  function review(at) {
    if(aiBusy)return;
    viewed=Math.min(history.length-1,Math.max(0,at));choices=[];render();
  }
  function render() {
    const past=viewed!==history.length-1, frame=history[viewed], visible=frame.board;
    const active=!past&&!result&&!aiBusy;
    const legal=active ? E.moves(board,side,chain) : [];
    const targets=legal.filter(m=>m.from===selected);
    const path=past||result||aiBusy ? frame.path : chain?.path ?? [];
    $("relay-path").setAttribute("points",path.map(n=>xy(n).join(",")).join(" "));
    Array.from($("points").children).forEach((btn,n)=>{
      const piece=visible[n],isTarget=targets.some(m=>m.to===n);
      const allowed=active && selected===null && legal.some(m=>m.from===n);
      btn.className=[active && selected===n && "selected",allowed&&"allowed",isTarget&&"target",
        choices.some(m=>m.to===n)&&"candidate",choices.some(m=>m.taken.includes(n))&&"threat"].filter(Boolean).join(" ");
      btn.replaceChildren();
      if(piece){const disk=document.createElement("i");disk.className="piece "+(piece===1?"light":"dark");btn.append(disk);}
      btn.setAttribute("aria-label",E.name(n)+", "+(piece?sideName(piece):"empty")+(isTarget?", legal step":""));
      btn.setAttribute("aria-pressed",String(active && selected===n));
    });
    updateTab();
    $("ivory").textContent=String(visible.filter(p=>p===1).length).padStart(2,"0");
    $("basalt").textContent=String(visible.filter(p=>p===-1).length).padStart(2,"0");
    $("turn").textContent=past?"Replay":result?"Finished":sideName(side)+" to move";
    let heading, help;
    if(past){heading="Reviewing a step";help=frame.label;}
    else if(result){heading=result;help=result==="Study incomplete"?"Basalt stones remain. Restart to try another line.":edition.light?"Every Basalt stone was captured in a single relay.":"Inspect the move ledger or restart the position.";}
    else if(aiBusy){heading="Basalt is playing";help="The computer is choosing and playing its reply.";}
    else if(choices.length){heading="Choose a capture";help="Both lines are open. Choose which stones to remove.";}
    else if(chain){heading="Continue the relay";help="Choose a marked step from "+E.name(chain.at)+" or end your turn here.";}
    else if(selected!==null){heading="Choose a destination";help=E.name(selected).toUpperCase()+" is selected. Choose a marked intersection along a line.";}
    else {heading="Choose an Ivory stone";help=legal[0]?.taken.length?"Capture is required. Stones with a red centre have a legal capture.":"No capture is available. Choose an Ivory stone to slide one step.";}
    $("action-title").textContent=heading;$("instruction").textContent=help;
    $("choices").replaceChildren();
    for (const m of choices) {
      const b=document.createElement("button");b.className="move-choice";
      b.textContent=word[m.mode]+" · "+m.taken.length+" "+(m.taken.length===1?"stone":"stones");
      const sub=document.createElement("small");sub.textContent="Remove "+m.taken.map(E.name).join(", ");
      b.append(sub);b.onclick=()=>commit(m);$("choices").append(b);
    }
    $("stop").hidden=!(active && chain && !choices.length);
    $("live").hidden=!past;
    $("prev").disabled=aiBusy||viewed===0;$("next").disabled=aiBusy||!past;
    $("stepcount").textContent="Step "+viewed+" / "+(history.length-1);
    $("logline").textContent=frame.label;
  }
  for(const p of Editions){const opt=document.createElement("option");opt.value=p.id;opt.textContent=p.light ? p.title+" · Study" : "Full game";$("edition").append(opt);}
  makeBoard();
  $("edition").onchange=reset;$("reset").onclick=reset;$("stop").onclick=endTurn;
  $("prev").onclick=()=>review(viewed-1);$("next").onclick=()=>review(viewed+1);
  $("live").onclick=()=>review(history.length-1);
  $("guide").onclick=()=>$("rules").showModal();$("close").onclick=()=>$("rules").close();
  reset();
})();
