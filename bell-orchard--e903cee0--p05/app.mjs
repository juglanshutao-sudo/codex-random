import {BELLS,PITCHES,GROVES,EMPTY,renderScore,issue,valid,equalScore,hint} from "./engine.mjs";
import {bellArt} from "./bells.mjs";
const $=id=>document.getElementById(id);
const KEY="bell-orchard.v1";
let session={level:0, selected:0, sound:false, drafts:{}, wins:{}};
let storageOK=true;
try {
  const data=JSON.parse(localStorage.getItem(KEY));
  if(data && typeof data==="object") {
    for(const [i,g] of GROVES.entries()) {
      if(valid(data.drafts?.[i],g.n)) session.drafts[i]=data.drafts[i];
      if(valid(data.wins?.[i],g.n) && equalScore(renderScore(data.wins[i]),g.target)) session.wins[i]=data.wins[i];
    }
    if(Number.isInteger(data.level) && GROVES[data.level] && accessible(data.level)) session.level=data.level;
    if(BELLS[data.selected]) session.selected=data.selected;
    session.sound=data.sound===true;
  }
} catch { /* Storage may be unavailable or have an older, malformed value. */ }
function accessible(i) {return i===0 || GROVES.slice(0,i).every((g,j)=>session.wins[j]);}
function save() {
  try { localStorage.setItem(KEY,JSON.stringify(session)); }
  catch {storageOK=false}
  $("saved").textContent=storageOK?"Saved on this device":"Playing without local storage";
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
  } catch {session.sound=false; soundLabel();save();}
}
function status(text="",style="") {
  $("message").className="feedback "+style;
  $("message").textContent=text;
}
function soundLabel(){ $("sound").textContent=session.sound?"Sound on":"Sound off"; $("sound").setAttribute("aria-pressed",String(session.sound)); }
function loadGrove(i) {
  stop(); session.level=i; grove=GROVES[i];
  slots=[...(session.drafts[i]??session.wins[i]??Array(grove.n).fill(EMPTY))]; undos=[]; suggested=-1;
  $("chapter").textContent="GROVE "+String(i+1).padStart(2,"0")+" / "+String(GROVES.length).padStart(2,"0");
  $("title").textContent=grove.name;
  status(); drawBells(); draw(); save();
}
function drawBells() {
  $("bells").innerHTML=BELLS.map((b,i)=>'<button class="bell '+(session.selected===i?'selected':'')+'" data-id="'+i+'" aria-pressed="'+(session.selected===i)+'" aria-label="Choose '+b.name+', strike '+PITCHES[b.direct]+', echo '+PITCHES[b.echo]+' after '+b.delay+' beats, repeat every '+b.gap+' beats"><i class="rope"></i>'+bellArt(b,i)+'<span class="tab"><span class="name"><span class="selected-mark">✓ </span>'+b.name+'</span><span class="rule">'+PITCHES[b.direct]+' → '+PITCHES[b.echo]+' (+'+b.delay+')</span></span></button>').join("");
}
function chooseBell(i) {
  session.selected=i;
  for(const button of $("bells").children) {
    const selected=Number(button.dataset.id)===i;
    button.classList.toggle("selected",selected);button.setAttribute("aria-pressed",String(selected));
  }
  const b=BELLS[i];
  status(b.name+" plays "+PITCHES[b.direct]+" now, then "+PITCHES[b.echo]+" after "+b.delay+" beat"+(b.delay===1?"":"s")+". Repeat every "+b.gap+" beats.");
  tone(b.direct);save();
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
  $("tally").textContent=grove.n+" beats · "+count+" / "+grove.rings+" strikes · "+matched+" / "+total+" notes matched";
  const solved=completed();
  $("hint").disabled=solved;
  $("continue").replaceChildren();
  if(solved) {
    session.wins[session.level]=[...slots];
    status("Score matched. "+(session.level===GROVES.length-1?"All six groves complete.":"The next grove is open."),"win");
    const next=document.createElement("button");next.className="next";
    next.textContent=session.level===GROVES.length-1?"View completed groves":"Next grove →";
    next.onclick=()=>session.level===GROVES.length-1?openGroves():loadGrove(session.level+1);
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
  session.drafts[session.level]=[...slots];
  status((id===EMPTY?"Removed "+BELLS[old].name:"Placed "+BELLS[id].name)+" on beat "+(t+1)+".");
  if(id!==EMPTY)tone(BELLS[id].direct);
  draw();save();
}
function undo() {
  if(!undos.length)return;
  stop();slots=undos.pop();session.drafts[session.level]=[...slots];suggested=-1;
  status("Undid the last edit.");draw();save();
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
  $("play").innerHTML='<span aria-hidden="true">▶</span> Play score';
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
  const list=GROVES.map((g,i)=>'<button class="choose-grove" data-level="'+i+'" '+(accessible(i)?"":"disabled")+'><span>'+String(i+1).padStart(2,"0")+' · '+g.name+'</span><small>'+(session.wins[i]?"Matched ✓":i===session.level?"Current":accessible(i)?"Open":"Locked")+'</small></button>').join("");
  openDialog("ORCHARD ATLAS","<h2>The six groves</h2><div class='grove-list'>"+list+"</div>");
}
function openGuide() {
  openDialog("FIELD GUIDE",'<h2>How to play</h2><p>Match every target ring on the score. A bell strikes immediately, then echoes on another pitch a few beats later.</p><ol><li>Choose a hanging bell.</li><li>Tap a + in the strike row to schedule it. Tap the same bell again in its beat to clear it.</li><li>Fill every ring and remove extra notes. Two rings in a cell need two sounds at once.</li></ol><div class="guide-bells">'+BELLS.map(b=>'<p><b>'+b.name+'</b> · '+PITCHES[b.direct]+' now → '+PITCHES[b.echo]+' after '+b.delay+' beat'+(b.delay===1?"":"s")+' · repeat every '+b.gap+'</p>').join("")+'</div><p>Only one strike fits on each beat. Leave room for the echo before the final beat ends.</p><p><b>Keyboard</b> · 1–3 choose a bell. Tab to a beat, use ← / → to move, Enter to place, Delete to clear. U undoes an edit.</p>');
}
$("bells").onclick=e=>{const b=e.target.closest("button");if(b)chooseBell(Number(b.dataset.id));};
$("grid").onclick=e=>{const b=e.target.closest(".slot");if(b){const t=Number(b.dataset.t);change(t);$("grid").querySelector('.slot[data-t="'+t+'"]').focus({preventScroll:true});}};
$("undo").onclick=undo;$("hint").onclick=showHint;$("play").onclick=play;
$("sound").onclick=()=>{session.sound=!session.sound;soundLabel();save();if(session.sound)tone(1)};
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
soundLabel();loadGrove(session.level);
