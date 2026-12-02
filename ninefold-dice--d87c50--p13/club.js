"use strict";
const G = DiceClub, $ = id => document.getElementById(id);
const currentKey = "ninefold/current/1", archiveKey = "ninefold/last/1";
const ordinals = ["1st", "2nd", "3rd"], tints = ["#ebd7c9", "#efdfb6", "#d2e1d0", "#d2dce1"];
const pct = (n, base) => (100 * n / base).toFixed(1).replace(/\.0$/, "") + "%";
function read(key) { try { return JSON.parse(localStorage.getItem(key)); } catch { return null; } }
function write(key, value) {
  try { localStorage.setItem(key, JSON.stringify(value)); return true; }
  catch { $("announce").textContent = "Browser storage unavailable. Download your completed scorecard to keep it."; return false; }
}
let state, picked = [], playback = null, frame = 0;
try { state = G.unpack(read(currentKey)).at(-1); }
catch { state = G.initial("CLUB-461"); }
const viewed = () => playback ? playback[frame] : state;
const say = message => { $("announce").textContent = message; };

function polygon(ctx, points, fill, edge) {
  ctx.beginPath(); points.forEach(([x,y], i) => i ? ctx.lineTo(x,y) : ctx.moveTo(x,y)); ctx.closePath();
  ctx.fillStyle = fill; ctx.fill(); ctx.strokeStyle = edge; ctx.lineJoin = "round"; ctx.lineWidth = 2.5; ctx.stroke();
}
function block(ctx, id, face, x, y, size, tilt = 0) {
  const d = G.dice[id];
  ctx.save(); ctx.translate(x, y); ctx.scale(size, size); ctx.rotate(tilt);
  ctx.fillStyle = "#12382c26"; ctx.beginPath(); ctx.ellipse(3, 28, 39, 9, -.13, 0, Math.PI*2); ctx.fill();
  polygon(ctx,[[-35,-20],[3,-32],[36,-17],[-3,-3]],d.light,d.ink);
  polygon(ctx,[[-35,-20],[-3,-3],[-3,34],[-35,17]],d.color,d.ink);
  polygon(ctx,[[-3,-3],[36,-17],[36,20],[-3,34]],d.ink,d.ink);
  ctx.save(); ctx.transform(1,-.35,0,1,16,9); ctx.fillStyle="#fff6d6";ctx.font="bold 23px Georgia";ctx.textAlign="center";ctx.textBaseline="middle";ctx.fillText(face,0,0);ctx.restore();
  ctx.save();ctx.transform(.76,.4,0,.9,-19,2);ctx.fillStyle="#fff2cf";
  for(const [a,b] of [[-7,-7],[7,7],[0,0],...(id%2?[[7,-7],[-7,7]]:[])]){
    ctx.beginPath();ctx.arc(a,b,2.7,0,Math.PI*2);ctx.fill();
  }ctx.restore();
  ctx.strokeStyle="#fff0c7a8";ctx.lineWidth=1.1;ctx.beginPath();ctx.moveTo(-22,-20);ctx.lineTo(1,-27);ctx.lineTo(20,-19);ctx.stroke();
  ctx.restore();
}
function draw() {
  for(const c of document.querySelectorAll("canvas[data-die]")){
    const ctx=c.getContext("2d");ctx.clearRect(0,0,c.width,c.height);
    const ratio = c.width / 120; ctx.save();ctx.scale(ratio,ratio);
    block(ctx,+c.dataset.die,c.dataset.face,58,44,1.1,-.08);ctx.restore();
  }
}
function drawHero(){
  const c=$("hero-art"), ctx=c.getContext("2d");ctx.clearRect(0,0,c.width,c.height);
  ctx.strokeStyle="#e5cd8a3e";ctx.lineWidth=1;
  for(let n=0;n<6;n++){
    ctx.beginPath();ctx.ellipse(270,160,100+n*28,30+n*13,-.23,0,Math.PI*2);ctx.stroke();
  }
  for(const [x,y] of [[63,53],[365,36],[442,92],[200,37],[343,163],[90,142],[450,32]]){
    ctx.strokeStyle="#e5cd8a9c";ctx.beginPath();ctx.moveTo(x-4,y);ctx.lineTo(x+4,y);ctx.moveTo(x,y-4);ctx.lineTo(x,y+4);ctx.stroke();
  }
  block(ctx,0,10,152,81,1.40,-.22);block(ctx,1,9,258,120,1.52,.12);block(ctx,2,8,349,76,1.28,-.1);
}
function miniature(id, face) {return '<canvas data-die="'+id+'" data-face="'+face+'" width="240" height="184" aria-hidden="true"></canvas>';}
function route(s) {
  let items = G.rivals.map((r, i) => {
    const played = s.results.filter(v=>v.table===i);
    const complete = played.length===3, won = played.filter(v=>v.win).length>=2;
    return '<span class="stop '+(s.table===i && s.phase!=="finish"?"active ":"")+(complete && won?"won":"")+'"><span class="dot">'+(complete?(won?"✓":"×"):i+1)+'</span> <span class="rival-name"><span class="article">The </span>'+r.name.slice(4)+'</span></span>' ;
  }).join('<i class="join" aria-hidden="true"></i>');
  return '<div class="route" aria-label="Tour progress">'+items+'<span class="reserve"><b>◆</b> Redraws '+s.reserve+'/2</span></div>';
}
function heading(s,title,subtitle,brief="") {
  return '<div class="section-head"><div><div class="section-kicker">Table '+(s.table+1)+' of 3 · '+G.rivals[s.table].name+'</div><h2>'+title+'</h2><p>'+subtitle+'</p></div>'+brief+'</div>';
}
function draft(s){
  const opening=G.opener(s.seed,s.table);
  const selected=playback ? playback[frame+1].order : picked;
  const brief='<aside class="brief"><strong>Opening die · '+G.dice[opening].name+'</strong><p>'+G.rivals[s.table].rule+'</p>'+(s.table<2?'<p class="club-order">Club order · Garnet → Ochre → Jade → Lapis ↻</p>':'')+'</aside>' ;
  let html=heading(s,playback?"Recorded lineup":"Draft your lineup",playback?"The three marked dice were committed in this order.":"Pick three dice in play order. Select a die again to remove it.",brief);
  html+='<div class="cards">'+G.dice.map((d,i)=>{
    const at=selected.indexOf(i), marked=at>=0;
    return '<button data-pick="'+i+'" class="pick '+(marked?"selected":"")+'" aria-pressed="'+marked+'" '+(playback?"disabled":"")+' style="--tint:'+tints[i]+'"><div class="plate">'+miniature(i,d.faces[3])+'<span aria-hidden="true" class="ordinal">'+(marked?ordinals[at]:playback?"":"+")+'</span></div><div class="info"><h3>'+d.name+'</h3><div class="faces">'+d.faces.join(" · ")+'</div><div class="odds">'+pct(G.chance(i,opening),72)+' vs opening die</div></div></button>';
  }).join("")+'</div>';
  const names=[0,1,2].map(i=>selected[i]===undefined?"—":G.dice[selected[i]].name);
  return html+'<div class="draft-foot"><div><span class="label">Your order · '+selected.length+'/3</span><strong>'+names.join(" &nbsp;→&nbsp; ")+'</strong></div>'+(playback?'':'<button id="lock" class="primary" '+(selected.length<3?"disabled":"")+'>Lock lineup &amp; roll</button>')+'</div>';
}
function match(s) {
  const r=s.current, resolved=s.phase==="result";
  const own=resolved?r.final:r.original;
  const title=resolved?(r.win?"Duel won":"Duel lost"):"The dice are down";
  const completed=s.results.filter(x=>x.table===s.table), wins=completed.filter(x=>x.win).length;
  const sub="Duel "+(s.duel+1)+" of 3 · Table score "+wins+"–"+(completed.length-wins)+" · "+pct(G.chance(r.you,r.rival),72)+" starting win chance";
  const pane=(id,value,side)=>'<div class="face">'+miniature(id,value)+'<div><span class="label">'+side+'</span><strong>'+value+' <small>·</small> '+G.dice[id].name+'</strong><span class="caption">Faces '+G.dice[id].faces.join(" · ")+'</span></div></div>';
  let html=heading(s,title,sub)+'<div class="match">'+pane(r.you,own,"Your cast")+'<span class="versus">vs.</span>'+pane(r.rival,r.enemy,"Rival cast")+'</div>';
  if(resolved) {
    let detail= r.redraw?"Redrew "+r.original+" → "+r.final+". ":"Kept "+r.original+". ";
    detail+= r.tie?"A tied cast went to "+(r.win?"you":"the rival")+" on the coin.":"Higher face wins.";
    if(s.duel===2) detail+=" "+(s.results.filter(x=>x.table===s.table&&x.win).length>=2?"You took this table.":"The rival took this table.");
    return html+'<div class="action-panel"><div><strong>'+r.final+' to '+r.enemy+'</strong><p>'+detail+'</p></div><button id="next" class="primary" '+(playback?"disabled":"")+'>'+(s.duel<2?"Next duel":s.table<2?"Draft next table":"See tour result")+'</button></div>';
  }
  const status=r.original===r.enemy?"Tied · a coin settles a keep":r.original>r.enemy?"Ahead · keeping wins":"Behind · keeping loses";
  const odds=pct(G.redrawChance(r.you,r.enemy),12);
  const tour=TourOdds.compare(TourOdds.publicPosition(s));
  const guide='<details class="tour-odds"><summary>Compare tour win chances</summary><div><p><b>Keep '+pct(tour.keep,1)+'</b> · '+
    (tour.redraw===null?'Redraw unavailable':'<b>Redraw '+pct(tour.redraw,1)+'</b>')+
    '</p><p>Chance to win the tour if you repeat this lineup at later tables and spend future tokens optimally. Unknown opponents and casts are averaged over their possible outcomes.</p></div></details>';
  return html+'<div class="action-panel"><div><strong>'+status+'</strong><p><b>'+odds+' redraw win chance</b> against '+r.enemy+'. Only your face changes.</p></div><div class="buttons"><button class="secondary" id="redraw" '+(!s.reserve||playback?"disabled":"")+'>Redraw · 1 token</button><button id="keep" class="primary" '+(playback?"disabled":"")+'>Keep '+r.original+'</button></div></div>'+guide;
}
function ending(s) {
  const n=G.tableWins(s.results);
  return '<div class="ending"><div class="section-kicker">Final scorecard</div><h2>'+(n>=2?"Tour won":"Tour lost")+'</h2><p>You took '+n+' of 3 tables and won '+s.results.filter(r=>r.win).length+' of 9 duels.</p>'+
    '<div class="result-grid">'+G.rivals.map((r,t)=>'<div class="slip"><h3>'+r.name+'</h3><ul>'+s.results.filter(v=>v.table===t).map(v=>'<li><span>'+G.dice[v.you].name+' · '+v.final+' / '+v.enemy+'</span><strong class="'+(v.win?"win":"loss")+'">'+(v.win?"Won":"Lost")+(v.tie?" on coin":"")+'</strong></li>').join("")+'</ul></div>').join("")+'</div><div class="buttons"><button class="primary" id="watch">Watch replay</button><button class="secondary" id="download">Download scorecard</button></div></div>';
}
function save() {
  const card=G.pack(state);write(currentKey,card);
  if(state.phase==="finish")write(archiveKey,card);
}
function dispatch(action) {
  if(playback) return;
  state=G.act(state,action);picked=[];save();render();
  $("play").focus({preventScroll:true});
  say($("play").querySelector("h2").textContent);
}
function wire(id,fn){const node=$(id);if(node)node.onclick=fn;}
function watch(frames){playback=frames;frame=0;render();$("replaybar").scrollIntoView({block:"nearest"});}
function download(s) {
  const blob=new Blob([JSON.stringify(G.pack(s),null,2)+"\n"],{type:"application/json"});
  const url=URL.createObjectURL(blob), a=document.createElement("a");a.href=url;a.download="ninefold-"+s.seed+".json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function render() {
  const s=viewed();
  document.body.classList.toggle("in-play",s.phase!=="draft" || Boolean(playback));
  $("play").innerHTML=route(s)+(s.phase==="draft"?draft(s):s.phase==="finish"?ending(s):match(s));
  $("seed-label").textContent="Tour seed · "+s.seed;
  const bar=$("replaybar");bar.hidden=!playback;
  if(playback){
    bar.innerHTML='<strong>Replay · '+(frame+1)+' / '+playback.length+'</strong><button id="prev-frame" class="quiet" '+(!frame?"disabled":"")+'>Previous</button><button id="next-frame" class="quiet" '+(frame===playback.length-1?"disabled":"")+'>Next</button><button id="exit-replay" class="quiet">Exit replay</button>';
    wire("prev-frame",()=>{frame--;render();$("prev-frame").focus();});
    wire("next-frame",()=>{frame++;render();$("next-frame").focus();});
    wire("exit-replay",()=>{playback=null;render();$("play").focus();});
  }
  document.querySelectorAll("[data-pick]").forEach(b=>b.onclick=()=>{
    const id=+b.dataset.pick;
    if(picked.includes(id))picked=picked.filter(v=>v!==id);
    else if(picked.length<3)picked.push(id);
    else {say("Lineup full. Remove a selected die first.");return;}
    render();document.querySelector('[data-pick="'+id+'"]').focus({preventScroll:true});
    say("Lineup "+picked.map(i=>G.dice[i].name).join(", "));
  });
  wire("lock",()=>dispatch({type:"draft",order:picked}));
  for(const id of ["keep","redraw","next"])wire(id,()=>dispatch({type:id}));
  wire("watch",()=>watch(G.unpack(G.pack(s),true)));
  wire("download",()=>download(s));
  draw();
}
function modal(title,body) {
  $("dialog-content").innerHTML="<h2>"+title+"</h2>"+body;
  $("dialog").showModal();
}
wire("close",()=>$("dialog").close());
wire("rules",()=>modal("Rules & odds",'<p>Each table has three duels. Draft three different dice, in order, against a visible opener. The club order runs Garnet → Ochre → Jade → Lapis → Garnet.</p><p>Higher face wins. A fair coin breaks a tie. After seeing both casts, keep yours or spend one of two tour-wide tokens to redraw your die once. The replacement stands. Win two duels to take a table. Win two tables to take the tour.</p><h3>Single-cast win chance</h3><p>Read your die down the left and the rival across the top. Ties get half credit.</p><table><thead><tr><th>Yours</th>'+G.dice.map(d=>'<th>'+d.name+'</th>').join("")+'</tr></thead><tbody>'+G.dice.map((d,i)=>'<tr><th>'+d.name+'</th>'+G.dice.map((_,j)=>'<td>'+pct(G.chance(i,j),72)+'</td>').join("")+'</tr>').join("")+'</tbody></table>'));
wire("archive",()=>{
  let latest=null;try{latest=G.unpack(read(archiveKey),true);}catch{}
  modal("Scorecards",'<div class="stack">'+(latest?'<p>Last finished tour · '+latest.at(-1).seed+'</p><button id="last-game" class="primary">Watch last tour</button>':'<p class="empty">Your first finished tour will appear here.</p>')+'<p><label for="upload">Open a downloaded scorecard</label></p><input id="upload" type="file" accept=".json,application/json"><p id="error" role="alert"></p></div>');
  wire("last-game",()=>{$("dialog").close();watch(latest);});
  $("upload").onchange=async e=>{try{
    const f=e.target.files[0];if(!f)return;if(f.size>65536)throw new Error("Scorecard exceeds 64 KiB.");
    const frames=G.unpack(JSON.parse(await f.text()),true);$("dialog").close();watch(frames);
  }catch(err){$("error").textContent=err instanceof SyntaxError?"This file does not contain valid JSON.":err.message;}};
});
wire("new",()=>{
  modal("Start a new tour",'<form id="start-form"><p>Choose a seed to set rivals and casts. Starting replaces the current tour. Your last finished scorecard stays in the archive.</p><label for="seed">Tour seed</label><input id="seed" type="text" required pattern="[A-Za-z0-9_\\-]{1,32}" maxlength="32" autocomplete="off"><p id="error" role="alert"></p><button class="primary" type="submit">Start tour</button></form>');
  const bytes=new Uint32Array(1);crypto.getRandomValues(bytes);$("seed").value="CLUB-"+bytes[0].toString(36).toUpperCase();
  $("start-form").onsubmit=e=>{e.preventDefault();try{
    state=G.initial($("seed").value.trim());picked=[];playback=null;save();$("dialog").close();render();$("play").focus();
  }catch(err){$("error").textContent=err.message;}};
});
drawHero();render();
