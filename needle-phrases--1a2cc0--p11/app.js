"use strict";
const $=id=>document.getElementById(id);
const D=Needle, N=Notation, original=D.source(), storageKey="needle-phrases.score.1";
let score=D.clone(D.presets[0]), selected=2, context, player, clock=0, token=0, mode="", dragging=false;
let width=800;
const reduce=window.matchMedia("(prefers-reduced-motion: reduce)");
function message(s,error=false){$("status").textContent=s;$("status").classList.toggle("error",error);}
function option(value,label){return new Option(label,String(value));}
D.presets.forEach((p,i)=>$("preset").add(option(i,p.name)));
const custom=option("edited","Edited score");$("preset").add(custom);
function tickName(t){return t===16 ? "End of bar" : "Beat "+(1+Math.floor(t/4))+[""," e"," &"," a"][t%4];}
function timeSlots(){
  const timing=D.times(score), control=$("time");
  const low=selected===0?0:selected===8?16:timing[selected-1]+1;
  const high=selected===0?0:selected===8?16:timing[selected+1]-1;
  control.replaceChildren();
  for(let t=low;t<=high;t++) control.add(option(t,tickName(t)));
  control.value=timing[selected];control.disabled=low===high;
}
function retime(tick){
  const timing=Array.from(D.times(score));
  if(selected===0||selected===8||tick<=timing[selected-1]||tick>=timing[selected+1]) return;
  timing[selected]=tick;
  score.version=2;score.timing=timing;commit();
  message("Point "+(selected+1)+" moved to "+tickName(tick)+".");
}
$("time").onchange=()=>{if(validFields())retime(+$("time").value);};

for(let i=0;i<16;i++){
  const pad=document.createElement("button");pad.type="button";pad.textContent=["1","e","+","a"][i%4];
  if(i%4===0)pad.textContent=String(1+(i>>2));
  pad.setAttribute("aria-label","Beat "+(1+(i>>2))+", sixteenth "+(1+i%4));
  pad.onclick=()=>{if(!validFields())return;const g=[...score.gates];g[i]=g[i]==="1"?"0":"1";score.gates=g.join("");commit();message("Beat "+(1+(i>>2))+" · step "+(1+i%4)+(g[i]==="1"?" opened.":" closed."));};
  $("pads").append(pad);
}
let restored=false;
try{const s=localStorage.getItem(storageKey);if(s){score=D.check(JSON.parse(s));restored=true;}}catch{}
function presetMatch(){return D.presets.findIndex(p=>p.name===score.name&&p.bpm===score.bpm&&p.gates===score.gates&&D.times(p).every((v,i)=>v===D.times(score)[i])&&p.positions.every((v,i)=>v===score.positions[i]));}
function refreshGraph(){
  width=Math.max(210,Math.round($("plot").getBoundingClientRect().width));
  $("plot").innerHTML=N.drawing(score,width,selected);
  $("point").replaceChildren(...D.times(score).map((t,k)=>option(k,"P"+(k+1)+" · "+tickName(t))));
  $("point").value=selected;timeSlots();
  $("position").value=score.positions[selected];
  const diff=selected===8 ? null : score.positions[selected+1]-score.positions[selected];
  $("direction").textContent=diff===null?"End of bar":diff===0?"— Hold":(diff>0?"↗ Push ":"↘ Pull ")+Math.abs(diff).toFixed(1)+"%";
}
function refresh(){
  for(const id of ["bpm","position","name"]) showFieldError(id,"");
  const idx=presetMatch();custom.disabled=idx>=0;custom.hidden=idx>=0;custom.text=score.name+" · edited";
  $("preset").value=idx>=0?String(idx):"edited";
  $("bpm").value=score.bpm;$("name").value=score.name;
  [...$("pads").children].forEach((p,i)=>p.setAttribute("aria-pressed",String(score.gates[i]==="1")));
  const seconds=(Math.round(D.rate*240/score.bpm)/D.rate).toFixed(3);
  $("length").textContent=seconds+" s  /  PCM 16-bit  /  4 beats";refreshGraph();
}
function stop(){
  token++;cancelAnimationFrame(clock);
  if(player){player.onended=null;try{player.stop()}catch{}player.disconnect();player=null;}
  mode="";$("listen").textContent="Play phrase";$("listen").classList.remove("playing");$("audition").innerHTML="▷ &nbsp; Hear source";
  const cursor=$("cursor");if(cursor)cursor.setAttribute("opacity",0);
}
function commit(){stop();refresh();try{localStorage.setItem(storageKey,JSON.stringify(score))}catch{}}
function fieldProblem(id){
  const input=$(id);
  if(id==="bpm" && !input.validity.valid) return "Tempo must be a whole number from 45 to 180 BPM.";
  if(id==="position" && !input.validity.valid) return "Source position must be between 0 and 100 percent.";
  if(id==="name" && !input.value.trim()) return "Give the phrase a name of 1–64 characters.";
  return "";
}
function showFieldError(id,problem){
  const el=$(id+"-error");
  el.hidden=!problem;
  el.textContent=problem;
  if(problem) $(id).setAttribute("aria-invalid","true");
  else $(id).removeAttribute("aria-invalid");
}
function validFields(){
  let first="";
  for(const id of ["bpm","position","name"]){
    const problem=fieldProblem(id);
    showFieldError(id,problem);
    if(problem && !first) first=problem;
  }
  if(first) message(first,true);
  return !first;
}
for(const id of ["bpm","position","name"]) $(id).oninput=()=>showFieldError(id,fieldProblem(id));
$("bpm").onchange=()=>{if(validFields()){score.bpm=$("bpm").valueAsNumber;commit();message("Tempo set to "+score.bpm+" BPM.");}};
$("name").onchange=()=>{if(validFields()){score.name=$("name").value.trim();commit();message("Phrase renamed.");}};
$("position").onchange=()=>{if(validFields()){score.positions[selected]=$("position").valueAsNumber;commit();message("Keyframe moved.");}};
$("point").onchange=()=>{selected=+$("point").value;refreshGraph();};
$("preset").onchange=()=>{if($("preset").value==="edited")return;score=D.clone(D.presets[+$("preset").value]);selected=2;commit();message("Loaded "+score.name+".");};
function cursorAt(f){
  const c=$("cursor");if(!c)return;
  const geo=N.geometry(width),x=geo.left+(geo.right-geo.left)*Math.min(1,Math.max(0,f));
  c.setAttribute("x1",x);c.setAttribute("x2",x);c.setAttribute("opacity","1");
}
async function play(kind){
  if(mode===kind){stop();message("Playback stopped.");return;}
  if(!validFields())return;
  stop();const ticket=token;mode=kind;
  try{
    context=context||new AudioContext();await context.resume();
    if(ticket!==token)return;
    const pcm=kind==="phrase"?D.render(score,original):original;
    const buffer=context.createBuffer(1,pcm.length,D.rate);buffer.copyToChannel(pcm,0);
    const src=context.createBufferSource();src.buffer=buffer;src.connect(context.destination);player=src;
    const start=context.currentTime;src.onended=()=>{if(ticket===token){stop();message(kind==="phrase"?"Phrase finished.":"Source finished.");}};
    src.start();if(kind==="phrase"){$("listen").classList.add("playing");$("listen").textContent="Stop phrase";}else{$("audition").textContent="■  Stop source";}message("Playing "+(kind==="phrase"?score.name:"Wax syllable")+".");
    if(kind==="phrase"&&!reduce.matches){
      function tick(){if(ticket!==token)return;cursorAt((context.currentTime-start)/buffer.duration);clock=requestAnimationFrame(tick);}tick();
    }
  }catch(e){if(ticket===token){stop();message("Audio output unavailable. "+e.message,true);}}
}
$("listen").onclick=()=>play("phrase");$("audition").onclick=()=>play("source");
function hit(e,start){
  const rect=$("plot").getBoundingClientRect(),g=N.geometry(width);
  const x=(e.clientX-rect.left)*width/rect.width,y=(e.clientY-rect.top)*260/rect.height;
  if(start){if(y<g.top-12||y>g.bottom+12)return false;const tick=(x-g.left)*16/(g.right-g.left);
    const times=D.times(score);selected=times.reduce((best,t,i)=>Math.abs(t-tick)<Math.abs(times[best]-tick)?i:best,0);}
  const pos=Math.round(Math.max(0,Math.min(100,100*(g.bottom-y)/(g.bottom-g.top))));
  score.positions[selected]=pos;commit();return true;
}
$("plot").onpointerdown=e=>{if(e.button!==0||!validFields())return;if(hit(e,true)){dragging=true;$("plot").setPointerCapture(e.pointerId);$("plot").focus({preventScroll:true});}};
$("plot").onpointermove=e=>{if(dragging)hit(e,false);};
$("plot").onlostpointercapture=()=>{if(dragging){dragging=false;message("Keyframe set to "+score.positions[selected]+"%.");}};
$("plot").onkeydown=e=>{
  if(!["ArrowLeft","ArrowRight","ArrowUp","ArrowDown"].includes(e.key)||!validFields())return;
  e.preventDefault();
  if(e.altKey && (e.key==="ArrowLeft"||e.key==="ArrowRight")){
    retime(D.times(score)[selected]+(e.key==="ArrowRight"?1:-1));return;
  }
  if(e.key==="ArrowLeft"||e.key==="ArrowRight"){selected=Math.max(0,Math.min(8,selected+(e.key==="ArrowLeft"?-1:1)));refreshGraph();}
  else{score.positions[selected]=Math.max(0,Math.min(100,score.positions[selected]+(e.key==="ArrowUp"?1:-1)*(e.shiftKey?10:1)));commit();}
  message(tickName(D.times(score)[selected])+" · "+score.positions[selected]+"%.");
};
function download(filename,data,mime){
  const blob=new Blob([data],{type:mime}),url=URL.createObjectURL(blob),a=document.createElement("a");
  a.href=url;a.download=filename;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),10000);
  message("Exported "+filename+".");
}
function save(kind) {
  if(!validFields())return;
  const name=score.name.replace(/[<>:"/\\|?*\u0000-\u001f]/g,"-").trim()||"phrase";
  switch(kind){
    case "wav": download(name+".wav",D.wav(D.render(score,original)),"audio/wav");break;
    case "svg": download(name+"-score.svg",N.drawing(score,800,-1,true),"image/svg+xml");break;
    case "csv": download(name+"-beats.csv",N.beatTable(score,D.render(score,original),D.rate),"text/csv");break;
    case "sourcewav": download("wax-syllable.wav",D.wav(original),"audio/wav");break;
    case "save": download(name+".json",JSON.stringify(score,null,2)+"\n","application/json");break;
  }
}
["wav","svg","csv","sourcewav","save"].forEach(id=>$(id).onclick=()=>save(id));
$("open").onclick=()=>$("file").click();
$("file").onchange=async()=>{
  const file=$("file").files[0];if(!file)return;
  try{
    if(file.size>100000)throw Error("Score exceeds 100 kB.");
    const incoming=D.check(JSON.parse(await file.text()));
    score={version:incoming.version,name:incoming.name,source:incoming.source,bpm:incoming.bpm,positions:incoming.positions.slice(),gates:incoming.gates};
    if(incoming.version===2) score.timing=incoming.timing.slice();
    selected=2;commit();message("Opened "+score.name+".");
  }catch(e){message("Could not open score. "+e.message,true);}
  $("file").value="";
};
refresh();if(restored)message("Restored your last score.");
new ResizeObserver(()=>{if(Math.round($("plot").getBoundingClientRect().width)!==width)refreshGraph();}).observe($("plot"));
