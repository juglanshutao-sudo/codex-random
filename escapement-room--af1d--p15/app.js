(() => {
  "use strict";
  const {levels, normalize, simulate, judge, locateMismatch} = window.Escapement;
  const $ = id => document.getElementById(id);
  const KEY = "escapement-room:v1";
  const roman = ["I","II","III","IV","V"];
  const names = ["Brass", "Silver"];
  const storage = {available:true};
  let data;
  try { data = JSON.parse(localStorage.getItem(KEY)); } catch (_) { data = null; }
  if (!data || typeof data !== "object" || Array.isArray(data)) data = {};
  for (const k of ["best","setups","cursors","lastRuns","visited"]) {
    if (!Array.isArray(data[k])) data[k] = [];
  }
  function starsAt(i) {
    const val = data.best[i];
    return Number.isInteger(val) && val >= 1 && val <= 3 ? val : 0;
  }
  function openCount() {
    let n=1;
    while (n < levels.length && starsAt(n-1)) n++;
    return n;
  }
  // Later stars only count if all preceding movements were completed.
  const reachable = openCount();
  data.best = levels.map((_, i) => i < reachable ? starsAt(i) : 0);
  let index = Number.isInteger(data.level) && data.level >= 0 && data.level < openCount() ? data.level : 0;
  let level, cfg, run, cursor=0, visited=0, voice=0, timer=null, reviewing=false;
  let signalPart="drive", compareRoutes=false, diagnosis=null;
  let sound = data.sound === true, audio=null, verdictKey=null;
  function save() {
    data.level=index; data.sound=sound;
    if (!reviewing) {
      data.setups[index]=cfg; data.cursors[index]=cursor; data.visited[index]=visited;
    }
    try { localStorage.setItem(KEY, JSON.stringify(data)); } catch (_) {
      storage.available=false;
      $("saved").textContent="Device storage unavailable · session only";
    }
  }
  function pause() { if (timer !== null) clearInterval(timer); timer=null; }
  function bounded(n, max) { return Number.isInteger(n) ? Math.min(max,Math.max(0,n)) : 0; }
  function load(i, focus=false) {
    pause(); index=i; level=levels[i]; reviewing=false; voice=0;
    cfg=normalize(level,data.setups[index]); run=simulate(level,cfg);
    visited=bounded(data.visited[i],level.ticks); cursor=bounded(data.cursors[i],visited);
    $("chapter").textContent="Movement "+roman[index]+" / "+roman[levels.length-1]+"   ·   "+level.topic;
    $("title").textContent=level.title; $("brief").textContent=level.brief;
    $("duration").textContent=level.ticks+" beats";
    $("goals").innerHTML=level.goals.map((g,i)=>{
      const val=g.early===g.due?String(g.due):g.early+"–"+g.due;
      return '<span class="goal-chip '+(g.bell==="B"?"b":"")+'" aria-label="Stroke '+(i+1)+', '+(g.bell==="A"?"brass":"silver")+', beat '+val+'"><span class="symbol" aria-hidden="true">'+(g.bell==="A"?"◆":"●")+'</span>'+g.bell+' '+val+'</span>';
    }).join("");
    signalPart="drive";compareRoutes=false;diagnosis=null;
    $("inspect-voice").replaceChildren(...level.wheels.map((_,i)=>new Option(names[i],i)));
    $("inspect-voice").disabled=level.wheels.length===1;
    buildTrace(); buildSettings(); update(); save();
    if (focus) { $("title").setAttribute("tabindex","-1"); $("title").focus(); }
  }
  function button(text, attrs={}) {
    const b=document.createElement("button"); b.textContent=text;
    for (const [k,v] of Object.entries(attrs)) b.setAttribute(k,String(v));
    return b;
  }
  function newSetting(label) {
    const field = document.createElement("div"); field.className="setting";
    const name = document.createElement("span"); name.className="key-label"; name.textContent=label;
    field.append(name); $("settings").append(field); return field;
  }
  function choice(field,label,items,value,format,change) {
    const group=document.createElement("div"); group.className="choices";
    group.setAttribute("role","group"); group.setAttribute("aria-label",label);
    for (const option of items) {
      const id = "opt-"+label.replaceAll(" ","-")+"-"+option;
      const b=button(format(option),{id,"aria-pressed":value===option}); b.disabled=reviewing;
      b.onclick=()=>{if(option===value)return; pause(); change(option); cursor=visited=0;diagnosis=null;compareRoutes=false;
        run=simulate(level,cfg); buildSettings(); update(); save(); $(id)?.focus();};
      group.append(b);
    }
    field.append(group);
  }
  function buildSettings() {
    const w=level.wheels[voice];
    $("voice-tabs").replaceChildren();
    if (level.wheels.length>1) names.forEach((n,i)=>{
      const b=button(n,{"aria-pressed":i===voice,"aria-label":"Inspect "+n.toLowerCase()+" train",id:"tab"+i});
      b.onclick=()=>{voice=i;buildSettings();update();$("tab"+i).focus();}; $("voice-tabs").append(b);
    });
    $("settings").replaceChildren();
    const field=newSetting("Pulses per turn");
    if(w.ratios.length===1) field.insertAdjacentHTML("beforeend",'<span class="fixed">'+w.ratios[0]+' · fixed wheel</span>');
    else choice(field,"Wheel ratio",w.ratios,cfg.ratios[voice],r=>"÷ "+r,r=>cfg.ratios[voice]=r);
    if (w.mask.length>1) {
      const g=newSetting("Pawl phase");
      if (w.phases.length>1) choice(g,"Pawl phase",w.phases,cfg.phases[voice],p=>"+"+p,p=>cfg.phases[voice]=p);
      const pattern=Array.from(w.mask,(_,i)=>w.mask[(i+cfg.phases[voice])%w.mask.length]==="1"?"●":"×");
      const description=document.createElement("small");description.className="fixed";
      description.textContent="From beat 1: "+pattern.join(" ")+"  (● open, × shut)";g.append(description);
    }
    if(voice===1 && level.routes.length>1) {
      choice(newSetting("Silver input"),"Silver source",level.routes,cfg.route,
        s=>s==="master"?"Master pulse":"Brass output",r=>cfg.route=r);
    }
    $("drawing").innerHTML=window.MovementDrawing.render(voice,cfg.route);
    $("view-label").textContent=names[voice]+" train / "+(voice?"B":"A");
  }
  let rows=[];
  function buildTrace() {
    rows=[{key:"beat",label:"Beat"},{key:"target",label:"Score"}];
    level.wheels.forEach((_,i)=>rows.push({key:i?"B":"A",label:names[i]}));
    const grid=$("trace-grid"); grid.replaceChildren(); grid.style.setProperty("--ticks",level.ticks);
    rows.forEach(row=>{
      const title=document.createElement("div");title.className="trace-key";title.textContent=row.label;grid.append(title);
      for(let t=1;t<=level.ticks;t++) {
        const c=row.key==="beat"?button(String(t).padStart(2,"0")):document.createElement("span");
        c.className="cell";c.id="cell-"+row.key+"-"+t;
        if(row.key==="beat") c.onclick=()=>{if(t>visited)return;pause();cursor=t;unlockAudio();chime();update();save();};
        if(row.key==="target") {
          const ends=level.goals.filter(g=>g.due===t).map(g=>g.bell);
          const early=level.goals.filter(g=>g.early<=t && t<g.due).map(g=>g.bell);
          c.textContent=ends.join("")||(early.length?"·":"");
          c.dataset.goal=ends.length||early.length?"1":"";
          c.title=ends.length?"Due: "+ends.join(" + "):early.length?"Open window: "+early.join(" + "):"";
        }
        grid.append(c);
      }
    });
  }
  function describe(s) {
    if (!s.input) return "No input";
    if (s.strike) return "Bell struck";
    if (s.release) return "Pawl blocked";
    return "Wheel counting";
  }
  function eventsSoFar() { return run.events.filter(e=>e.tick<=cursor); }
  function followCursor() {
    const viewport=document.querySelector(".trace-scroll");
    if(cursor>0 && viewport.scrollWidth>viewport.clientWidth) {
      const box=$("cell-beat-"+cursor).getBoundingClientRect(), bounds=viewport.getBoundingClientRect();
      const labelWidth=$("trace-grid").firstElementChild.offsetWidth;
      if(box.right>bounds.right) viewport.scrollLeft+=Math.ceil(box.right-bounds.right);
      else if(box.left<bounds.left+labelWidth) viewport.scrollLeft-=Math.ceil(bounds.left+labelWidth-box.left);
    } else if(cursor===0) viewport.scrollLeft=0;
  }
  function update() {
    const frame=cursor?run.frames[cursor-1].stages[voice]:null;
    window.MovementDrawing.pose(frame,cursor,cfg.ratios[voice]);
    $("stage-state").textContent=frame?describe(frame):"At rest";
    document.querySelector(".strip").dataset.active=!!frame?.strike;
    $("counts").textContent="Wheel "+(frame?.count||0)%cfg.ratios[voice]+" / "+cfg.ratios[voice]+" pulses";
    $("counter").textContent="BEAT "+String(cursor).padStart(2,"0")+" / "+String(level.ticks).padStart(2,"0");
    $("run").textContent=timer?"Pause":reviewing?(cursor===level.ticks?"Return to settings":"Play replay"):(cursor===level.ticks?"Run again":cursor?"Resume":"Run movement");
    $("run").dataset.playing=timer!==null;
    $("step").disabled=cursor===level.ticks;
    $("rewind").disabled=cursor===0 && !reviewing;
    $("rewind").textContent=reviewing?"Exit replay":"Rewind";
    $("replay").disabled=!data.lastRuns[index]||reviewing;
    const heard=eventsSoFar();
    [...$("goals").children].forEach((chip,i)=>{
      const e=heard[i],g=level.goals[i];
      chip.classList.toggle("complete",!!e && e.bell===g.bell && e.tick>=g.early && e.tick<=g.due);
    });
    rows.forEach(row=>{
      for(let t=1;t<=level.ticks;t++) {
        const c=$("cell-"+row.key+"-"+t);
        const base="cell"+(t===cursor?" cursor":"")+(t<cursor?" past":"");
        if(row.key==="beat") {
          c.className=base+" tick-btn";c.disabled=t>visited;c.setAttribute("aria-label","Inspect beat "+t);
        } else if(row.key==="target") c.className=base+(c.dataset.goal?" goal due":"");
        else {
          const st=run.frames[t-1].stages[row.key==="A"?0:1], visible=t<=cursor;
          c.className=base+(visible?(st.strike?" hit":st.release?" block":" station"):"");
          c.textContent=!visible?"":st.strike?(row.key==="A"?"◆":"●"):st.release?"×":st.input?"·":"–";
          c.title=visible?row.label+" · "+describe(st):"";
        }
      }
    });
    followCursor();
    const traceText=cursor?run.frames[cursor-1].stages.map((s,i)=>names[i]+": "+describe(s).toLowerCase()).join(" · "):"Step through the train or run it to record each beat.";
    $("readout").textContent=(reviewing?"Saved replay · ":"")+traceText;
    $("progress").textContent=data.best.slice(0,levels.length).filter((_,i)=>starsAt(i)>0).length+" of "+levels.length+" movements tuned";
    $("sound").textContent=sound?"Sound on":"Sound off";$("sound").setAttribute("aria-pressed",String(sound));
    verdict();updateInspection();
  }
  function verdict() {
    const v=$("verdict");
    if (cursor!==level.ticks) { v.replaceChildren();v.className="";verdictKey=null;return; }
    const key=[index,reviewing,cfg.route,...cfg.ratios,...cfg.phases].join("|");
    if(verdictKey===key)return;
    verdictKey=key;
    const result=judge(level.goals,run.events);
    const head=document.createElement("b"), note=document.createElement("span"), message=document.createElement("div");
    v.className=result.stars?"success":"";
    if(result.stars) {
      head.textContent=(reviewing?"Recorded performance":"Movement tuned")+" · "+"★".repeat(result.stars)+"☆".repeat(3-result.stars);
      note.textContent=result.stars===3?"Every chime landed on its target beat.":"The sequence fits. Aim for the last beat of each window to earn three stars.";
    } else {
      const g=level.goals[result.at],e=run.events[result.at];
      const want=g?g.bell+" at "+(g.early===g.due?g.due:g.early+"–"+g.due):"silence";
      const got=e?e.bell+" at "+e.tick:"silence";
      head.textContent="Stroke "+(result.at+1)+" · "+({missing:"missing chime",extra:"extra chime",bell:"wrong bell",early:"too early",late:"too late"})[result.reason];
      note.textContent="Score calls for "+want+". Recorded "+got+".";
    }
    message.append(head,note);v.replaceChildren(message);
    if(!result.stars) {
      const jump=button("Locate mismatch",{id:"locate"});
      jump.onclick=inspectMismatch;v.append(jump);
    }
    if(result.stars&&!reviewing) {
      const more=index+1<levels.length, b=button(more?"Next movement →":"View movements");
      b.className="primary";b.id="next";b.onclick=()=>more?load(index+1,true):library();v.append(b);
    }
  }
  function inspectMismatch() {
    const found=locateMismatch(level,cfg,run);
    if(!found)return;
    pause();cursor=found.tick;voice=found.voice;signalPart=found.stage;diagnosis=found;
    compareRoutes=false;$("inspection").open=true;
    buildSettings();update();save();$("signal-"+signalPart).focus();
  }
  function routeName(route) { return route==="brass"?"Brass output":"Master pulse"; }
  function updateInspection() {
    if(!$("inspection").open)return;
    const s=cursor?run.frames[cursor-1].stages[voice]:null;
    const w=level.wheels[voice],r=cfg.ratios[voice];
    const src=voice===1?cfg.route:"master";
    $("inspect-voice").value=voice;
    const values=s?{drive:s.input?"Pulse received":"No pulse",wheel:s.release?"Released":"Held",pawl:s.open?"Open":"Shut",bell:s.strike?"Struck":"Silent"}:{};
    document.querySelectorAll(".signal button").forEach(b=>{
      b.setAttribute("aria-pressed",String(b.dataset.part===signalPart));
      b.querySelector("span").textContent=values[b.dataset.part]||"At rest";
    });
    const detail=$("signal-detail");
    if(!s)detail.textContent="Record a beat to inspect its input, wheel release, pawl and bell.";
    else if(signalPart==="drive") {
      detail.textContent=routeName(src)+(s.input?" supplied one pulse":" supplied no pulse")+" on beat "+cursor+".";
      if(src==="brass")detail.textContent+=" Brass train on this beat: "+describe(run.frames[cursor-1].stages[0]).toLowerCase()+".";
    } else if(signalPart==="wheel") {
      detail.textContent=s.count+" cumulative input"+(s.count===1?"":"s")+" at ÷"+r+". "+
        (s.release?"A full turn released a pulse.":!s.input?"Without a new input the wheel held its position.":(r-s.count%r)+" more input"+(r-s.count%r===1?"":"s")+" needed for the next release.");
    } else if(signalPart==="pawl") {
      detail.textContent="Slot "+(s.slot+1)+" of "+w.mask.length+" was "+(s.open?"open":"shut")+" on master beat "+cursor+". "+
        (!s.release?"No wheel release reached this pawl.":s.open?"The release passed through.":"The pawl blocked the release.");
    } else detail.textContent=names[voice]+" "+(s.strike?"rang when the release passed an open pawl.":!s.input?"stayed silent because the wheel received no input.":!s.release?"stayed silent because the wheel had no release.":"stayed silent because the pawl blocked the release.");
    const diagnostic=diagnosis && cursor===diagnosis.tick && voice===diagnosis.voice;
    $("diagnosis").hidden=!diagnostic;
    if(diagnostic) {
      const focus={drive:"input source",wheel:"wheel",pawl:"pawl",bell:"bell output"}[diagnosis.stage];
      const what=diagnosis.missingAtDeadline?"missed its deadline":"diverged from the score";
      $("diagnosis").textContent="Stroke "+diagnosis.stroke+" "+what+". Inspect the "+focus+" on beat "+cursor+".";
    }
    $("find-mismatch").hidden=visited!==level.ticks||!!judge(level.goals,run.events).stars;
    $("upstream").hidden=!s||src!=="brass";
    const canCompare=s && voice===1 && level.routes.length>1;
    $("compare").hidden=!canCompare;
    const showComparison=!!canCompare && compareRoutes;
    $("compare").setAttribute("aria-expanded",String(showComparison));
    $("route-comparison").hidden=!showComparison;
    if(showComparison) {
      $("route-comparison").replaceChildren();
      for(const route of level.routes) {
        const current=route===cfg.route;
        const state=current?s:simulate(level,{...cfg,route}).frames[cursor-1].stages[voice];
        const line=document.createElement("p"),label=document.createElement("strong");
        label.textContent=routeName(route)+(current?" (as set)":" (alternative)");
        line.append(label," · "+state.count+" total input"+(state.count===1?"":"s")+" · "+describe(state).toLowerCase());
        $("route-comparison").append(line);
      }
    }
  }
  $("inspection").addEventListener("toggle",updateInspection);
  $("inspect-voice").onchange=e=>{voice=Number(e.target.value);buildSettings();update();};
  document.querySelectorAll(".signal button").forEach(b=>{b.onclick=()=>{signalPart=b.dataset.part;updateInspection();};});
  $("find-mismatch").onclick=inspectMismatch;
  $("upstream").onclick=()=>{
    voice=0;const upstream=run.frames[cursor-1].stages[0];
    signalPart=!upstream.release?"wheel":!upstream.open?"pawl":"bell";
    buildSettings();update();$("signal-"+signalPart).focus();
  };
  $("compare").onclick=()=>{compareRoutes=!compareRoutes;updateInspection();};
  function chime() {
    if(!sound||!audio)return;
    const bells=run.events.filter(e=>e.tick===cursor);
    for(const e of bells) {
      const now=audio.currentTime;
      for(const [multiple,volume] of [[1,.065],[2.7,.019]]) {
        const o=audio.createOscillator(),g=audio.createGain();o.frequency.value=(e.bell==="A"?466:698)*multiple;
        g.gain.setValueAtTime(volume,now);g.gain.exponentialRampToValueAtTime(.0001,now+.5);
        o.connect(g);g.connect(audio.destination);o.start(now);o.stop(now+.52);
      }
    }
  }
  function unlockAudio() {
    if(!sound)return;
    try{if(!audio) audio=new (window.AudioContext||window.webkitAudioContext)();if(audio.state==="suspended")audio.resume().catch(()=>{});}catch(_){}
  }
  function advance() {
    if(cursor>=level.ticks)return;
    const steppingWithFocus=document.activeElement===$("step");
    cursor++;visited=Math.max(visited,cursor);chime();
    if(cursor===level.ticks) {
      pause();
      if(!reviewing) {
        data.best[index]=Math.max(starsAt(index),judge(level.goals,run.events).stars);
        data.lastRuns[index]=normalize(level,cfg);
      }
    }
    update();save();
    if (cursor===level.ticks && steppingWithFocus) ($("next")||$("run")).focus();
  }
  function play() { unlockAudio();timer=setInterval(advance,270);update(); }
  function leaveReplay() { load(index); }
  $("run").onclick=()=>{
    if(timer){pause();update();return;}
    if(cursor===level.ticks && reviewing){leaveReplay();return;}
    if(cursor===level.ticks) cursor=0;
    play();save();
  };
  $("step").onclick=()=>{pause();unlockAudio();advance();};
  $("rewind").onclick=()=>{if(reviewing){leaveReplay();return;}pause();cursor=0;update();save();};
  $("replay").onclick=()=>{
    if(!data.lastRuns[index])return;
    pause();save();reviewing=true;cfg=normalize(level,data.lastRuns[index]);run=simulate(level,cfg);
    cursor=0;visited=level.ticks;buildSettings();play();
  };
  $("sound").onclick=()=>{sound=!sound;unlockAudio();update();save();};
  function dialog(title) {
    pause();update();$("dialog-title").textContent=title;$("dialog-content").replaceChildren();$("dialog").showModal();
    return $("dialog-content");
  }
  function library() {
    const el=dialog("Movements");
    levels.forEach((l,i)=>{
      const b=button("");b.className="movement";b.disabled=i>=openCount();b.dataset.level=i;
      const stars=starsAt(i);
      b.innerHTML='<small>'+roman[i]+'</small><b>'+l.title+'</b><em>'+(b.disabled?"Locked":stars?"★".repeat(stars)+"☆".repeat(3-stars):i===index?"Current":"Open")+'</em>';
      b.onclick=()=>{$("dialog").close();load(i,true);};el.append(b);
    });
  }
  $("library").onclick=library;
  $("guide").onclick=()=>{
    const el=dialog("Field guide");el.innerHTML='<div class="guide"><h3>Reading the train</h3><p>Each beat advances the master spring once. A ÷3 wheel releases on its third, sixth and ninth input. A pawl can block a release. Its slots follow master beats, even when its wheel receives no input.</p><p>Brass is A (◆), silver is B (●). A silver wheel fed by brass only counts strikes that pass the brass pawl. When both ring together, brass is scored first.</p><h3>Reading the strip</h3><p>In the score row a dot opens a timing window and a letter marks its deadline. In the bell rows, ◆ and ● mark strikes, × marks a blocked release, · marks a counted input and – marks no input. Select a recorded beat to inspect the train.</p><h3>Scoring</h3><p>Play every stroke in order with no extra chime. A correct sequence earns one star, all strokes within one beat of their deadlines earn two, and hitting every deadline earns three.</p><h3>This movement</h3><p>'+level.hint+'</p></div>';
  };
  $("close").onclick=()=>$("dialog").close();
  document.addEventListener("visibilitychange",()=>{if(document.hidden && timer){pause();update();save();}});
  load(index);
  if (window.ResizeObserver) new ResizeObserver(followCursor).observe(document.querySelector(".trace-scroll"));
  else window.addEventListener("resize",followCursor);
})();
