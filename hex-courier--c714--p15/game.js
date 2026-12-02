"use strict";
const $ = id => document.getElementById(id);
const store = "hex-courier.campaign.1";
let saved = {}, level, state, moves, cert, message;
let playback = null;
let stranded = false;
const standards = new Map();
function standard(l) {
  if (!standards.has(l.id)) standards.set(l.id, Rules.solve(l));
  return standards.get(l.id);
}
function checkCrossing() {
  stranded = level.id === "lastpost" && !Rules.done(level,state) && !Rules.solve(level,state);
}
function record(value) {
  return value && typeof value === "object" && !Array.isArray(value) ? value : {};
}
try { saved = record(JSON.parse(localStorage.getItem(store))); } catch {}
saved.runs = record(saved.runs);
saved.scores = record(saved.scores);
function save() {
  saved.active = level.id;
  saved.runs[level.id] = moves.slice();
  if (Rules.done(level,state)) {
    const best = saved.scores[level.id];
    if (!Number.isInteger(best) || best > moves.length) saved.scores[level.id] = moves.length;
  }
  try { localStorage.setItem(store, JSON.stringify(saved)); } catch {}
}
function select(chart) {
  playback = null;
  level = chart;
  moves = saved.runs[chart.id] || [];
  try { state = Rules.replay(level,moves); }
  catch { moves = []; state = Rules.initial(level); }
  cert = standard(level);
  checkCrossing();
  message = moves.length ? "Your marked route has been restored." : "Choose a ringed hex to set out from the post station.";
  save(); render();
}
function address(x,y) { return String.fromCharCode(65+y)+(x+1); }
function position(x,y) { return [(x + (y%2)/2)*Math.sqrt(3)*33,y*49.5]; }
function polygon(radius) {
  return Array.from({length:6},(_,i) => {
    const theta = Math.PI*(i/3-.5);
    return (Math.cos(theta)*radius).toFixed(2)+","+(Math.sin(theta)*radius).toFixed(2);
  }).join(" ");
}
function chartArt(view = state) {
  const cells=[];
  level.map.forEach((row,y)=>[...row].forEach((ch,x)=>{ if(ch!==" ") cells.push({x,y,ch,point:position(x,y)}); }));
  const xs=cells.map(c=>c.point[0]), ys=cells.map(c=>c.point[1]);
  const minX=Math.min(...xs),maxX=Math.max(...xs),minY=Math.min(...ys),maxY=Math.max(...ys);
  const scale=Math.min(1.24,550/(maxX-minX+60),320/(maxY-minY+66));
  const isSmall=matchMedia("(max-width:760px)").matches;
  const chartW=isSmall?maxX-minX+84:660, chartH=isSmall?maxY-minY+88:390;
  const zoom=isSmall?1:scale;
  const ox=chartW/2-zoom*(maxX+minX)/2, oy=chartH/2-zoom*(maxY+minY)/2;
  const svg=$("map");
  svg.setAttribute("viewBox",`0 0 ${chartW} ${chartH}`);
  const legal=new Map();
  for(const a of (playback ? [] : Rules.directions)) {
    const next=Rules.step(level,view,a);
    if(next && a!=="WAIT") legal.set(address(next.x,next.y),a);
  }
  const stamps = cells.map(({x,y,point})=>`<use href="#outline" transform="translate(${point})"/>`).join("");
  const marks = cells.map(({x,y,ch,point})=>{
    const addr=address(x,y), at=view.x===x && view.y===y, wet=!Rules.dry(level,x,y,view.phase);
    const ink="#284b3f", isShoal=ch!==".", terrain=wet?"url(#water)":isShoal?"url(#sand)":["#e6ddba","#e2d7b2","#eae2c7","#e8debc"][(x*7+y)%4];
    let marker="", description="";
    level.mail.forEach((pkg,i)=>{
      const letter=String.fromCharCode(65+i), picked=(view.picked>>i)&1, delivered=(view.delivered>>i)&1;
      if(pkg.from[0]===x && pkg.from[1]===y) {
        marker=`<g opacity="${picked?.5:1}"><path d="M-15 -12h30v22h-30z M-15 -12 0 0 15 -12" fill="#f9efd0" stroke="${ink}" stroke-width="1.6"/><text y="8" text-anchor="middle" font-size="10" font-weight="bold">${letter}</text></g>`;
        description="collect "+letter;
      }
      if(pkg.to[0]===x && pkg.to[1]===y) {
        marker=`<path d="M-9 13v-30" stroke="${ink}" stroke-width="2"/><path d="M-8 -16h24l-4 7 4 7H-8z" fill="${delivered?"#4d6b51":"#ae563d"}"/><text x="2" y="-5" text-anchor="middle" font-size="11" font-weight="bold" fill="white">${letter}</text>`;
        description="deliver "+letter;
      }
    });
    if(at) marker='<g class="token"><circle r="16" cy="-2" fill="#9f442d" stroke="#fff8d8" stroke-width="2"/><path d="M-11 1h22l-5 6H-6zm2-3 8-10v10zm10 0v-10l7 10z" fill="#fff6d8"/></g>';
    if(!marker && !isShoal) marker=(x+y*3)%5===0?'<use href="#reeds"/>':'';
    if(!marker && isShoal) marker=`<text y="5" text-anchor="middle" font-family="Georgia" font-size="17" font-style="italic" fill="#35564c">${ch}</text>`;
    const action = legal.get(addr), label = [addr,at?"courier":"",description,isShoal?"shoal "+ch:"high ground",wet?"flooded":"dry",action?"move "+action:""].filter(Boolean).join(", ");
    return `<g class="cell" transform="translate(${point})" role="${playback?"img":"button"}" tabindex="${action?0:-1}" aria-label="${label}" data-addr="${addr}" data-action="${action||""}"><title>${label}</title><polygon class="tile" points="${polygon(32.8)}" fill="${terrain}" stroke="#647864" stroke-width="1"/>${action?`<polygon points="${polygon(28.6)}" fill="none" stroke="#325c46" stroke-width="2" stroke-dasharray="4 3"/>`:""}${marker}<text x="0" y="21" text-anchor="middle" fill="#456054" font-family="monospace" font-size="9.2">${addr}</text></g>`;
  }).join("");
  const compass=isSmall?"":'<g transform="translate(COMPASS_X 53)" fill="#557d6c"><text y="-15" text-anchor="middle" font-size="11" font-family="Georgia">N</text><path d="M0-11 4 0 0 12-4 0z" fill="none" stroke="#557d6c"/><path d="M0-11 0 0-4 0z"/><path d="M-10 0h20" stroke="#557d6c"/></g>'.replace("COMPASS_X",chartW-44);
  svg.innerHTML=`<defs><pattern id="waves" width="44" height="27" patternUnits="userSpaceOnUse"><path d="M5 16q5 -3 10 0t10 0" fill="none" stroke="#648e7e" opacity=".27" stroke-width=".85"/></pattern><pattern id="water" width="12" height="7" patternUnits="userSpaceOnUse"><rect width="12" height="7" fill="#96b6a4"/><path d="M0 4q3-2 6 0t6 0" fill="none" stroke="#628b7d" stroke-width=".9"/></pattern><pattern id="sand" width="6" height="6" patternUnits="userSpaceOnUse"><rect width="6" height="6" fill="#e1cf9c"/><path d="M0 6l6-6" stroke="#b5a677" stroke-width="1"/></pattern><polygon id="outline" points="${polygon(33)}"/><g id="reeds" fill="none" stroke="#939a73" stroke-width="1.3"><path d="M-8 6l-4-10m5 10-1-14m2 13 4-10m4 12 3-8m0 7 3-12m-8 14h15"/></g></defs><rect width="100%" height="100%" fill="url(#waves)"/><rect x="8" y="8" width="${chartW-16}" height="${chartH-16}" fill="none" stroke="#789c88" stroke-width=".8" stroke-dasharray="11 3 2 3"/>${compass}<g transform="translate(${ox} ${oy}) scale(${zoom})"><g fill="#b9ceba" stroke="#94b39d" stroke-linejoin="round" stroke-width="22">${stamps}</g><g fill="#acbfa5" stroke="#73947d" stroke-linejoin="round" stroke-width="10">${stamps}</g>${marks}</g>`;
}
function render() {
  const view = playback ? playback.states[playback.turn] : state;
  const turn = playback ? playback.turn : moves.length;
  const index=Levels.indexOf(level), complete=Rules.done(level,state);
  $("title").textContent=level.name; $("region").textContent=level.region+"  /  "+level.difficulty;
  $("folio").textContent="Chart "+String(index+1).padStart(2,"0")+" / "+String(Levels.length).padStart(2,"0");
  $("phase").textContent="Tide "+(view.phase+1)+" of "+level.period;
  $("turn").textContent=turn; $("par").textContent=cert.minimum; $("best").textContent=saved.scores[level.id]??"—";
  $("note").textContent=playback ? "Follow the postmark log as you step through the crossing." : complete ?
    "Every dispatch is stamped. Review your crossing or export the route and its shortest-distance certificate." : level.note;
  $("mail").innerHTML=level.mail.map((p,i)=>`<div class="package"><span class="stamp">${String.fromCharCode(65+i)}</span><div><b>${p.name}</b><small>${p.origin} ${address(...p.from)} → ${p.dest} ${address(...p.to)}</small><span class="station">${(view.delivered>>i)&1?"Delivered":(view.picked>>i)&1?"On board":"Awaiting pickup"}</span></div></div>`).join("");
  $("tides").innerHTML=Array.from({length:level.period},(_,i)=>`<div class="phase ${i===view.phase?"active":""}" aria-label="Phase ${i+1}"><b>P${i+1}</b>${Object.keys(level.flood).filter(k=>level.flood[k].includes(i)).join("·")||"—"}</div>`).join("");
  chartArt(view);
  if (stranded && !playback) message="Mail remains across the one-way strait. Return to the last turn with a delivery route.";
  $("actions").hidden = Boolean(playback);
  $("playback").hidden = !playback;
  $("replay").disabled = !moves.length || Boolean(playback);
  $("undo").disabled=$("restart").disabled=!moves.length;
  $("wait").disabled=!Rules.step(level,state,"WAIT"); $("hint").disabled=complete;
  $("status").textContent=complete?(moves.length===cert.minimum?"Shortest route certified. ":"Dispatch complete. ")+moves.length+" turns logged.":message;
  if (playback) {
    const action = playback.actions[turn-1];
    const previous = playback.states[Math.max(0,turn-1)];
    const change = view.delivered!==previous.delivered ? " · delivered" : view.picked!==previous.picked ? " · collected" : "";
    $("replaylabel").textContent = playback.name+" · Turn "+turn+" / "+playback.actions.length;
    $("scrub").max = playback.actions.length;
    $("scrub").value = turn;
    $("prevturn").disabled = turn===0;
    $("nextturn").disabled = turn===playback.actions.length;
    $("status").textContent = (turn===0?"Depart from ":action==="WAIT"?"Wait at ":action+" to ")+address(view.x,view.y)+change+".";
  }
  $("finish").innerHTML=complete && !playback ? '<button id="next">'+(index===Levels.length-1?"View chart index":"Next chart →")+'</button>':"";
  if(stranded && !playback) {
    $("finish").innerHTML='<button id="recover">Back to last safe turn</button>';
    $("recover").onclick=()=>{
      do { moves.pop(); state=Rules.replay(level,moves); checkCrossing(); } while(stranded && moves.length);
      message="Rewound to the last turn when all parcels could still be delivered.";
      save();render();
    };
  }
  if(complete && !playback) $("next").onclick=()=>index===Levels.length-1?showIndex():select(Levels[index+1]);
  $("progress").textContent=Levels.filter(l=>Number.isInteger(saved.scores[l.id])).length+" / "+Levels.length+" charts delivered · "+Levels.filter(l=>saved.scores[l.id]===standard(l).minimum).length+" shortest";
}
function go(action, focusBoard=false) {
  if (playback) return;
  const next=Rules.step(level,state,action);
  if (!next) { message="That landing is unavailable on the next tide."; render(); return; }
  message=next.delivered!==state.delivered?"Delivery stamped at "+address(next.x,next.y)+".":next.picked!==state.picked?"Mail collected at "+address(next.x,next.y)+". Follow its matching flag.":action==="WAIT"?"You waited through one tide.":"Landed at "+address(next.x,next.y)+".";
  moves.push(action); state=next; checkCrossing(); save(); render();
  if(focusBoard) ($("map").querySelector('[tabindex="0"]')||$("next")||$("undo")).focus();
}
$("map").onclick=e=>{const g=e.target.closest(".cell");if(g)go(g.dataset.action);};
$("map").onkeydown=e=>{if([" ","Enter"].includes(e.key)&&e.target.matches(".cell")){e.preventDefault();go(e.target.dataset.action,true);}};
$("wait").onclick=()=>go("WAIT");
$("undo").onclick=()=>{moves.pop();state=Rules.replay(level,moves);checkCrossing();message="Last turn erased.";save();render();};
$("restart").onclick=()=>{moves=[];state=Rules.initial(level);checkCrossing();message="Route reset. Your best score is kept.";save();render();};
$("hint").onclick=()=>{const hint=Rules.solve(level,state);if(!hint)message="No route remains from here. Undo to a safe turn.";else {const a=hint.witness[0],s=Rules.step(level,state,a);message=a==="WAIT"?"Hint: wait here for the next tide.":"Hint: travel "+a+" to "+address(s.x,s.y)+"."; }render();};
function modal(title, html) {
  $("dialog-title").textContent = title;
  $("dialogbody").innerHTML = html;
  $("dialog").showModal();
}
function showIndex() {
  modal("Chart index", Levels.map((l,i)=>`<button class="pick" data-level="${i}">${i+1}. ${l.name}<small>${l.difficulty} · ${l.mail.length} dispatch${l.mail.length===1?"":"es"} · ${saved.scores[l.id]===undefined?"Open chart":saved.scores[l.id]===standard(l).minimum?"Shortest certified":"Best "+saved.scores[l.id]+" turns"}</small></button>`).join(""));
  document.querySelectorAll(".pick").forEach(b=>b.onclick=()=>{$("dialog").close();select(Levels[Number(b.dataset.level)]);});
}
$("charts").onclick=showIndex; $("close").onclick=()=>$("dialog").close();
$("rules").onclick=()=>modal("How to play", '<p>Move the red courier one hex per turn. Visit an envelope to collect its letter, then the flag with the same letter to deliver it. You can carry all letters together.</p><p>The tide advances before you land. Numbered shoals flood on the phases shown in the forecast. Ringed hexes are safe on arrival. Wait advances one turn and requires a dry landing on your current hex.</p><p>Every move and wait costs one turn. Match the shortest route to earn a certified delivery. Undo works after delivery too. Tab between legal hexes and press Enter to move.</p>');
function packet() { return {format:"hex-courier/1",chart:level.id,actions:moves.slice(),certificate:cert}; }
$("export").onclick=()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(packet(),null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download=level.id+".json";a.click();setTimeout(()=>URL.revokeObjectURL(url),5000);};
$("import").onclick=()=>$("file").click();
$("file").onchange=async()=>{
  const f=$("file").files[0]; if(!f)return;
  try {
    if(f.size>1000000)throw Error("Route exceeds the 1 MB limit.");
    let p;
    try { p=JSON.parse(await f.text()); }
    catch { throw Error("This file does not contain valid route JSON."); }
    if(!p || typeof p!=="object" || Array.isArray(p))throw Error("Expected a Hex Courier route object.");
    const l=Levels.find(x=>x.id===p.chart);
    if(!l||p.format!=="hex-courier/1")throw Error("Unknown chart or format.");
    const newState=Rules.replay(l,p.actions), proof=Rules.solve(l);
    if(!p.certificate || p.certificate.minimum!==proof.minimum || !Array.isArray(p.certificate.witness) || p.certificate.witness.length!==proof.minimum || !Rules.done(l,Rules.replay(l,p.certificate.witness)) || JSON.stringify(p.certificate.exhaustedLayers)!==JSON.stringify(proof.exhaustedLayers))throw Error("Certificate does not verify.");
    playback=null; level=l; state=newState; moves=p.actions; cert=proof; checkCrossing(); message="Route verified and opened.";save();render();
  }catch(e){modal("Could not open route", "<p id='reason'></p>");$("reason").textContent=e.message;}
  $("file").value="";
};
function review(actions, name) {
  const states = [Rules.initial(level)];
  for (const action of actions) states.push(Rules.step(level, states[states.length-1], action));
  playback = {turn:0, name, actions, states};
  render();
  $("scrub").focus();
}
$("replay").onclick=()=>{
  if (!Rules.done(level,state)) { review(moves, "Your route"); return; }
  modal("Review crossing", '<button class="pick" id="mine">Your route · '+moves.length+' turns</button><button class="pick" id="fastest">Certified witness · '+cert.minimum+' turns</button>');
  $("mine").onclick=()=>{$("dialog").close();review(moves,"Your route");};
  $("fastest").onclick=()=>{$("dialog").close();review(cert.witness,"Certified witness");};
};
$("scrub").oninput=()=>{playback.turn=Number($("scrub").value);render();};
$("prevturn").onclick=()=>{playback.turn--;render();};
$("nextturn").onclick=()=>{playback.turn++;render();};
$("backlive").onclick=()=>{playback=null;render();$("replay").focus();};
matchMedia("(max-width:760px)").addEventListener("change",()=>render());
select(Levels.find(l=>l.id===saved.active)||Levels[0]);
