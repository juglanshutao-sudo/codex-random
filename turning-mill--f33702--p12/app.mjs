import {lineName,studyProof,bot,challenges,count,legal,lines,mills,notation,play,pointName,record,replay,rings,sides,starting} from "./engine.mjs";
const $=id=>document.getElementById(id);
const coords=Array.from({length:24},(_,n)=>{
  const d=[50,113,181][n>>3], e=500-d;
  return [[d,d],[250,d],[e,d],[e,250],[e,e],[250,e],[d,e],[d,250]][n%8];
});
const localKey="turning-mill-table-v1";
let book=record("north",556,[]), opponent="bot", current=starting("north"), ring=0, selected=null,
    focused=0, review=null, message="", hint=false, timer=null;
try {
  const saved=JSON.parse(localStorage.getItem(localKey));
  if(saved){current=replay(saved.book);book=saved.book;opponent=saved.opponent==="local"?"local":"bot";}
}catch{/* An unavailable store leaves the live table usable. */}
function save(){try{localStorage.setItem(localKey,JSON.stringify({book,opponent}));}catch{}}
const challenge=()=>challenges.find(c=>c.id===book.start);
function studyResult(){
  const c=challenge();
  if(!c || !book.actions.length) return "";
  const a=book.actions[0], s=play(c.start(),a);
  if(a.type!=="spin" || !(c.double?s.newMills.length>=2:s.newMills.includes(c.target))) return "miss";
  return book.actions.length>1?"solved":"";
}
function displayState(){return review===null?current:replay({...book,actions:book.actions.slice(0,review)});}
function locked(){return review!==null || !!current.result || !!studyResult() || (!challenge() && opponent==="bot" && current.player===1);}
function windrose(){
  let blades="";
  for(let i=0;i<4;i++) blades+='<g transform="rotate('+i*90+' 250 250)"><path d="M250 249l-9-15 5-17 12 19z" fill="#a99769" opacity=".8"/><path d="M248 219l7 17-5 12" fill="none" stroke="#314e3d"/></g>';
  return '<circle cx="250" cy="250" r="43" fill="none" stroke="#baa579" opacity=".24" stroke-dasharray="1 4"/>'+blades+'<circle cx="250" cy="250" r="4" fill="#e1c18d"/>';
}
function engraving(){
  let details="";
  for(let i=0;i<4;i++){
    details+='<g transform="rotate('+i*90+' 250 250)"><path d="M18 44V18h26M24 36V24h12" fill="none" stroke="#cdb78c" opacity=".56"/><path d="M32 31l3-3 3 3-3 3z" fill="#be9a63"/>';
    for(let x=68;x<235;x+=9){
      details+='<path d="M'+x+' 16l0 '+(x%2?3:5)+' M'+(500-x)+' 16l0 '+(x%2?3:5)+'" stroke="#a08965" opacity=".45"/>';
    }
    details+='</g>';
  }
  return details;
}
function drawTracks(s){
  let art='<defs><filter id="grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".77" numOctaves="3" stitchTiles="stitch"/></filter><radialGradient id="field" cx="36%" cy="24%" r="90%"><stop stop-color="#395244"/><stop offset=".8" stop-color="#243d32"/><stop offset="1" stop-color="#1f352c"/></radialGradient></defs><rect x="0" y="0" width="500" height="500" fill="url(#field)"/><rect x="0" y="0" width="500" height="500" opacity=".09" filter="url(#grain)"/><rect x="8" y="8" width="484" height="484" rx="4" stroke="#aa9d70" fill="none" opacity=".55"/>'+engraving()+windrose();
  for(const [x,y,mark] of [[250,22,"N"],[480,253,"E"],[250,485,"S"],[20,253,"W"]])
    art+='<text x="'+x+'" y="'+y+'" text-anchor="middle" font-family="Georgia,serif" font-size="10" fill="#decda6">'+mark+'</text>';
  const track=(d,clr,w)=>'<path d="'+d+'" fill="none" stroke="'+clr+'" stroke-width="'+w+'" stroke-linejoin="round"/>';
  const spokes="M250 50v131 M450 250H319 M250 450V319 M50 250h131";
  art+=track(spokes,"#182e23",5)+track(spokes,"#b29d72",1.8);
  for(let r=0;r<3;r++){
    const d=coords[r*8][0],e=500-d, path='M'+d+' '+d+'H'+e+'V'+e+'H'+d+'Z';
    const high=review===null && !locked() && !s.pending && !s.hand.some(Boolean) && s.tokens[s.player] && r===ring;
    art+=track(path,"#172b20",5)+track(path,high?"#f0cb88":"#a99a75",high?2.5:1.7);
    if(high) art+='<rect x="'+(d-5)+'" y="'+(d-5)+'" width="'+(500-2*d+10)+'" height="'+(500-2*d+10)+'" fill="none" stroke="#d7b77c" opacity=".52" stroke-dasharray="2 8"/>';
  }
  const marked=s.pending?s.newMills:(!challenge() || review!==null?[]:studyResult()==="solved"?play(challenge().start(),book.actions[0]).newMills:[]);
  for(const id of marked){const [a,,b]=lines[id];art+=track("M"+coords[a].join(" ")+" L"+coords[b].join(" "),"#ffda79",5);}
  $("tracks").innerHTML=art;
}
function clickNode(n){
  if(locked()) return;
  const s=current, actions=legal(s);
  if(s.pending || s.hand[s.player]){
    const a=actions.find(a=>(a.type==="take"||a.type==="place")&&a.to===n);
    if(a) commit(a);
    else {message=s.pending?"Choose an enemy stone with a dashed halo.":"Choose an empty intersection.";render();}
    return;
  }
  if(s.board[n]===s.player){
    selected=selected===n?null:n;
    message=selected===null?"":actions.some(a=>a.type==="move" && a.from===n)?"Choose a marked destination.":"This stone has no open neighbor.";
    render();return;
  }
  const a=actions.find(a=>a.type==="move" && a.from===selected && a.to===n);
  if(a) commit(a);
  else {message="Select one of your stones, or use the ring controls.";render();}
}
for(let n=0;n<24;n++){
  const button=document.createElement("button");
  button.className="node";button.dataset.point=n;
  button.style.left=coords[n][0]/5+"%";button.style.top=coords[n][1]/5+"%";
  button.addEventListener("focus",()=>{focused=n;Array.from($("nodes").children).forEach((v,i)=>v.tabIndex=i===n?0:-1);});
  button.addEventListener("click",()=>clickNode(n));
  button.addEventListener("keydown",e=>{
    if(e.key==="Escape"){selected=null;message="";render();return;}
    const vec={ArrowRight:[1,0],ArrowLeft:[-1,0],ArrowDown:[0,1],ArrowUp:[0,-1]}[e.key];
    if(!vec) return;
    e.preventDefault();
    const [x,y]=coords[n];
    const candidates=coords.map(([cx,cy],id)=>{const dx=cx-x,dy=cy-y,forward=dx*vec[0]+dy*vec[1],cross=Math.abs(dx*vec[1]-dy*vec[0]);return {id,rank:forward>0?forward+cross*2.5:Infinity};}).sort((a,b)=>a.rank-b.rank);
    if(Number.isFinite(candidates[0].rank)) $("nodes").children[candidates[0].id].focus();
  });
  $("nodes").append(button);
}
function render(){
  const s=displayState(), c=challenge(), outcome=studyResult(), viewing=review!==null;
  const actions=legal(s);
  drawTracks(s);
  Array.from($("nodes").children).forEach((node,n)=>{
    const stone=s.board[n];
    const allowed=!locked() && actions.some(a=>(s.pending&&a.type==="take" || selected!==null && a.type==="move" && a.from===selected) && a.to===n);
    node.className="node "+(stone===null?"empty":stone?"cinder":"ivory")+(allowed?" allowed":"")+(selected===n?" selected":"");
    node.setAttribute("aria-label",pointName(n)+", "+(stone===null?"empty":sides[stone])+(allowed?", legal target":""));
    node.setAttribute("aria-disabled",String(locked()));node.tabIndex=focused===n?0:-1;
  });
  const stateTitle=s.result?(s.result.winner===null?"Draw":sides[s.result.winner]+" wins"):
    !viewing && outcome?(outcome==="solved"?"Study solved":"Try again"):sides[s.player]+(s.pending?" to capture":" to play");
  $("toMove").textContent=stateTitle;
  $("phase").textContent=viewing?"Review · step "+review: c?"Tactical position":s.result?s.result.reason:s.hand.some(Boolean)?"Placement · turn "+(s.turns+1):"Movement · turn "+(s.turns+1);
  $("players").innerHTML=sides.map((side,i)=>'<div class="player"><i aria-hidden="true" class="key-stone '+(i?"cinder":"")+'"></i><strong>'+side+'</strong><small>'+count(s,i)+' on board · '+s.hand[i]+' in hand</small></div>').join("");
  $("modeLabel").textContent=c?"Tactical study":"Match table";
  $("edition").textContent=c?(challenges.indexOf(c)+1)+" of "+challenges.length:"Seed "+book.seed;
  $("name").textContent=c?c.name:opponent==="bot"?"The Automaton":"Across the Table";
  $("goal").textContent=c?c.goal:opponent==="bot"?"Play Ivory against the Cinder automaton. Close a mill to capture a stone.":"Share this board. Ivory and Cinder alternate turns on this device.";
  $("studyNav").replaceChildren();
  if(c) challenges.forEach((item,i)=>{const b=document.createElement("button");b.textContent="0"+(i+1);b.setAttribute("aria-label","Study "+(i+1)+": "+item.name);b.setAttribute("aria-current",String(item===c));b.disabled=viewing;b.onclick=()=>reset(item.id,book.seed,opponent);$("studyNav").append(b);});
  $("tokenCount").textContent=s.tokens[s.player]+" turn token"+(s.tokens[s.player]===1?"":"s");
  document.querySelectorAll("[data-ring]").forEach((b,i)=>{b.setAttribute("aria-pressed",String(i===ring));b.disabled=locked()||!actions.some(a=>a.type==="spin" && a.ring===i);});
  for(const [id,dir] of [["left",-1],["right",1]]) $(id).disabled=locked()||!actions.some(a=>a.type==="spin"&&a.ring===ring&&a.dir===dir);
  const hints={north:"The north spoke links the top midpoints. Watch what moves into the middle one.",twin:"Count both the north and east spokes after turning the middle ring.",guard:"The inner southwest stone can rotate onto the west spoke. Three outer cinders protect each other."};
  let tip=viewing?"Reviewing saved actions. Return to the table to play.":outcome==="solved"?"Solved. Explore another study or start a full match.":outcome==="miss"?"That turn misses the objective. Restart this study to try another line.":s.result?s.result.reason+". Start a new match to play again.":message || (hint?hints[book.start]:null) || (s.pending?"Mill closed. Take one marked enemy stone.":s.hand[s.player]?"Place a stone on an empty intersection.":s.player===1 && opponent==="bot" && !c?"Cinder is considering its reply.":"Select a ring and direction, or select a stone to move.");
  $("feedback").textContent=tip;$("feedback").classList.toggle("good",outcome==="solved"&&!viewing);
  $("proofOpen").hidden=outcome!=="solved" || viewing;
  $("hint").hidden=!c;$("hint").disabled=!!outcome||viewing;$("hint").textContent=hint?"Hide hint":"Hint";
  $("restart").textContent=c?"Restart study":"Match setup";$("restart").disabled=viewing;
  $("reviewBar").hidden=!viewing;$("back").disabled=review===0;$("next").disabled=review===book.actions.length;
  $("frame").textContent="Step "+review+" / "+book.actions.length;
}
function schedule(){
  clearTimeout(timer);
  if(challenge()||current.result||current.player!==1||opponent!=="bot"||review!==null)return;
  timer=setTimeout(()=>{const a=bot(current,book.seed);if(a)commit(a);},320);
}
function commit(a){
  current=play(current,a);book={...book,actions:[...book.actions,a]};message="";hint=false;selected=null;save();render();schedule();
}
function reset(id,seed,who){
  clearTimeout(timer);book=record(id,seed,[]);current=starting(id);opponent=who;review=null;message="";hint=false;selected=null;ring=0;
  save();render();schedule();
}
for(const b of document.querySelectorAll("[data-ring]")) b.onclick=()=>{ring=Number(b.dataset.ring);selected=null;message="";render();};
for(const [id,dir] of [["left",-1],["right",1]]) $(id).onclick=()=>commit({type:"spin",ring,dir});
$("hint").onclick=()=>{message="";hint=!hint;render();};
$("restart").onclick=()=>challenge()?reset(book.start,book.seed,opponent):$("newMatch").showModal();
$("rulesOpen").onclick=()=>$("rules").showModal();
$("newOpen").onclick=()=>{$("seed").value=book.seed;$("opponent").value=opponent;$("newMatch").showModal();};
$("setup").onsubmit=e=>{e.preventDefault();$("newMatch").close();reset("match",Number($("seed").value),$("opponent").value);};
$("openStudy").onclick=()=>{$("newMatch").close();reset("north",book.seed,opponent);};
$("proofOpen").onclick=()=>{
  const audit=studyProof(book.start), c=challenge();
  $("proofName").textContent=c.name;
  $("proofIntro").textContent="From the starting position, "+audit.millFormingSlides+" of "+audit.slideCount+" legal stone moves close any mill. Every legal ring turn is listed below.";
  const table=document.createElement("table"), header=table.createTHead().insertRow();
  for(const label of ["Ring turn","New Ivory mills"]){
    const th=document.createElement("th");th.textContent=label;header.append(th);
  }
  const body=table.createTBody();
  for(const v of audit.rotations){
    const row=body.insertRow();
    if(v.meetsGoal) row.className="winning";
    row.insertCell().textContent=notation(v.action);
    row.insertCell().textContent=v.newMills.map(lineName).join(" + ")||"None";
  }
  $("proofTable").replaceChildren(table);
  const solved=audit.rotations.find(v=>v.meetsGoal);
  $("proofTargets").textContent=solved.targets.length===1?
    "Only "+pointName(solved.targets[0])+" can be captured. All other Cinder stones are in a mill.":
    "The successful turn earns one capture. You could choose any of "+solved.targets.length+" exposed Cinder stones.";
  $("proofDialog").showModal();
};
function openRecord(){
  clearTimeout(timer);
  $("recordInfo").textContent=(challenge()?.name || "Full match")+" · seed "+book.seed+" · "+book.actions.length+(book.actions.length===1?" action.":" actions.");
  $("history").replaceChildren();
  let s=starting(book.start);
  for(const a of book.actions){const li=document.createElement("li");li.textContent=sides[s.player]+" · "+notation(a);$("history").append(li);s=play(s,a);}
  $("watch").disabled=!book.actions.length;$("importStatus").textContent="";$("recordDialog").showModal();
}
$("recordOpen").onclick=openRecord;
$("recordDialog").addEventListener("close",schedule);
$("export").onclick=()=>{
  const url=URL.createObjectURL(new Blob([JSON.stringify(book,null,2)],{type:"application/json"}));
  const a=document.createElement("a");a.href=url;a.download="turning-mill-"+book.start+"-"+book.seed+".json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
};
$("import").onclick=()=>$("upload").click();
$("upload").onchange=async e=>{
  const file=e.target.files[0];if(!file)return;
  try{
    if(file.size>250000) throw Error("File exceeds 250 KB");
    const candidate=JSON.parse(await file.text()), s=replay(candidate);
    clearTimeout(timer);book=candidate;current=s;opponent="local";selected=null;hint=false;message="";review=0;ring=0;
    $("recordDialog").close();save();render();
  }catch(err){$("importStatus").textContent="Could not open record. "+err.message;}
  e.target.value="";
};
$("watch").onclick=()=>{review=0;clearTimeout(timer);selected=null;$("recordDialog").close();render();};
$("back").onclick=()=>{review--;render();};$("next").onclick=()=>{review++;render();};
$("exitReview").onclick=()=>{review=null;render();schedule();};
render();schedule();
