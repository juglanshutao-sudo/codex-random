(() => {
  "use strict";
  const E=Domino, el=id=>document.getElementById(id), key="domino-scorebook.v1";
  const targets=E.boards.map(b=>E.solve(E.start(b)).score);
  let saved={chapter:0,hands:{},best:{}};
  try {
    const data=JSON.parse(localStorage.getItem(key));
    if(data && typeof data.hands==="object" && data.hands && typeof data.best==="object" && data.best) saved=data;
  } catch { /* File privacy mode can disable storage; the current hand still works. */ }
  let chapter=0,state,selected,redo=[],review=null,dialogTrigger=null;
  const pad=n=>String(n).padStart(2,"0");
  const pipLocations=[
    [],[[1,1]],[[0,0],[2,2]],[[0,0],[1,1],[2,2]],[[0,0],[2,0],[0,2],[2,2]],
    [[0,0],[2,0],[1,1],[0,2],[2,2]],[[0,0],[2,0],[0,1],[2,1],[0,2],[2,2]]
  ];
  const half=n=>'<span class="half">'+pipLocations[n].map(([x,y])=>'<i class="pip" style="left:'+(9+x*32)+'%;top:'+(9+y*32)+'%"></i>').join("")+'</span>';
  const bone=(p,orientation)=>'<span class="domino '+orientation+'" aria-hidden="true">'+p.map(half).join("")+'</span>';
  function persist() {
    saved.chapter=chapter;
    saved.hands[state.board.id]=E.writeReplay(state);
    if(!E.moves(state).length) saved.best[state.board.id]=Math.max(saved.best[state.board.id]||0,state.score);
    try {localStorage.setItem(key,JSON.stringify(saved));} catch { /* Storage is optional. */ }
  }
  function initializeSelection() {selected=E.moves(state)[0]?.tile || null;}
  function openChapter(n) {
    chapter=n;review=null;redo=[];
    const b=E.boards[n];
    state=E.start(b);
    if(typeof saved.hands[b.id]==="string"){
      try { const prior=E.readReplay(saved.hands[b.id]); if(prior.board===b) state=prior; } catch { /* Ignore an obsolete hand. */ }
    }
    initializeSelection();persist();draw();
  }
  function focusAfter(id) {const target=el(id); if(target && !target.disabled) target.focus({preventScroll:true});}
  function draw(note=""){
    const b=state.board, all=E.moves(state), [l,r]=E.ends(state), n=b.rack.length;
    const current=E.boards.indexOf(b);
    el("kicker").textContent="Chapter "+pad(current+1)+" / 03   ·   "+b.topic;
    el("title").textContent=b.name;el("lesson").textContent=b.lesson;
    el("chapters").innerHTML=E.boards.map((board,i)=>'<button class="chapter" id="ch-'+i+'" aria-current="'+(i===current)+'" data-chapter="'+i+'"><span class="chapter-number">'+pad(i+1)+'</span>'+board.name+(saved.best[board.id]===targets[i]?' ✓':'')+'</button>').join("");
    el("live-count").textContent=state.slots.filter(s=>s==="live").length+" / "+n+" face up";
    el("left-end").className="end";el("right-end").className="end";
    el("left-end").textContent="L·"+l;el("right-end").textContent=r+"·R";
    el("chain").innerHTML=state.chain.map(t=>bone(t.pips,"horizontal")).join("");
    el("chain").setAttribute("aria-label","Chain left to right: "+state.chain.map(t=>t.pips.join("–")).join(", ")+". Left end "+l+", right end "+r+".");
    el("rack").innerHTML=b.rack.map((p,i)=>{
      const a=E.letter(i),status=state.slots[i],active=all.some(m=>m.tile===a);
      const angle=i*2*Math.PI/n-Math.PI/2;
      const x=50+38*Math.cos(angle), y=50+35*Math.sin(angle);
      const label="Tile "+a+", "+p.join("–")+", "+(status==="live"?(active?"playable":"no matching end"):status);
      return '<button type="button" id="tile-'+a+'" data-tile="'+a+'" class="slot '+status+'" style="left:'+x+'%;top:'+y+'%" aria-label="'+label+'" aria-pressed="'+(a===selected)+'" '+(status!=="live"||review?'disabled':'')+'>'+(status==="live"?bone(p,"vertical"):'<span class="domino" aria-hidden="true"></span>')+'<span class="tile-id '+(active?"can":"")+'">'+a+'</span></button>';
    }).join("");
    el("turn").textContent=review?"Replay":all.length?"Turn "+pad(state.history.length+1):"Hand closed";
    el("score").textContent=pad(state.score);el("target").textContent=pad(targets[current]);
    el("undo").disabled=!!review||!state.history.length;el("redo").disabled=!!review||!redo.length;
    el("hint").disabled=!!review||!all.length;el("restart").disabled=!!review;
    el("compare").disabled=!!review||!all.length;
    if(review){
      el("choice").innerHTML='<h3 class="end-title">Replay · '+review.index+' / '+review.route.length+'</h3><p class="end-copy">Step through the recorded placements.</p><div><button id="back-step" class="dialog-action" '+(review.index===0?"disabled":"")+'>Previous</button> <button id="next-step" class="dialog-action" '+(review.index===review.route.length?"disabled":"")+'>Next move</button></div><button class="dialog-action" id="leave-review">Return to game</button>';
    }else if(!all.length){
      const win=state.score===targets[current];
      el("choice").innerHTML='<h3 class="end-title">'+(win?"Target reached":"Hand blocked")+'</h3><p class="end-copy">'+(win?(current===2?"Final chapter complete.":"You found a highest-scoring route."):"No face-up bone matches an end. The target is "+targets[current]+".")+'</p><div>'+(win&&current<2?'<button class="primary" id="advance">Next chapter →</button> ':'')+'<button class="dialog-action" id="review-hand">Review this hand</button></div>';
    }else{
      const p=b.rack[selected.charCodeAt(0)-65];
      el("choice").innerHTML='<div class="choice-top"><h3>Bone '+selected+'</h3><span class="cap">'+p[0]+' | '+p[1]+'</span></div>'+["L","R"].map((side,idx)=>{
        const m=all.find(m=>m.tile===selected&&m.side===side), sideName=side==="L"?"left":"right";
        const detail=m?(m.burned?"Turns down "+m.burned+" · "+(side==="L"?"clockwise":"counterclockwise"):"Last bone · no sacrifice"):"Needs a "+[l,r][idx]+" pip";
        return '<button class="move" id="move-'+side+'" data-side="'+side+'" '+(m?"":"disabled")+'><span><strong>'+(side==="L"?"← ":"")+'Place '+sideName+(side==="R"?" →":"")+'</strong><small>'+detail+'</small></span><span class="gain">'+(m?'+'+m.gain:'—')+'</span></button>';
      }).join("");
    }
    el("notice").textContent=note;
    const history=state.history;
    el("log").innerHTML=history.length?'<table><thead><tr><th>Turn</th><th>Bone</th><th>End</th><th>Turned down</th><th>Points</th></tr></thead><tbody>'+history.map((m,i)=>'<tr><td>'+pad(i+1)+'</td><td>'+m.tile+' · '+b.rack[m.tile.charCodeAt(0)-65].join("–")+'</td><td>'+(m.side==="L"?"Left":"Right")+'</td><td>'+(m.burned?m.burned+' · '+b.rack[m.burned.charCodeAt(0)-65].join("–"):'None')+'</td><td>+'+m.gain+(m.bonus?' ★':'')+'</td></tr>').join("")+'</tbody></table>':'<p>Your first placement will appear here.</p>';
  }
  function select(tile){if(review||!E.moves(state).length||state.slots[tile.charCodeAt(0)-65]!=="live")return;selected=tile;draw();focusAfter("tile-"+tile);}
  function place(side){
    if(review||!selected)return;
    const move=E.moves(state).find(m=>m.tile===selected&&m.side===side);
    if(!move){el("notice").textContent="This bone cannot attach to that end.";return;}
    state=E.play(state,move);redo=[];persist();initializeSelection();
    draw(move.tile+" placed "+(side==="L"?"left":"right")+", +"+move.gain+(move.bonus?" including the +3 equal-end bonus":"")+". "+(move.burned?move.burned+" turned down.":"No bone turned down."));
    focusAfter(selected?"tile-"+selected:"review-hand");
  }
  function startReview(result){
    const route=result.history.map(({tile,side})=>({tile,side}));
    review={original:state,selection:selected,board:result.board,route,index:0};
    state=E.start(result.board);selected=null;draw();focusAfter(route.length?"next-step":"leave-review");
  }
  function step(delta) {
    review.index=Math.max(0,Math.min(review.route.length,review.index+delta));
    state=E.replay(review.board,review.route.slice(0,review.index));draw();
    focusAfter(review.index===review.route.length?"back-step":"next-step");
  }
  function dialog(heading,html){
    dialogTrigger=document.activeElement;
    el("modal-title").textContent=heading;el("modal-body").innerHTML=html;
    el("modal").setAttribute("aria-labelledby","modal-title");el("modal").showModal();el("close").focus();
  }
  el("modal").addEventListener("close",()=>{if(dialogTrigger?.isConnected)dialogTrigger.focus({preventScroll:true});});
  function showRules() {
    dialog("Rules of the table",'<ol class="dialog-copy"><li>Choose a face-up bone. Bright dots mark bones that match an open end of the chain.</li><li>Place it left or right. It rotates to meet the matching pip. A blank half counts as zero.</li><li>Left turns down the next face-up bone clockwise. Right turns down the next one counterclockwise. Skip empty and turned-down positions and wrap around. The last bone costs nothing.</li><li>Score one plus the newly exposed pip. Add three if the two open ends now match. A star in the ledger marks that bonus.</li><li>The hand ends when no bone fits. Reach the printed target to master a chapter. Undo, redo or restart to explore another route.</li></ol><p class="keys"><b>Keyboard</b> · A–I choose a bone. ← or → plays it. Tab and Enter operate every control. Escape closes this page.</p>');
  }
  function showDesk() {
    const route=E.writeReplay(state);
    dialog("Replay desk",'<p>Review a chapter by stepping through its moves. Copy the code to keep or share your route.</p><label class="dialog-label" for="replay-code">Replay code</label><textarea id="replay-code" class="replay-area" spellcheck="false"></textarea><div><button class="dialog-action" id="load-replay">Open replay</button> <button class="dialog-action" id="copy-code">Select code</button></div><p id="import-error" role="alert"></p>');
    el("replay-code").value=route;
  }
  document.addEventListener("click",event=>{
    const btn=event.target.closest("button");if(!btn||btn.disabled)return;
    if(btn.dataset.chapter!==undefined){openChapter(Number(btn.dataset.chapter));focusAfter(btn.id);return;}
    if(btn.dataset.tile){select(btn.dataset.tile);return;}
    if(btn.dataset.side){place(btn.dataset.side);return;}
    switch(btn.id){
      case "rules":showRules();break;
      case "desk":if(!review)showDesk();else el("notice").textContent="Return to your game to open the replay desk.";break;
      case "close":el("modal").close();break;
      case "copy-code":el("replay-code").focus();el("replay-code").select();break;
      case "load-replay":
        try{const result=E.readReplay(el("replay-code").value);el("modal").close();startReview(result);}
        catch(err){el("import-error").textContent=err.message;}break;
      case "undo":{
        const old=state.history.at(-1);redo.push({tile:old.tile,side:old.side});state=E.replay(state.board,state.history.slice(0,-1));selected=old.tile;persist();draw("Move undone. "+old.tile+" restored.");focusAfter("tile-"+selected);break;
      }
      case "redo":{
        state=E.play(state,redo.pop());initializeSelection();persist();draw("Move restored.");focusAfter(selected?"tile-"+selected:"review-hand");break;
      }
      case "restart":state=E.start(state.board);redo=[];initializeSelection();persist();draw("Chapter restarted.");focusAfter("tile-"+selected);break;
      case "compare":{
        const rows=E.compareMoves(state);
        const body=rows.map(m=>'<tr><th scope="row">'+m.tile+' '+(m.side==="L"?"left":"right")+'</th><td>'+(m.burned||'—')+'</td><td>+'+m.gain+'</td><td>'+m.best+'</td><td>'+m.loss+'</td></tr>').join('');
        dialog("Compare moves",'<p>Best finish is the highest final score possible after each move. Lost points compare each finish with the best one still available.</p><table class="branches"><thead><tr><th>Move</th><th>Burn</th><th>Gain</th><th>Best finish</th><th>Lost points</th></tr></thead><tbody>'+body+'</tbody></table>');
        break;
      }
      case "hint":{
        const best=E.solve(state),m=best.line[0];selected=m.tile;draw("Hint: place "+m.tile+" "+(m.side==="L"?"left":"right")+". Best reachable score: "+best.score+".");focusAfter("tile-"+selected);break;
      }
      case "advance":openChapter(chapter+1);focusAfter("tile-"+selected);break;
      case "review-hand":startReview(state);break;
      case "next-step":step(1);break;
      case "back-step":step(-1);break;
      case "leave-review":state=review.original;selected=review.selection;review=null;draw("Returned to your hand.");focusAfter(selected?"tile-"+selected:"review-hand");break;
    }
  });
  document.addEventListener("keydown",e=>{
    if(el("modal").open||review||e.ctrlKey||e.metaKey||e.altKey||e.repeat)return;
    const c=e.key.toUpperCase();
    if(/^[A-I]$/.test(c)){select(c);return;}
    if(e.key==="ArrowLeft"||e.key==="ArrowRight"){
      if(document.activeElement===el("chain"))return;
      e.preventDefault();place(e.key==="ArrowLeft"?"L":"R");
    }
  });
  openChapter(Number.isInteger(saved.chapter)&&E.boards[saved.chapter]?saved.chapter:0);
})();
