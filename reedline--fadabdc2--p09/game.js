"use strict";
(() => {
  const E = Fanorona, $ = id => document.getElementById(id);
  const svg = "http://www.w3.org/2000/svg";
  const xy = n => [70 + n % 9 * 95,65 + Math.floor(n / 9) * 95];
  const word = {A:"Approach",W:"Withdraw",P:"Slide"};
  const sideName = side => side === 1 ? "Ivory" : "Basalt";
  let edition, board, side, chain, selected, choices, history, viewed, result, quiet, repetitions;
  let archive=null, liveCursor=0, importSequence=0;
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
  function snapshot(label, path = [], move=null) {
    history.push({board:board.slice(),side,label,path:[...path],move,complete:false});
    viewed = history.length-1;
  }
  function reset() {
    generation++; aiBusy = false; archive=null;importSequence++;
    $("record-status").textContent="";$("edition").disabled=false;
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
    if (archive || result || aiBusy || viewed !== history.length-1) return;
    const legal = E.moves(board,side,chain);
    if (chain === null && legal.some(m=>m.from===n)) {
      selected=n;choices=[];render();return;
    }
    const options=legal.filter(m=>m.from===selected && m.to===n);
    if(options.length===1) play(options[0]);
    else if(options.length>1){choices=options;render();$("choices").firstElementChild.focus({preventScroll:true});}
  }
  function play(move) {
    focusPoint=move.to;
    commit(move);
    if (result) $("action-title").focus({preventScroll:true});
    else $("points").children[focusPoint].focus({preventScroll:true});
  }
  function previewCapture(move) {
    if (!move) return;
    Array.from($("points").children).forEach((button,n)=>{
      button.classList.toggle("threat",move.taken.includes(n));
    });
    for (const button of $("choices").children) {
      button.classList.toggle("preview",button.dataset.mode===move.mode);
    }
  }
  function record(m) {
    board=E.advance(board,m);
    chain=E.follow(chain,m);selected=m.to;choices=[];
    snapshot(RecordBook.label(E,side,m),chain.path,m);
    history.at(-1).complete=!board.includes(-side);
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
    history.at(-1).complete=true;
    const didCapture=history.at(-1).move.taken.length>0;
    chain=null;choices=[];selected=null;
    if (edition.light) {result="Study incomplete";render();return;}
    const next=E.finishFullTurn(board,side,quiet,didCapture,repetitions);
    side=next.side;quiet=next.quiet;result=next.outcome;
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
    const last=(archive?.frames ?? history).length-1;
    viewed=Math.min(last,Math.max(0,at));choices=[];render();
  }
  function render() {
    const frames=archive?.frames ?? history;
    const past=Boolean(archive) || viewed!==frames.length-1, frame=frames[viewed], visible=frame.board;
    const active=!past&&!result&&!aiBusy;
    const legal=active ? E.moves(board,side,chain) : [];
    const targets=legal.filter(m=>m.from===selected);
    const path=past||result||aiBusy ? frame.path : chain?.path ?? [];
    $("relay-path").setAttribute("points",path.map(n=>xy(n).join(",")).join(" "));
    Array.from($("points").children).forEach((btn,n)=>{
      const piece=visible[n],isTarget=targets.some(m=>m.to===n);
      const allowed=active && selected===null && legal.some(m=>m.from===n);
      btn.className=[active && selected===n && "selected",allowed&&"allowed",isTarget&&"target",
        choices.some(m=>m.to===n)&&"candidate"].filter(Boolean).join(" ");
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
    if(archive){heading=viewed===frames.length-1 ? archive.outcome : "Saved game";help=frame.label;}
    else if(past){heading="Reviewing a step";help=frame.label;}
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
      b.dataset.mode=m.mode;
      b.onfocus=b.onpointerenter=()=>previewCapture(m);
      b.onpointerleave=()=>previewCapture(choices.find(option=>option.mode===document.activeElement.dataset.mode) ?? choices[0]);
      b.append(sub);b.onclick=()=>play(m);$("choices").append(b);
    }
    if(choices.length) previewCapture(choices[0]);
    $("stop").hidden=!(active && chain && !choices.length);
    $("live").hidden=!past;
    $("live").textContent=archive?"Return to my game":"Back to live board";
    $("reset").hidden=Boolean(archive);
    $("export").disabled=aiBusy;$("open-record").disabled=aiBusy;
    $("timeline").hidden=frames.length<2;$("timeline").disabled=aiBusy;
    $("timeline").max=frames.length-1;$("timeline").value=viewed;
    $("prev").disabled=aiBusy||viewed===0;$("next").disabled=aiBusy||viewed===frames.length-1;
    $("stepcount").textContent="Step "+viewed+" / "+(frames.length-1);
    $("logline").textContent=frame.label;
  }
  for(const p of Editions){const opt=document.createElement("option");opt.value=p.id;opt.textContent=p.light ? p.title+" · Study" : "Full game";$("edition").append(opt);}
  makeBoard();
  $("edition").onchange=reset;$("reset").onclick=reset;$("stop").onclick=()=>{
    endTurn(); (result ? $("action-title") : $("points").children[focusPoint]).focus({preventScroll:true});
  };
  $("prev").onclick=()=>review(viewed-1);$("next").onclick=()=>review(viewed+1);
  $("live").onclick=()=>{
    if (archive) {
      archive=null;$("edition").disabled=false;$("edition").value=edition.id;
      $("title").textContent=edition.title;$("goal").textContent=edition.goal;
      $("record-status").textContent="Returned to your game.";review(liveCursor);
    } else review(history.length-1);
  };
  $("timeline").oninput=event=>review(Number(event.target.value));
  $("export").onclick=()=>{
    const doc=archive?.source ?? RecordBook.pack(E,edition.id,history);
    const url=URL.createObjectURL(new Blob([JSON.stringify(doc,null,2)+"\n"],{type:"application/json"}));
    const link=document.createElement("a");
    link.href=url;link.download="reedline-"+doc.edition+".json";
    link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
    $("record-status").textContent="Record saved.";
  };
  $("open-record").onclick=()=>$("record-file").click();
  $("record-file").onchange=async event=>{
    const file=event.target.files[0];
    event.target.value="";
    if (!file || aiBusy) return;
    const token=++importSequence;
    try {
      if (file.size>524288) throw Error("Record exceeds 512 KiB.");
      const source=JSON.parse(await file.text());
      const verified=RecordBook.replay(E,Editions,source);
      if (token!==importSequence || aiBusy) return;
      if (!archive) liveCursor=viewed;
      archive={...verified,source};viewed=0;choices=[];
      $("edition").disabled=true;$("edition").value=archive.edition.id;
      $("title").textContent=archive.edition.title;
      $("goal").textContent="Saved game · "+archive.outcome+". Use the ledger to review each step.";
      const count=archive.frames.length-1;
      $("record-status").textContent="Verified "+count+(count===1?" step.":" steps.");
      render();
    } catch (err) {
      if (token===importSequence) $("record-status").textContent="Could not open record. "+err.message;
    }
  };
  $("guide").onclick=()=>$("rules").showModal();$("close").onclick=()=>$("rules").close();
  reset();
})();
