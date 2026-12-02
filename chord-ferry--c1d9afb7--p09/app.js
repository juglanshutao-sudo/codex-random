"use strict";
const $ = id => document.getElementById(id);
const routes = globalThis.FERRY_ROUTES, key = "chord-ferry.save.v1";
const pitchNames = ["C","C♯","D","E♭","E","F","F♯","G","A♭","A","B♭","B"];
const labels = ["Bass","Middle","Top"], colors = ["#327a7a","#b45435","#786923"];
const cadences = ["Plagal cadence","Authentic cadence","Minor cadence","Minor cadence","Authentic cadence"];
let saved, selected=0, playing=false;
try { saved = Ferry.validSave(routes,JSON.parse(localStorage.getItem(key))); }
catch { saved = Ferry.validSave(routes,null); }
function persist(){
  try { localStorage.setItem(key,JSON.stringify(saved)); $("save-state").textContent="Saved on this device"; }
  catch { $("save-state").textContent="Session only · storage unavailable"; }
}
function current(){return routes[saved.current];}
function live(){return Ferry.state(current(),saved.paths[saved.current]||[]);}
function note(n){return pitchNames[n%12]+(Math.floor(n/12)-1);}
function stopSound(){FerryAudio.stop();playing=false;$("listen").textContent="♫  Listen";}
function renderChart(s,r){
  const projected=!s.done, cols=[...s.trace];
  if(projected)cols.push(s.options[selected].notes);
  const names=[r.home,...r.stops.map(t=>t.chord)];
  const w=540,h=199, left=42,right=500;
  const lo=Math.min(...cols.flat())-2,hi=Math.max(...cols.flat())+2;
  const y=n=>155-(n-lo)*109/(hi-lo), x=i=>left+(right-left)*i/(cols.length-1);
  let svg='<svg viewBox="0 0 '+w+' '+h+'" role="img" aria-label="Pitch chart for the sailed chords'+(projected?' and the selected voicing':'')+'">';
  for(let n=lo;n<=hi;n++)if(n%12===0||n%12===7){
    svg+='<line x1="14" x2="526" y1="'+y(n)+'" y2="'+y(n)+'" stroke="#dbddcf" stroke-dasharray="2 4"/>';
  }
  for(let i=0;i<cols.length;i++){
    svg+='<line x1="'+x(i)+'" x2="'+x(i)+'" y1="31" y2="160" stroke="#dcded0"/>';
    svg+='<text x="'+x(i)+'" y="22" text-anchor="middle" fill="#17383d" font-size="18" font-family="Georgia,serif" font-weight="bold">'+names[i]+'</text>';
  }
  for(let v=0;v<3;v++){
    for(let i=1;i<cols.length;i++){
      const tentative=projected&&i===cols.length-1;
      svg+='<path d="M '+x(i-1)+' '+y(cols[i-1][v])+' L '+x(i)+' '+y(cols[i][v])+'" fill="none" stroke="'+colors[v]+'" stroke-width="3.5"'+(tentative?' stroke-dasharray="7 4"':'')+'/>';
    }
    cols.forEach((chord,i)=>{
      const tentative=projected&&i===cols.length-1;
      svg+='<circle cx="'+x(i)+'" cy="'+y(chord[v])+'" r="4.8" fill="'+(tentative?'#fcf9f0':colors[v])+'" stroke="'+colors[v]+'" stroke-width="2"/>';
      if(i===0 || i===cols.length-1) svg+='<text x="'+(x(i)+(i===0?-9:9))+'" y="'+(y(chord[v])+4)+'" text-anchor="'+(i===0?'end':'start')+'" fill="'+colors[v]+'" font-size="13" font-family="monospace">'+note(chord[v])+'</text>';
    });
  }
  svg+='<text x="'+left+'" y="187" fill="#52655f" text-anchor="middle" font-size="11" font-family="monospace">START</text><text x="'+right+'" y="187" fill="#52655f" text-anchor="middle" font-size="11" font-family="monospace">'+(projected?'PREVIEW':'ARRIVED')+'</text></svg>';
  $("chart").innerHTML=svg;
}
function draw(){
  const r=current(),s=live(),i=s.index,stop=r.stops[i];
  $("route-meta").textContent="Passage "+String(saved.current+1).padStart(2,"0")+" / 05";
  $("route-name").textContent=r.name;$("route-name").classList.toggle("long",r.name.length>14);
  $("route-summary").textContent=[r.key,r.stops.length+" landings",cadences[saved.current]].join("  ·  ");
  $("itinerary").innerHTML=[r.home,...r.stops.map(p=>p.chord)].map((p,j)=>(j?'<span class="join" aria-hidden="true">→</span>':'')+'<span class="port '+(j===i?'here':j<i?'sailed':'')+'" '+(j===i?'aria-current="step"':'')+'>'+p+'</span>').join("");
  renderChart(s,r);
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
  $("rule").textContent="Keep "+stop.hold+" voice"+(stop.hold===1?"":"s")+" in place"+(stop.hold?"":" (free crossing)")+". Each voice may move up to "+r.cap+" semitones.";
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
  stopSound();selected=i;draw();if(focus)$("choices").children[i].focus({preventScroll:true});
}
function changeRoute(id){
  stopSound();saved.current=id;selected=0;persist();if($("modal").open)$("modal").close();draw();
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
  selected=0;persist();draw();
}
function undo(){
  const s=live();if(!s.path.length)return;
  stopSound();saved.paths[saved.current]=s.path.slice(0,-1);selected=s.path.at(-1);persist();draw();
}
function modal(title,html){
  stopSound();$("modal-title").textContent=title;$("modal-body").innerHTML=html;
  if(!$("modal").open)$("modal").showModal();
}
function showBook(){
  modal("Route book",routes.map((r,id)=>{
    const best=saved.records[id],path=saved.paths[id];
    const status=best?"Best "+Ferry.state(r,best).used+" travel":path?.length?"At landing "+path.length:"Unsailed";
    return '<button class="book-entry" data-route="'+id+'"><span><span class="pass-no">'+String(id+1).padStart(2,"0")+' / </span><strong>'+r.name+'</strong></span><small>'+status+'</small></button>';
  }).join(""));
}
$("guide").onclick=()=>{
  const r=current();
  modal("How to play",'<ol><li>Pick a ticket. Its three notes are arranged from bass to top. The chart previews their paths.</li><li>Keep the required number of voices on exactly the same pitch. Every semitone moved by any voice costs one travel.</li><li>Sail when the voicing fits. Return to the home chord with travel to spare or exactly zero. Undo any landing to try another path.</li></ol><p class="guide-example">For example, C3 · G3 · E4 → C3 · A3 · E4 holds two voices and spends two travel.</p><h3>Landing rules</h3><table><tr><th>To</th><th>Minimum held</th><th>Max leap</th></tr>'+r.stops.map(p=>'<tr><td>'+p.chord+'</td><td>'+p.hold+'</td><td>'+r.cap+'</td></tr>').join("")+'</table><p>Keys 1–3 select a ticket. Enter sails from a ticket. Z undoes a landing. Use Tab to reach every control.</p>');
};
$("book").onclick=showBook;$("sail").onclick=sail;$("undo").onclick=undo;
$("restart").onclick=()=>modal("Restart this route?",'<p>Return to the departure chord. Your best completed crossing stays in the route book.</p><button class="primary" id="confirm-restart">Restart from departure</button>');
$("modal-body").onclick=e=>{
  const b=e.target.closest("button");if(!b)return;
  if(b.dataset.route!==undefined)changeRoute(Number(b.dataset.route));
  if(b.id==="confirm-restart"){saved.paths[saved.current]=[];changeRoute(saved.current);}
};
$("close").onclick=()=>$("modal").close();
$("choices").onclick=e=>{const b=e.target.closest("[data-pick]");if(b)pick(Number(b.dataset.pick),true);};
$("listen").onclick=async()=>{
  if(playing){stopSound();return;}
  const s=live(),chords=s.done?s.trace:[...s.trace,s.options[selected].notes];
  playing=true;$("listen").textContent="■  Stop";
  try{await FerryAudio.play(chords,stopSound);}catch{stopSound();$("feedback").textContent="Audio unavailable in this browser.";}
};
document.addEventListener("keydown",e=>{
  if($("modal").open||e.ctrlKey||e.metaKey||e.altKey||e.repeat)return;
  if(/^[1-3]$/.test(e.key)){e.preventDefault();pick(Number(e.key)-1,true);}
  if(e.key.toLowerCase()==="z"){e.preventDefault();undo();}
  if(e.key==="Enter"&&(e.target.matches("[data-pick]")||e.target===document.body)){e.preventDefault();sail();}
});
draw();persist();
