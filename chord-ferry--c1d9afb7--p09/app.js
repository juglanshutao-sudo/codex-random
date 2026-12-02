"use strict";
const $ = id => document.getElementById(id);
const routes = globalThis.FERRY_ROUTES;
const pitchNames = ["C","C♯","D","D♯","E","F","F♯","G","A♭","A","B♭","B"];
const labels = ["Bass","Middle","Top"], colors = ["#327a7a","#b45435","#786923"];
const cadences = ["Plagal cadence","Authentic cadence","Minor cadence","Minor cadence","Authentic cadence"];
let saved=Ferry.validSave(routes,null), selected=0, playing=null, inspected=null, sessionOnly=false;
function storage(action) {
  if(sessionOnly) return;
  try { action(); $("save-state").textContent="Saved on this device"; }
  catch { sessionOnly=true; $("save-state").textContent="Session only · storage unavailable"; }
}
storage(()=>{saved=FerryStorage.load(routes); FerryStorage.select(saved.current);});
function refreshBook() {
  storage(()=>{
    const latest=FerryStorage.load(routes);
    for (const [id,route] of routes.entries()) {
      // The open tab owns its current audition. Explicit route selection loads the shared checkpoint.
      if(id!==saved.current && latest.paths[id]) saved.paths[id]=latest.paths[id];
      const record=latest.records[id], previous=saved.records[id];
      if(record && (!previous || Ferry.state(route,record).used<Ferry.state(route,previous).used)) saved.records[id]=record;
    }
  });
}
function checkpoint() {
  const id=saved.current;
  storage(()=>FerryStorage.move(id,routes[id],saved.paths[id],saved.records[id]));
  refreshBook();
}
function current(){return routes[saved.current];}
function live(){return Ferry.state(current(),saved.paths[saved.current]||[]);}
function note(n){return pitchNames[n%12]+(Math.floor(n/12)-1);}
function stopSound() {
  FerryAudio.stop();playing=null;$("listen").textContent="♫  Listen";
  for (const button of $("voices").children) {
    button.setAttribute("aria-pressed","false");
    button.querySelector(".play-mark").textContent="▷";
  }
}
function score(s){return s.done?s.trace:[...s.trace,s.options[selected].notes];}
function inspect(s,r) {
  const chords=score(s), names=[r.home,...r.stops.map(stop=>stop.chord)];
  const end=inspected??(chords.length-1);
  $("crossing").innerHTML=chords.slice(1).map((_,i)=>{
    const isPreview=!s.done && i===s.index;
    return '<option value="'+(i+1)+'">'+names[i]+' → '+names[i+1]+' · '+(isPreview?'preview':'sailed')+'</option>';
  }).join("");
  $("crossing").value=String(end);
  $("voices").innerHTML=labels.map((label,v)=>{
    const from=chords[end-1][v],to=chords[end][v],delta=to-from;
    const change=delta?(delta>0?'↑':'↓')+Math.abs(delta)+' semitone'+(Math.abs(delta)===1?'':'s'):'Held';
    const spoken=delta?(delta>0?'up ':'down ')+Math.abs(delta)+' semitones':'held';
    return '<button class="voice" data-voice="'+v+'" aria-pressed="false" aria-label="Hear '+label+', '+note(from)+' to '+note(to)+', '+spoken+'"><span class="voice-head">'+label+' <span class="play-mark" aria-hidden="true">▷</span></span><strong>'+note(from)+' → '+note(to)+'</strong><span class="interval">'+change+'</span></button>';
  }).join("");
}
async function audition(target) {
  if(playing===target){stopSound();return;}
  stopSound();
  const s=live(),chords=score(s),end=Number($("crossing").value),whole=target==="route";
  playing=target;
  if(whole) $("listen").textContent="■  Stop";
  else {
    const button=$("voices").children[target];
    button.setAttribute("aria-pressed","true");
    button.querySelector(".play-mark").textContent="■";
  }
  try { await FerryAudio.play(whole?chords:chords.slice(end-1,end+1),stopSound,whole?null:target); }
  catch { stopSound();$("feedback").textContent="Audio unavailable in this browser."; }
}
function renderChart(s,r){
  const projected=!s.done, cols=score(s);
  const names=[r.home,...r.stops.map(t=>t.chord)];
  const w=Math.round($("chart").getBoundingClientRect().width)||540;
  const compact=w<425, h=compact?122:178;
  const left=compact?33:43,right=w-left,top=compact?28:37,bottom=h-26;
  const lo=Math.min(...cols.flat())-2,hi=Math.max(...cols.flat())+2;
  const y=n=>bottom-(n-lo)*(bottom-top)/(hi-lo);
  const x=i=>left+(right-left)*i/(cols.length-1);
  let svg='<svg viewBox="0 0 '+w+' '+h+'" role="img" aria-label="Pitch chart for the sailed chords'+(projected?' and the selected voicing':'')+'">';
  if(inspected!==null){
    svg+='<rect x="'+(x(inspected-1)-3)+'" width="'+(x(inspected)-x(inspected-1)+6)+'" y="'+(top-5)+'" height="'+(bottom-top+9)+'" fill="#e5ecde"/>';
  }
  for(let n=lo;n<=hi;n++)if(n%12===0||n%12===7){
    svg+='<line x1="8" x2="'+(w-8)+'" y1="'+y(n)+'" y2="'+y(n)+'" stroke="#dbddcf" stroke-dasharray="2 4"/>';
  }
  for(let i=0;i<cols.length;i++){
    svg+='<line x1="'+x(i)+'" x2="'+x(i)+'" y1="'+(top-5)+'" y2="'+(bottom+4)+'" stroke="#dcded0"/>';
    svg+='<text x="'+x(i)+'" y="'+(top-13)+'" text-anchor="middle" fill="#17383d" font-size="'+(compact?13:17)+'" font-family="Georgia,serif" font-weight="bold">'+names[i]+'</text>';
  }
  for(let v=0;v<3;v++){
    for(let i=1;i<cols.length;i++){
      const tentative=projected&&i===cols.length-1;
      svg+='<path d="M '+x(i-1)+' '+y(cols[i-1][v])+' L '+x(i)+' '+y(cols[i][v])+'" fill="none" stroke="'+colors[v]+'" stroke-width="'+(compact?2.5:3.5)+'"'+(tentative?' stroke-dasharray="7 4"':'')+'/>';
    }
    cols.forEach((chord,i)=>{
      const tentative=projected&&i===cols.length-1;
      svg+='<circle cx="'+x(i)+'" cy="'+y(chord[v])+'" r="'+(compact?3.2:4.5)+'" fill="'+(tentative?'#fcf9f0':colors[v])+'" stroke="'+colors[v]+'" stroke-width="1.6"/>';
      if(i===0 || i===cols.length-1) svg+='<text x="'+(x(i)+(i===0?-7:7))+'" y="'+(y(chord[v])+4)+'" text-anchor="'+(i===0?'end':'start')+'" fill="'+colors[v]+'" font-size="'+(compact?11:13)+'" font-family="monospace">'+note(chord[v])+'</text>';
    });
  }
  function caption(position,text) {
    return '<text x="'+position+'" y="'+(h-7)+'" fill="#52655f" text-anchor="middle" font-size="'+(compact?10:11)+'" font-family="monospace">'+text+'</text>';
  }
  svg+=caption(left,cols.length===2&&projected?'NOW':'START');
  if(projected && cols.length>2) svg+=caption(x(cols.length-2),'NOW');
  svg+=caption(right,projected?'PREVIEW':'ARRIVED')+'</svg>';
  $("chart").innerHTML=svg;
}
function draw(){
  const r=current(),s=live(),i=s.index,stop=r.stops[i];
  $("route-meta").textContent="Passage "+String(saved.current+1).padStart(2,"0")+" / 05";
  $("route-name").textContent=r.name;$("route-name").classList.toggle("long",r.name.length>14);
  $("route-summary").textContent=[r.key,r.stops.length+" landings",cadences[saved.current]].join("  ·  ");
  $("itinerary").innerHTML=[r.home,...r.stops.map(p=>p.chord)].map((p,j)=>(j?'<span class="join" aria-hidden="true">→</span>':'')+'<span class="port '+(j===i?'here':j<i?'sailed':'')+'" '+(j===i?'aria-current="step"':'')+'>'+p+'</span>').join("");
  renderChart(s,r);inspect(s,r);
  $("travel").textContent=s.left+" / "+r.budget;
  $("gauge").innerHTML=Array.from({length:r.budget},(_,j)=>'<i class="'+(j<s.left?'full':'')+'"></i>').join("");
  $("undo").disabled=!i;
  $("restart").disabled=!i;
  $("choices").replaceChildren();
  $("feedback").className="";
  if(s.done){
    $("landing").textContent="Passage complete";
    $("move-title").textContent="Cadence reached.";
    $("rule").textContent="All three voices have arrived at "+r.home+". Listen back to your crossing.";
    const best=Ferry.state(r,saved.records[saved.current]||[]).used;
    $("choices").innerHTML='<div class="win-record">This crossing &nbsp; '+s.used+' travel<br>Personal best &nbsp; '+best+' travel</div>';
    $("feedback").textContent=Object.keys(saved.records).length+" of "+routes.length+" passages complete.";
    $("sail").disabled=false;$("sail").textContent=saved.current===routes.length-1?"Open route book  →":"Next passage  →";
    return;
  }
  $("landing").textContent="Landing "+String(i+1).padStart(2,"0")+" / "+String(r.stops.length).padStart(2,"0");
  $("move-title").textContent="Ferry to "+stop.chord;
  $("rule").textContent=(stop.hold?"Keep at least "+stop.hold+" voice"+(stop.hold===1?"":"s")+" in place.":"All voices may move.")+" Max leap: "+r.cap+" semitones per voice.";
  for(const [j,move] of s.options.entries()){
    const b=document.createElement("button");b.className="ticket"+(selected===j?" selected":"");b.dataset.pick=j;b.setAttribute("aria-pressed",String(selected===j));
    b.setAttribute("aria-label","Voicing "+(j+1)+", "+move.notes.map((n,k)=>labels[k]+" "+note(n)).join(", ")+", travel "+move.cost);
    b.innerHTML='<span class="ticket-id">'+(j+1)+'</span><span class="notes">'+move.notes.map(note).join(" · ")+'</span><span class="cost">'+move.cost+' travel</span>';
    $("choices").append(b);
  }
  const option=s.options[selected],bad=option.reasons.length;
  $("feedback").className=bad||s.stuck?"bad":"";
  $("feedback").textContent=s.stuck?"No passage fits. Undo a landing to try a different crossing.":bad?option.reasons.join(" · ")+".":option.held+" held · "+option.cost+" travel · "+(s.left-option.cost)+" left after sailing";
  $("sail").disabled=!!bad;$("sail").textContent="Sail to "+stop.chord+"  →";
}
function pick(i,focus=false){
  if(live().done)return;
  stopSound();inspected=null;selected=i;draw();if(focus)$("choices").children[i].focus({preventScroll:true});
}
function changeRoute(id){
  stopSound();inspected=null;
  storage(()=>{
    const latest=FerryStorage.load(routes);
    if(latest.paths[id]) saved.paths[id]=latest.paths[id];
    FerryStorage.select(id);
  });
  saved.current=id;selected=0;refreshBook();if($("modal").open)$("modal").close();draw();
}
function sail(){
  const s=live();
  if(s.done){if(saved.current===routes.length-1)showBook();else changeRoute(saved.current+1);return;}
  if(s.options[selected].reasons.length)return;
  stopSound();
  const id=saved.current,r=current(),path=[...s.path,selected];
  saved.paths[id]=path;
  const next=Ferry.state(r,path),old=saved.records[id];
  if(next.done&&(!old||next.used<Ferry.state(r,old).used)) saved.records[id]=path.slice();
  inspected=null;selected=0;checkpoint();draw();
}
function undo(){
  const s=live();if(!s.path.length)return;
  stopSound();inspected=null;saved.paths[saved.current]=s.path.slice(0,-1);selected=s.path.at(-1);checkpoint();draw();
}
function modal(title,html){
  stopSound();$("modal-title").textContent=title;$("modal-body").innerHTML=html;
  if(!$("modal").open)$("modal").showModal();
}
function showBook(){
  refreshBook();
  modal("Route book",routes.map((r,id)=>{
    const best=saved.records[id],path=saved.paths[id];
    const status=best?"Best "+Ferry.state(r,best).used+" travel":path?.length?"At landing "+path.length:"Unsailed";
    return '<button class="book-entry" data-route="'+id+'"><span><span class="pass-no">'+String(id+1).padStart(2,"0")+' / </span><strong>'+r.name+'</strong></span><small>'+status+'</small></button>';
  }).join(""));
}
$("guide").onclick=()=>{
  const r=current();
  modal("How to play",'<ol><li>Pick a ticket. Its three notes are arranged from bass to top. The chart previews their paths. Use Hear a crossing to compare the two notes for each voice. Tap Bass, Middle or Top to hear it on its own.</li><li>Keep the required number of voices on exactly the same pitch. Every semitone moved by any voice costs one travel.</li><li>Sail when the voicing fits. Return to the home chord with travel to spare or exactly zero. Undo any landing to try another path.</li></ol><p class="guide-example">For example, C3 · G3 · E4 → C3 · A3 · E4 holds two voices and spends two travel.</p><h3>Landing rules</h3><table><tr><th>To</th><th>Minimum held</th><th>Max leap</th></tr>'+r.stops.map(p=>'<tr><td>'+p.chord+'</td><td>'+p.hold+'</td><td>'+r.cap+'</td></tr>').join("")+'</table><p>Keys 1–3 select a ticket. Enter sails from a ticket. Z undoes a landing. Use Tab to reach every control.</p>');
};
$("book").onclick=showBook;$("sail").onclick=sail;$("undo").onclick=undo;
$("restart").onclick=()=>modal("Restart this route?",'<p>Return to the departure chord. Your best completed crossing stays in the route book.</p><button class="primary" id="confirm-restart">Restart from departure</button>');
$("modal-body").onclick=e=>{
  const b=e.target.closest("button");if(!b)return;
  if(b.dataset.route!==undefined)changeRoute(Number(b.dataset.route));
  if(b.id==="confirm-restart"){saved.paths[saved.current]=[];checkpoint();changeRoute(saved.current);}
};
$("close").onclick=()=>$("modal").close();
$("choices").onclick=e=>{const b=e.target.closest("[data-pick]");if(b)pick(Number(b.dataset.pick),true);};
$("listen").onclick=()=>audition("route");
$("crossing").onchange=()=>{
  stopSound();
  const s=live(),end=Number($("crossing").value);
  inspected=end===score(s).length-1?null:end;
  renderChart(s,current());inspect(s,current());
};
$("voices").onclick=e=>{
  const button=e.target.closest("[data-voice]");
  if(button)audition(Number(button.dataset.voice));
};
let chartWidth=0;
new ResizeObserver(entries=>{
  const width=Math.round(entries[0].contentRect.width);
  if(width && width!==chartWidth){chartWidth=width;renderChart(live(),current());}
}).observe($("chart"));
document.addEventListener("keydown",e=>{
  if($("modal").open||e.ctrlKey||e.metaKey||e.altKey||e.repeat)return;
  if(/^[1-3]$/.test(e.key)){e.preventDefault();pick(Number(e.key)-1,true);}
  if(e.key.toLowerCase()==="z"){e.preventDefault();undo();}
  if(e.key==="Enter"&&(e.target.matches("[data-pick]")||e.target===document.body)){e.preventDefault();sail();}
});
draw();
