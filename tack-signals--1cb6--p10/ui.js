(() => {
  "use strict";
  const R=Regatta, $=id=>document.getElementById(id);
  const key="pennant-reach.race.1";
  const desc={N:"NE heading",E:"E heading",S:"SE heading",H:"Hold position"};
  const arrows={N:"↗",E:"→",S:"↘"};
  const defaultSeed=412;
  let ghost=null, ghostFrames=[], showWake=true;
  let seed=defaultSeed, rounds=[], queue=[], frames=[], state, locked=[], message="";
  function rebuild(){
    const run=R.replay(seed,rounds); frames=run.frames; state=run.state;
    locked=state.result?[]:R.pilot(state,1);
  }
  function validate(data) {
    if(data?.version!==1)throw Error("Unrecognized race sheet");
    const run=R.replay(data.seed,data.rounds);
    const q=data.queue??[];
    if(!Array.isArray(q)||q.length>2||!q.every(f=>R.flags.includes(f))||(run.state.result&&q.length))throw Error("Invalid pending flags");
    const ghost=data.ghost??null;
    if(ghost!==null){
      const previous=R.replay(data.seed,ghost);
      if(!previous.state.result)throw Error("Reference race is incomplete");
    }
    return {seed:data.seed,rounds:data.rounds,queue:q,ghost,showWake:data.showWake!==false};
  }
  function restore(data) {
    const race=validate(data); seed=race.seed; rounds=race.rounds; queue=race.queue;ghost=race.ghost;showWake=race.showWake;ghostFrames=ghost?R.replay(seed,ghost).frames:[]; rebuild();
  }
  const sheet=()=>({version:1,seed,rounds,queue,...(ghost?{ghost,showWake}:{})});
  function save(){try{localStorage.setItem(key,JSON.stringify(sheet()));return true;}catch{return false;}}
  try{const last=localStorage.getItem(key);if(last)restore(JSON.parse(last));}catch{message="Could not restore the saved race.";}
  if(!state)rebuild();
  function result(s){return s.result.winner===0?"Dead heat.":s.result.winner>0?"Sirocco wins!":"Mistral wins!";}
  function legGoal(b){return b.leg<2?"mark "+(b.leg+1):b.leg===2?"the finish":"course complete";}
  function render(){
    const done=!!state.result, round=Math.min(20,Math.floor(state.beat/2)+1);
    const reference=ghostFrames.slice(0,state.beat);
    $("chart").innerHTML=Chart.render(state,frames,queue,"Race chart",showWake&&ghost?reference:null);
    $("wakeCompare").hidden=!ghost;
    if(ghost){
      const target=reference.at(-1)?.state.boats[0]??R.start(seed).boats[0], you=state.boats[0];
      const dLeg=you.leg-target.leg, dx=you.x-target.x;
      const quantity=dLeg||dx, unit=dLeg?"gate":"column";
      const delta=quantity?Math.abs(quantity)+" "+unit+(Math.abs(quantity)===1?"":"s")+" "+(quantity>0?"ahead":"behind"):"level on eastward progress";
      $("wakeCompare").innerHTML='<label><input id="wakeToggle" type="checkbox" '+(showWake?'checked':'')+'> Previous wake</label><span>'+delta+' · beat '+state.beat+'</span>';
      $("wakeToggle").onchange=e=>{showWake=e.target.checked;update();$("wakeToggle").focus();};
    }
    $("chart").setAttribute("aria-label","Race chart. Sirocco at column "+state.boats[0].x+", row "+state.boats[0].y+". Next target "+legGoal(state.boats[0])+".");
    $("courseNumber").textContent="CHART Nº "+String(seed).padStart(4,"0");
    $("roundNo").textContent=done?"CLASSIFIED":"ROUND "+String(round).padStart(2,"0")+" / 20";
    $("signalHeading").textContent=done?result(state):"Set your flags.";
    $("currentGoal").textContent=done?(state.result.timed?"Time limit · ranked by course progress.":"Finish gate crossed on beat "+state.beat+"."):"Sail east through "+legGoal(state.boats[0])+".";
    $("weather").innerHTML=[0,1].map(i=>{
      const w=R.wind(seed,state.beat+i);
      return '<div class="weather"><i aria-hidden="true">'+arrows[w]+'</i><div><small>Beat '+(i+1)+'</small><strong>'+R.winds[w]+'</strong></div></div>';
    }).join("");
    $("planning").hidden=done;
    $("finishSheet").hidden=!done;
    if(done){
      $("finishSheet").innerHTML='<div class="finish-flag" aria-hidden="true"></div><div class="kicker">RESULTS SHEET</div>'+state.boats.map((b,i)=>'<div class="result-line"><b>'+(i?"Mistral":"Sirocco")+'</b><span>'+b.leg+' / 3 gates</span></div>').join("")+'<p>Chart '+seed+' · '+state.beat+' beats sailed</p><button id="rematch">Race your previous wake →</button>';
      $("rematch").onclick=()=>{ghost=rounds.map(q=>q.slice());ghostFrames=frames.slice();showWake=true;rounds=[];queue=[];rebuild();update();};
    }
    $("pickInfo").textContent=done?"The race sheet is ready.":"Choose two flags in sailing order.";
    $("flags").innerHTML=R.flags.map((f,i)=>'<button class="flag" data-pick="'+f+'" '+(done||queue.length===2?"disabled":"")+'><i class="pennant p-'+f+'" aria-hidden="true"></i><span><strong>'+R.names[f]+'</strong><small>'+desc[f]+'</small></span></button>').join("");
    $("orders").innerHTML=[0,1].map(i=>'<button class="slot '+(queue[i]?"filled":"")+'" data-remove="'+i+'" '+(!queue[i]?"disabled":"")+' aria-label="'+(queue[i]?"Remove "+R.names[queue[i]]:"Empty flag slot "+(i+1))+'">'+(i+1)+' · '+(queue[i]?R.names[queue[i]]+" ×":"Empty")+'</button>').join("");
    $("commit").disabled=!done&&queue.length!==2;
    $("commit").innerHTML=done?"Replay the race <span>↗</span>":"Hoist signals <span>→</span>";
    
    let status="";
    if(queue.length){
      let p=state.boats[0];
      const notes=[];
      queue.forEach((f,i)=>{if(p.leg===3)return;const m=R.aim(p,f,R.wind(seed,state.beat+i),R.course(seed));p=m.boat;notes.push((i+1)+" · "+m.note);});
      status="<strong>Your projection</strong> &nbsp;"+notes.join(" / ");
    }else if(frames.length){
      const latest=frames.slice(-(state.beat%2||2));
      status='<strong>Flag reveal</strong>'+latest.map(f=>'<div class="reveal-row"><b>#'+f.state.beat+'</b><span>You · '+R.names[f.orders[0]]+'<small>'+f.notes[0]+'</small></span><span>Rival · '+R.names[f.orders[1]]+'<small>'+f.notes[1]+'</small></span></div>').join("");
    }else status="<strong>Start line.</strong> &nbsp;Pass M1, then M2. Cross each dashed gate between the buoys.";
    $("ticker").innerHTML=status;
    $("footerStatus").textContent=(done?"RACE COMPLETE":"RIVAL FLAGS SEALED")+"  /  "+state.beat+" BEATS SAILED";
    $("safe").textContent=message||(done?"Review each beat in the race log.":queue.length===2?"Both flags ready. Tap a slot to revise.":"Shortcuts 1–4 · Enter to hoist");
  }
  function update(){message=save()?"":"Local save unavailable. Export from Race desk.";render();}
  function pick(f){if(!state.result&&queue.length<2){queue.push(f);update();}}
  function commit(){
    if(state.result)return log();
    if(queue.length!==2)return;
    const pair=queue.slice();rounds.push(pair);
    for(let i=0;i<2 && !state.result;i++){
      const frame=R.step(state,[queue[i],locked[i]]);frames.push(frame);state=frame.state;
    }
    queue=[];locked=state.result?[]:R.pilot(state,1);update();
  }
  function dialog(title,html){
    $("dialogTitle").textContent=title;$("dialogBody").innerHTML=html;
    if(!$("dialog").open)$("dialog").showModal();
  }
  function close(){if($("dialog").open)$("dialog").close();}
  $("closeDialog").onclick=close;
  $("flags").onclick=e=>{const f=e.target.closest("[data-pick]");if(f)pick(f.dataset.pick);};
  $("orders").onclick=e=>{const el=e.target.closest("[data-remove]");if(el){queue.splice(+el.dataset.remove,1);update();}};
  $("commit").onclick=commit;
  function rules(){
    dialog("Sailing rules",'<h3>Plot two beats</h3><p>You helm the red Sirocco. Pick two flags and inspect the numbered projection on the chart. Mistral seals its two flags before you choose. Hoist to resolve both beats in order.</p><h3>Read the breeze</h3><p>Wind arrows point toward the source. Sailing straight at it stalls. North tack steers NE, South tack SE, and Reach east heads E. Sailing diagonally away from a diagonal wind advances two columns. Other clear headings advance one.</p><p>Changing directly between opposite tacks moves one row sideways and costs all eastward progress that beat. A stalled flag preserves the old heading. Heave to holds position.</p><h3>Round the marks</h3><p>Cross each dashed gate eastbound between its buoys, in order. Touching a buoy or missing the gate keeps you on its west side. You can slide up and down the line to recover. The chart edge limits your row.</p><h3>Right of way</h3><p>When courses meet at the same instant, a stationary boat has priority, then a boat holding its previous heading. Equal claims and bow-to-bow swaps make both yield. A winning move must leave the other boat room.</p><h3>Finish</h3><p>First across the finish wins. Both across on one beat share the win. After 40 beats we rank by cleared gates, then eastward position and distance from the next opening. Use Race log to inspect each ruling. After finishing, Race your previous wake starts the same chart with your prior red boat’s track as a reference. The amber ring shows where you were at the same beat. It has no right of way and does not affect either live boat.</p>');
  }
  function forecast(){
    dialog("Wind forecast",'<p>Each arrow points toward the source of the breeze. Head straight at it and you stall.</p><div class="forecast-grid">'+Array.from({length:R.MAX-state.beat},(_,i)=>{const w=R.wind(seed,state.beat+i);return '<span>#'+String(state.beat+i+1).padStart(2,"0")+' '+arrows[w]+R.winds[w]+'</span>';}).join("")+'</div>');
  }
  function log(at=state.beat){
    const f=at?frames[at-1]:null, s=f?f.state:R.start(seed);
    dialog("Race log & replay",'<svg viewBox="0 0 852 444" class="dlgchart" role="img" aria-label="Replay chart">'+Chart.render(s,frames.slice(0,at))+'</svg><label for="scrub">Beat <b>'+at+' / '+state.beat+'</b></label><input id="scrub" type="range" min="0" max="'+state.beat+'" value="'+at+'"><div class="tools"><button id="prev" '+(at===0?"disabled":"")+'>← Previous</button><button id="next" '+(at===state.beat?"disabled":"")+'>Next →</button></div>'+(f?'<p>Wind from '+R.winds[f.air]+'</p>'+f.notes.map((n,i)=>'<div class="logrow"><b>'+(i?"Mistral":"Sirocco")+' · '+R.names[f.orders[i]]+'</b>'+n+'</div>').join(""):'<p>Both boats on the start line.</p>'));
    $("scrub").oninput=e=>{log(+e.target.value);$("scrub").focus();};
    $("prev").onclick=()=>{log(at-1);($("prev").disabled?$("next"):$("prev")).focus();};$("next").onclick=()=>{log(at+1);($("next").disabled?$("prev"):$("next")).focus();};
  }
  function desk(){
    dialog("Race desk",'<p>Reuse a chart number for the same gates and wind schedule. Restarting replaces the current race.</p><div class="tools"><label for="seed">Chart number</label><input id="seed" type="number" min="0" max="999999" step="1" value="'+seed+'"><button id="sail">Start race</button></div><h3>Race sheet</h3><p>The browser saves each choice locally. Export a race sheet to move a race between devices.</p><div class="tools"><button id="export">Export sheet</button><button id="import">Import sheet</button><input id="file" hidden type="file" accept="application/json,.json"></div><p id="deskInfo" role="status"></p>');
    $("sail").onclick=()=>{
      const n=$("seed").valueAsNumber;
      if(!Number.isInteger(n)||n<0||n>999999){$("deskInfo").textContent="Choose a whole number from 0 to 999999.";return;}
      seed=n;rounds=[];queue=[];ghost=null;ghostFrames=[];rebuild();update();close();
    };
    $("export").onclick=()=>{
      const url=URL.createObjectURL(new Blob([JSON.stringify(sheet(),null,2)],{type:"application/json"})), a=document.createElement("a");
      a.href=url;a.download="pennant-"+seed+".json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
    };
    $("import").onclick=()=>$("file").click();
    $("file").onchange=async e=>{
      const file=e.target.files[0];if(!file)return;
      try{if(file.size>32768)throw Error("File too large");restore(JSON.parse(await file.text()));update();close();}
      catch{$("deskInfo").textContent="Invalid race sheet. Your race is still open.";e.target.value="";}
    };
  }
  $("rulesOpen").onclick=rules;$("forecastOpen").onclick=forecast;$("courseOpen").onclick=desk;$("reviewOpen").onclick=()=>log();
  document.addEventListener("keydown",e=>{
    if($("dialog").open||e.ctrlKey||e.metaKey||e.altKey||e.repeat)return;
    if("1234".includes(e.key)&&e.key.length===1){e.preventDefault();pick(R.flags[+e.key-1]);}
    else if(e.key==="Enter" && (document.activeElement===document.body||document.activeElement===$("commit"))){e.preventDefault();commit();}
    else if(e.key==="Backspace"&&queue.length){e.preventDefault();queue.pop();update();}
  });
  render();
})();
