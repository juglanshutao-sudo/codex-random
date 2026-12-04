import {BELLS,PITCHES,GROVES,EMPTY,renderScore,issue,valid,equalScore,hint} from "./engine.mjs";
import {bellArt} from "./bells.mjs";
import {wildGrove,validSeed,seedCode} from "./wild.mjs";
const $=id=>document.getElementById(id);
const KEY="bell-orchard.v1";
let session={level:0, selected:0, sound:false, drafts:{}, wins:{}, wild:null, wildDrafts:{}, mode:"campaign"};
let storageOK=true;
try {
  const data=JSON.parse(localStorage.getItem(KEY));
  if(data && typeof data==="object") {
    for(const [i,g] of GROVES.entries()) {
      if(valid(data.drafts?.[i],g.n)) session.drafts[i]=data.drafts[i];
      if(valid(data.wins?.[i],g.n) && equalScore(renderScore(data.wins[i]),g.target)) session.wins[i]=data.wins[i];
    }
    if(Number.isInteger(data.level) && GROVES[data.level] && accessible(data.level)) session.level=data.level;
    if(Number.isInteger(data.selected) && BELLS[data.selected]) session.selected=data.selected;
    if(data.wildDrafts && typeof data.wildDrafts==="object") {
      for(const [key,draft] of Object.entries(data.wildDrafts)) {
        if(String(Number(key))===key && validSeed(Number(key)) && Array.isArray(draft) &&
           draft.length>=7 && draft.length<=10 && valid(draft,draft.length))session.wildDrafts[key]=draft;
      }
    }
    if(validSeed(data.wild?.seed)) {
      const spec=wildGrove(data.wild.seed);
      const draft=valid(data.wild.slots,spec.n)?data.wild.slots:Array(spec.n).fill(EMPTY);
      session.wild={seed:spec.seed,slots:draft};
      if(data.mode==="wild")session.mode="wild";
    }
    session.sound=data.sound===true;
  }
} catch { /* Storage may be unavailable or have an older, malformed value. */
  try { readDisk(); } catch {storageOK=false;}
}
function accessible(i) {return i===0 || GROVES.slice(0,i).every((g,j)=>session.wins[j]);}
function readDisk() {
  const bytes=localStorage.getItem(KEY);
  try {
    const data=JSON.parse(bytes);
    return data && typeof data==="object" && !Array.isArray(data)?data:{};
  } catch { return {}; }
}
function savedLabel() {
  $("saved").textContent=storageOK?"Saved on this device":"Playing without local storage";
}
function save(update) {
  try {
    // Only write fields owned by this action, preserving other tabs' progress.
    const latest=readDisk();
    update(latest);
    localStorage.setItem(KEY,JSON.stringify(latest));
    storageOK=true;
  } catch {storageOK=false}
  savedLabel();
}
function persistDraft() {
  if(session.mode==="wild") {
    const seed=grove.seed, draft=[...slots];
    save(latest=>{
      latest.wildDrafts={...latest.wildDrafts,[seed]:draft};
      // Another tab may now be playing a different seed.
      if(latest.wild?.seed===seed)latest.wild={seed,slots:draft};
    });
  } else {
    const i=session.level, draft=[...slots];
    save(latest=>{
      latest.drafts={...latest.drafts,[i]:draft};
      if(completed())latest.wins={...latest.wins,[i]:draft};
    });
  }
}
let grove,slots,undos=[],suggested=-1,beat=-1,timer=null,ctx=null,sequenceScore;
function tone(p,volume=.13) {
  if(!session.sound) return;
  try {
    ctx??=new AudioContext();
    if(ctx.state==="suspended") ctx.resume().catch(()=>{});
    const now=ctx.currentTime, freq=[261.63,329.63,392][p];
    for(const [ratio,gain,decay] of [[1,volume,.60],[2.38,volume*.24,.26],[3.92,volume*.11,.13]]) {
      const osc=ctx.createOscillator(), env=ctx.createGain();
      osc.frequency.value=freq*ratio;
      env.gain.setValueAtTime(.001,now);
      env.gain.exponentialRampToValueAtTime(gain,now+.008);
      env.gain.exponentialRampToValueAtTime(.001,now+decay);
      osc.connect(env).connect(ctx.destination); osc.start(); osc.stop(now+decay+.01);
      osc.onended=()=>{osc.disconnect();env.disconnect()};
    }
  } catch {session.sound=false; soundLabel();save(data=>{data.sound=false;});}
}
function status(text="",style="") {
  $("message").className="feedback "+style;
  $("message").textContent=text;
}
function soundLabel(){ $("sound").textContent=session.sound?"Sound on":"Sound off"; $("sound").setAttribute("aria-pressed",String(session.sound)); }
function loadGrove(i,{persist=true}={}) {
  stop(); session.mode="campaign";session.level=i; grove=GROVES[i];
  if(persist) {
    save(latest=>{
      const savedDraft=latest.drafts?.[i];
      const savedWin=latest.wins?.[i];
      if(valid(savedDraft,grove.n))session.drafts[i]=savedDraft;
      if(valid(savedWin,grove.n) && equalScore(renderScore(savedWin),grove.target))session.wins[i]=savedWin;
      latest.mode="campaign";latest.level=i;
    });
  }
  slots=[...(session.drafts[i]??session.wins[i]??Array(grove.n).fill(EMPTY))];
  $("chapter").textContent="GROVE "+String(i+1).padStart(2,"0")+" / "+String(GROVES.length).padStart(2,"0");
  showGrove();
}
function loadWild(seed,{fresh=false,persist=true}={}) {
  stop();grove=wildGrove(seed);session.mode="wild";
  const prior=session.wild?.seed===seed?session.wild.slots:session.wildDrafts[seed];
  let draft=!fresh && valid(prior,grove.n)?prior:Array(grove.n).fill(EMPTY);
  if(persist) {
    save(latest=>{
      const stored=latest.wildDrafts?.[seed]??(latest.wild?.seed===seed?latest.wild.slots:null);
      draft=!fresh && valid(stored,grove.n)?stored:Array(grove.n).fill(EMPTY);
      if(fresh) {
        latest.wildDrafts={...latest.wildDrafts};
        delete latest.wildDrafts[seed];
      }
      latest.mode="wild";latest.wild={seed,slots:[...draft]};
    });
  }
  session.wild={seed,slots:[...draft]};
  if(fresh)delete session.wildDrafts[seed];
  slots=[...session.wild.slots];
  $("chapter").textContent="WILD GROVE / SEED "+seedCode(seed);
  showGrove();
}
function rememberDraft() {
  if(session.mode==="wild") {
    session.wild.slots=[...slots];
    session.wildDrafts[grove.seed]=[...slots];
  }
  else session.drafts[session.level]=[...slots];
}
function showGrove() {
  undos=[]; suggested=-1;
  $("title").textContent=grove.name;
  status(); drawBells(); updateBellDetail(); draw(); savedLabel();
}
function drawBells() {
  $("bells").innerHTML=BELLS.map((b,i)=>'<button class="bell '+(session.selected===i?'selected':'')+'" data-id="'+i+'" aria-pressed="'+(session.selected===i)+'" aria-label="Choose '+b.name+', strike '+PITCHES[b.direct]+', echo '+PITCHES[b.echo]+' after '+b.delay+' beats, repeat every '+b.gap+' beats"><i class="rope"></i>'+bellArt(b,i)+'<span class="tab"><span class="name"><span class="selected-mark">✓ </span>'+b.name+'</span><span class="rule">'+PITCHES[b.direct]+' → '+PITCHES[b.echo]+' (+'+b.delay+')</span></span></button>').join("");
}
function updateBellDetail() {
  const bell=BELLS[session.selected];
  $("bell-detail").textContent=bell.name+" · "+PITCHES[bell.direct]+" on strike, "+PITCHES[bell.echo]+" "+bell.delay+" beat"+(bell.delay===1?"":"s")+" later · repeat every "+bell.gap+" beats";
}
function chooseBell(i) {
  session.selected=i;updateBellDetail();
  for(const button of $("bells").children) {
    const selected=Number(button.dataset.id)===i;
    button.classList.toggle("selected",selected);button.setAttribute("aria-pressed",String(selected));
  }
  const b=BELLS[i];
  status(b.name+" plays "+PITCHES[b.direct]+" now, then "+PITCHES[b.echo]+" after "+b.delay+" beat"+(b.delay===1?"":"s")+". Repeat every "+b.gap+" beats.");
  tone(b.direct);save(data=>{data.selected=i;});
}
function noteMarks(actual,wanted) {
  let html="";
  for(let j=0;j<Math.max(actual,wanted);j++){
    const type=j<actual && j<wanted?"complete":j<actual?"over":"needed";
    html+='<i class="note '+type+'" aria-hidden="true"></i>';
  }
  return html||'<i class="empty" aria-hidden="true"></i>';
}
function makeRow(label,cls,body) {
  return '<div class="gridrow '+cls+'"><span class="rowlabel">'+label+'</span>'+body+'</div>';
}
function completed(){return equalScore(renderScore(slots),grove.target)}
function draw() {
  const grid=$("grid"); const score=renderScore(slots);
  grid.style.setProperty("--n",grove.n);
  grid.innerHTML=makeRow("BEAT","beats",slots.map((_,i)=>'<span class="beat" data-t="'+i+'">'+String(i+1).padStart(2,"0")+'</span>').join(""))+
    [2,1,0].map(p=>makeRow(PITCHES[p],"pitch "+(p===0?"end":""),slots.map((_,t)=>{
      const actual=score[p][t],goal=grove.target[p][t];
      return '<div class="cell" role="img" data-t="'+t+'" aria-label="Pitch '+PITCHES[p]+', beat '+(t+1)+': '+actual+' of '+goal+'">'+noteMarks(actual,goal)+'</div>';
    }).join(""))).join("")+
    makeRow("Strike","slots",slots.map((b,t)=>{
      const bell=BELLS[b], label=bell?bell.name:"Empty";
      return '<button class="slot '+(bell?"has":"blank")+(suggested===t?" hinted":"")+'" data-t="'+t+'" data-bell="'+b+'" aria-label="Beat '+(t+1)+', '+label+'">'+(bell?'<span class="full">'+bell.name+'</span><span class="compact">'+bell.symbol+'</span>':'+')+'</button>';
    }).join(""));
  $("undo").disabled=undos.length===0;
  const count=slots.filter(b=>b!==EMPTY).length;
  const total=grove.target.flat().reduce((a,b)=>a+b,0);
  let matched=0;
  for(let p=0;p<3;p++) for(let t=0;t<grove.n;t++) matched+=Math.min(score[p][t],grove.target[p][t]);
  $("score-progress").textContent=count+" of "+grove.rings+" target strikes · "+matched+" of "+total+" notes matched";
  $("tally").textContent=grove.n+" beats";
  const solved=completed();
  $("hint").disabled=solved;
  $("continue").replaceChildren();
  if(solved) {
    const wild=session.mode==="wild";
    if(!wild)session.wins[session.level]=[...slots];
    status(wild?"Score matched. Wild seed "+seedCode(grove.seed)+" solved.":"Score matched. "+(session.level===GROVES.length-1?"All six groves complete.":"The next grove is open."),"win");
    const next=document.createElement("button");next.className="next";
    next.textContent=wild?"Replay this seed":session.level===GROVES.length-1?"View completed groves":"Next grove →";
    next.onclick=()=>wild?loadWild(grove.seed,{fresh:true}):session.level===GROVES.length-1?openGroves():loadGrove(session.level+1);
    $("continue").append(next);
  }
  paintBeat();
}
function change(t,remove=false) {
  stop();
  const old=slots[t],id=remove || old===session.selected?EMPTY:session.selected;
  if(old===id) return;
  const problem=issue(slots,t,id);
  if(problem) {status(problem,"alert");return;}
  undos.push([...slots]);slots[t]=id;suggested=-1;
  rememberDraft();
  status((id===EMPTY?"Removed "+BELLS[old].name:"Placed "+BELLS[id].name)+" on beat "+(t+1)+".");
  if(id!==EMPTY)tone(BELLS[id].direct);
  draw();persistDraft();
}
function undo() {
  if(!undos.length)return;
  stop();slots=undos.pop();rememberDraft();suggested=-1;
  status("Undid the last edit.");draw();persistDraft();
}
function showHint() {
  stop();const next=hint(grove.target,slots);
  if(!next)return;
  suggested=next.t;draw();
  status(next.id===EMPTY?"Clear "+BELLS[slots[next.t]].name+" on beat "+(next.t+1)+" to make room for a solution.":"Place "+BELLS[next.id].name+" on beat "+(next.t+1)+". Its echo lands on beat "+(next.t+BELLS[next.id].delay+1)+".");
}
function paintBeat() {
  for(const el of $("grid").querySelectorAll("[data-t]")) {
    el.classList.toggle("playing-beat",Number(el.dataset.t)===beat);
  }
  for(const btn of $("bells").children) btn.classList.toggle("playing",beat>=0&&Number(btn.dataset.id)===slots[beat]);
}
function stop() {
  clearTimeout(timer);timer=null;beat=-1;paintBeat();
  $("play").innerHTML='<span class="play-icon" aria-hidden="true"></span> Play score';
}
function play() {
  if(timer!==null){stop();return;}
  sequenceScore=renderScore(slots);beat=0;
  $("play").innerHTML='<span aria-hidden="true">■</span> Stop';
  const tick=()=>{
    if(beat>=grove.n){stop();return;}
    paintBeat();
    for(let p=0;p<3;p++) if(sequenceScore[p][beat])tone(p,.12*sequenceScore[p][beat]);
    timer=setTimeout(()=>{beat++;tick()},420);
  };tick();
}
function openDialog(label,body) {
  stop();$("dialog-label").textContent=label;$("dialog-content").innerHTML=body;
  if(!$("panel").open)$("panel").showModal();
}
function openGroves() {
  const list=GROVES.map((g,i)=>'<button class="choose-grove" data-level="'+i+'" '+(accessible(i)?"":"disabled")+'><span>'+String(i+1).padStart(2,"0")+' · '+g.name+'</span><small>'+(session.wins[i]?"Matched ✓":session.mode==="campaign"&&i===session.level?"Current":accessible(i)?"Open":"Locked")+'</small></button>').join("");
  const seed=session.wild?.seed??1;
  const form='<section class="wild-panel"><h3>Wild groves</h3><p>Enter a seed to play the same echo puzzle again. A new seed starts another score.</p><form id="wild-form"><label for="seed">Seed (1–999999)</label><div class="seed-row"><input id="seed" name="seed" inputmode="numeric" pattern="[0-9]{1,6}" maxlength="6" required value="'+seedCode(seed)+'"><button class="dialog-action" type="submit">Open seed</button><button type="button" class="choose-grove" id="new-seed">Random</button></div><span id="seed-error" role="status"></span></form></section>';
  openDialog("ORCHARD ATLAS","<h2>The six groves</h2><div class='grove-list'>"+list+"</div>"+form);
  const openSeed=value=>{
    if(!validSeed(value)){$("seed-error").textContent="Enter a number from 1 to 999999.";$("seed").focus();return;}
    $("panel").close();loadWild(value);
  };
  $("wild-form").onsubmit=e=>{e.preventDefault();openSeed(Number($("seed").value));};
  $("new-seed").onclick=()=>openSeed(1+Math.floor(Math.random()*999999));
}
function openGuide() {
  openDialog("FIELD GUIDE",'<h2>How to play</h2><p>Match every target ring on the score. A bell strikes immediately, then echoes on another pitch a few beats later.</p><ol><li>Choose a hanging bell.</li><li>Tap a + in the strike row to schedule it. Tap the same bell again in its beat to clear it.</li><li>Fill every ring and remove extra notes. Two rings in a cell need two sounds at once.</li></ol><div class="guide-bells">'+BELLS.map(b=>'<p><b>'+b.name+'</b> · '+PITCHES[b.direct]+' now → '+PITCHES[b.echo]+' after '+b.delay+' beat'+(b.delay===1?"":"s")+' · repeat every '+b.gap+'</p>').join("")+'</div><p>Only one strike fits on each beat. Leave room for the echo before the final beat ends.</p><p><b>Keyboard</b> · 1–3 choose a bell. Tab to a beat, use ← / → to move, Enter to place, Delete to clear. U undoes an edit.</p>');
}
$("bells").onclick=e=>{const b=e.target.closest("button");if(b)chooseBell(Number(b.dataset.id));};
$("grid").onclick=e=>{const b=e.target.closest(".slot");if(b){const t=Number(b.dataset.t);change(t);$("grid").querySelector('.slot[data-t="'+t+'"]').focus({preventScroll:true});}};
$("undo").onclick=undo;$("hint").onclick=showHint;$("play").onclick=play;
$("sound").onclick=()=>{session.sound=!session.sound;soundLabel();save(data=>{data.sound=session.sound;});if(session.sound)tone(1)};
$("groves").onclick=openGroves;$("guide").onclick=openGuide;$("close").onclick=()=>$("panel").close();
$("panel").onclick=e=>{const b=e.target.closest("[data-level]");if(b){$("panel").close();loadGrove(Number(b.dataset.level));}};
window.addEventListener("keydown",e=>{
  if($("panel").open||e.ctrlKey||e.altKey||e.metaKey||e.repeat)return;
  if(["1","2","3"].includes(e.key)){e.preventDefault();chooseBell(Number(e.key)-1);return;}
  if(e.key.toLowerCase()==="u"){e.preventDefault();undo();return;}
  const b=e.target.closest?.(".slot");if(!b)return;
  let t=Number(b.dataset.t);
  if(e.key==="ArrowLeft"||e.key==="ArrowRight"){e.preventDefault();t=Math.max(0,Math.min(grove.n-1,t+(e.key==="ArrowLeft"?-1:1)));}
  else if(e.key==="Delete"||e.key==="Backspace"){e.preventDefault();change(t,true);}
  else return;
  $("grid").querySelector('.slot[data-t="'+t+'"]').focus({preventScroll:true});
});
document.addEventListener("visibilitychange",()=>{if(document.hidden)stop()});
soundLabel();
if(session.mode==="wild")loadWild(session.wild.seed,{persist:false});else loadGrove(session.level,{persist:false});
