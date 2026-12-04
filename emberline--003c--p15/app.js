(() => {
  const E=Emberline, levels=E.levels, key="emberline.reserve.v1";
  const $=id=>document.getElementById(id);
  const labels={".":"Forest","~":"Water","*":"Fire front","x":"Ash","=":"Barrier",...E.names};
  const directions={NE:"Northeast",SE:"Southeast",NW:"Northwest",SW:"Southwest"};
  const bearing=w=>'<i class="needle '+w+'" aria-hidden="true"></i>';
  const pad=n=>String(n).padStart(2,"0");
  let storageProblem="";
  function readSaved() {
    const record={active:0,runs:{},best:{},last:{}};
    const bytes=localStorage.getItem(key);
    let raw;
    try { raw=JSON.parse(bytes || "null"); }
    catch { storageProblem="Storage unreadable. A new patrol can still be saved."; return record; }
    if(raw) {
      for(const field of ["runs","best","last"]) {
        for(const l of levels) {
          const moves=raw[field]?.[l.id];
          if(!moves) continue;
          try {
            const r=E.result(l,E.replay(l,moves));
            if(field==="runs" || (field==="last"?r.ended:r.won)) record[field][l.id]=moves;
          } catch { storageProblem="An unreadable patrol was skipped."; }
        }
      }
      if(levels[raw.active] && Number.isInteger(raw.active)) record.active=raw.active;
    }
    return record;
  }
  let saved={active:0,runs:{},best:{},last:{}};
  try { saved=readSaved(); }
  catch { storageProblem="Storage unavailable or unreadable. You can play this session."; }
  let level=levels[saved.active], pending=null, replayMoves=null, cursor=0, focusSquare=0, message=storageProblem;
  let trial=null;
  const moves=()=>saved.runs[level.id] || [];
  const state=()=>E.replay(level,trial!==null?trial:replayMoves===null?moves():replayMoves.slice(0,cursor));
  function persist(fields=[]) {
    try {
      const latest=readSaved();
      latest.active=saved.active;
      for(const field of fields) {
        const value=saved[field][level.id];
        if(!value) continue;
        const prior=latest[field][level.id];
        if(field==="best" && prior && E.result(level,E.replay(level,prior)).score >= E.result(level,E.replay(level,value)).score) continue;
        latest[field][level.id]=value;
      }
      localStorage.setItem(key,JSON.stringify(latest));
      saved=latest;
    } catch { storageProblem="Browser storage unavailable or unreadable. This patrol is session-only."; }
  }
  const unlocked=i=>i===0 || !!saved.best[levels[i-1].id];
  function switchTo(i) {
    saved.active=i;level=levels[i];pending=null;replayMoves=null;trial=null;message="";focusSquare=0;persist();render();
  }
  function commit(){
    const s=state();if((replayMoves!==null && trial===null) || E.result(level,s).ended) return;
    const move=pending===null?null:E.coord(pending);
    const next=E.step(level,s,pending), path=[...(trial??moves()),move], r=E.result(level,next);
    const newFire=next.cells.filter(c=>c==="*").length,oldSaved=E.result(level,s).saved;
    message=(move?"Barrier at "+move+". ":"Held supplies. ")+newFire+" new fire "+(newFire===1?"cell":"cells")+".";
    if(r.saved<oldSaved) message+=" Sites lost this turn: "+(oldSaved-r.saved)+".";
    pending=null;
    if(trial!==null) {
      trial=path;render();
      ($("advance") || $("endTrial")).focus({preventScroll:true});
      return;
    }
    saved.runs[level.id]=path;
    if(r.ended){
      saved.last[level.id]=path;
      const best=saved.best[level.id];
      if(r.won && (!best || r.score>E.result(level,E.replay(level,best)).score)) saved.best[level.id]=path;
    }
    persist(r.ended?["runs","last","best"]:["runs"]);render();
    ($("advance") || $("watch")).focus({preventScroll:true});
  }
  function selectSquare(i){
    focusSquare=i;const s=state(), type=s.cells[i];const name=E.coord(i);
    if((replayMoves!==null && trial===null) || E.result(level,s).ended || !E.canPlace(s,i)){
      message=name+" · "+labels[type]+".";
      if(type==="." && !s.stock) message+=" No barriers left.";
      else if(type!=="." && replayMoves===null && !E.result(level,s).ended)message+=" Place barriers on unburned forest.";
    }else{
      pending=pending===i?null:i;
      message=pending===null?"Placement cleared.":name+" marked. Select it again to clear.";
    }
    render();$("grid").children[i].focus({preventScroll:true});
  }
  function drawGrid(s,ended){
    const next=new Set(ended?[]:E.forecast(level,s,pending)),show=$("forecast").checked;
    const grid=$("grid");grid.replaceChildren();
    s.cells.forEach((cell,i)=>{
      const b=document.createElement("button"),canvas=document.createElement("canvas");
      b.className="square";b.dataset.square=E.coord(i);b.tabIndex=i===focusSquare?0:-1;
      const projected=next.has(i);
      const label=E.coord(i)+" · "+labels[cell]+(pending===i?" · Planned barrier":projected && show?" · Forecast":"");
      b.setAttribute("aria-label",label);b.title=label;
      b.onclick=()=>selectSquare(i);
      b.onkeydown=event=>{
        const d={ArrowRight:[1,0],ArrowLeft:[-1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[event.key];if(!d)return;
        event.preventDefault();const x=Math.max(0,Math.min(7,i%8+d[0])),y=Math.max(0,Math.min(5,(i>>3)+d[1]));
        const j=8*y+x;grid.children[i].tabIndex=-1;focusSquare=j;grid.children[j].tabIndex=0;grid.children[j].focus();
      };
      b.append(canvas);grid.append(b);paintTile(canvas,cell,i+saved.active*58,show && projected,pending===i);
    });
  }
  function windStrip(s) {
    return '<div class="windstrip" aria-label="Full wind schedule">'+level.turns.map((w,i)=>
      '<span class="'+(i===s.turn?"now":i<s.turn?"past":"")+'" title="Turn '+(i+1)+' '+directions[w]+'">'+bearing(w)+'<em>'+w+'</em> '+pad(i+1)+'</span>').join("")+'</div>';
  }
  function control(s,r) {
    const inReplay=replayMoves!==null && trial===null;
    $("turn").innerHTML=(inReplay?"Replay ":trial!==null?(r.ended?"Trial result":"Trial turn "):r.ended?"Patrol result":"Turn ")+(r.ended && !inReplay?"":'<strong>'+pad(Math.min(s.turn+(inReplay?0:1),level.turns.length))+'</strong><small> / '+pad(inReplay?replayMoves.length:level.turns.length)+'</small>');
    $("mode").textContent=inReplay?"READ ONLY":trial!==null?"TRIAL":r.ended?(r.won?"COMPLETE":"CLOSED"):"PLANNING";
    let html="";
    if(inReplay){
      const last=cursor===0?"Opening position":replayMoves[cursor-1]?"Barrier at "+replayMoves[cursor-1]:"Held supplies";
      html='<div class="result"><span class="kicker">RECORDED ACTION</span><h3>'+last+'</h3><p>'+r.saved+' sites standing · '+s.stock+' barriers left.</p></div><div class="duo"><button id="prev">← Previous</button><button id="forward">Next →</button></div><button id="exitReplay" class="primary">Return to patrol</button>';
      if(cursor<replayMoves.length) html+='<button id="beginTrial" class="trialBtn">Try a different move</button>';
    } else if(r.ended && trial!==null) {
      const before=E.debrief(level,replayMoves),after=E.debrief(level,trial);
      const siteLabel=site=>site.lostOn===null?"Held":"Lost T"+site.lostOn;
      const rows=[["Outcome",before.won?"Won":"Lost",after.won?"Won":"Lost"],
        ["Points",before.score,after.score],["Forest left",before.forest,after.forest],
        ["Tiles left",before.stock,after.stock],
        ...before.sites.map((site,i)=>[site.name+" "+site.coordinate,siteLabel(site),siteLabel(after.sites[i])])];
      html='<div class="result"><span class="kicker">ALTERNATE FROM TURN '+pad(cursor+1)+'</span><h3>'+after.saved+' of 3 sites saved</h3><p>Both runs started from the same position.</p></div><table class="trialTable"><thead><tr><th>Measure</th><th>Recorded</th><th>Trial</th></tr></thead><tbody>'+rows.map(([label,a,b])=>'<tr><th>'+label+'</th><td>'+a+'</td><td class="'+(a!==b?"changed":"")+'">'+b+'</td></tr>').join("")+'</tbody></table>';
    } else if(r.ended) {
      const endReason=r.saved<level.goal?"The reserve fell below its site quota.":!s.cells.includes("*")?"The last fire front went quiet.":"The final wind shift has passed.";
      html='<div class="result"><span class="kicker">'+(r.won?"RESERVE HELD":"RESERVE LOST")+'</span><h3>'+r.saved+' of 3 sites saved</h3><p>'+endReason+'</p><p><b>'+r.score+'</b> protection points</p></div><button id="watch">Replay patrol ↻</button><button id="nextReserve" class="primary">'+(r.won?(saved.active===2?"Campaign log":"Next reserve →"):"Try again →")+'</button>';
    } else {
      const w=level.turns[s.turn], risk=E.forecast(level,s,pending).length;
      html='<div class="wind"><div class="compass" aria-hidden="true" >'+bearing(w)+'</div><div><span class="kicker">WIND SHIFT</span><h3>'+directions[w]+'</h3><p>Spreads '+({N:"north",S:"south"}[w[0]])+' and '+({E:"east",W:"west"}[w[1]])+'.</p></div></div>'+windStrip(s)+'<div class="inventory"><div><span>Barrier tiles</span><b>'+s.stock+' <small>/ '+level.stock+'</small></b></div><div><span>Sites standing</span><b>'+r.saved+' <small>/ 3</small></b></div></div><p class="instruction">'+(pending!==null?"Barrier planned at <b>"+E.coord(pending)+"</b>.":s.stock?"Select a forest square to plan one barrier, or hold your supplies.":"All barriers deployed. Advance to resolve the forecast.")+'</p><button id="advance" class="primary">Advance turn <span aria-hidden="true">→</span></button><div class="risk">'+risk+' '+(risk===1?"cell":"cells")+' in the next spread</div>';
    }
    if(trial!==null){
      if(!r.ended){
        const action=replayMoves[s.turn];
        const original=action===undefined?"Recorded patrol already ended.":action===null?"Recorded move: held supplies.":"Recorded move: "+action+".";
        html='<div class="trialSummary">Alternate from turn '+pad(cursor+1)+'. '+original+'</div>'+html;
      }
      html+='<button class="trialBtn" id="endTrial">Return to recorded turn</button>';
    }
    $("control").innerHTML=html;
    if(trial!==null){
      $("endTrial").onclick=()=>{trial=null;pending=null;message="";render();$("beginTrial")?.focus();};
      if(!r.ended) $("advance").onclick=commit;
      return;
    }
    if(inReplay){
      if($("beginTrial")) $("beginTrial").onclick=()=>{
        trial=replayMoves.slice(0,cursor);pending=null;message="Trial changes stay outside your patrol record.";render();
        $("grid").children[focusSquare].focus({preventScroll:true});
      };
      $("prev").disabled=cursor===0;$("forward").disabled=cursor===replayMoves.length;
      $("prev").onclick=()=>{cursor--;render();($("prev").disabled?$("forward"):$("prev")).focus();};
      $("forward").onclick=()=>{cursor++;render();($("forward").disabled?$("prev"):$("forward")).focus();};
      $("exitReplay").onclick=returnToPatrol;
    } else if(r.ended){
      $("watch").onclick=()=>watch(saved.active,moves());
      $("nextReserve").onclick=()=>{if(!r.won)restart();else if(saved.active===2)log();else switchTo(saved.active+1);};
    }else $("advance").onclick=commit;
  }
  function render() {
    const s=state(),r=E.result(level,s);
    $("reserve").textContent="RESERVE "+pad(saved.active+1)+" / 03  ·  "+level.subtitle.toUpperCase();
    $("title").textContent=level.name;
    $("mission").textContent="Protect "+level.goal+" of 3 sites through "+level.turns.length+" wind shifts.";
    drawGrid(s,r.ended);control(s,r);
    $("note").textContent=[message,storageProblem!==message?storageProblem:""].filter(Boolean).join(" ");
    $("campaign").textContent=Object.keys(saved.best).length+" / 3 reserves held";
  }
  let replayReturn=null;
  function returnToPatrol() {
    const origin=replayReturn;
    level=levels[origin.active];saved.active=origin.active;
    focusSquare=origin.focusSquare;pending=origin.pending;message=origin.message;
    replayMoves=null;replayReturn=null;trial=null;render();
    if(E.result(level,state()).ended) $("watch").focus({preventScroll:true});
    else $("grid").children[focusSquare].focus({preventScroll:true});
  }
  function watch(i,record) {
    // Nested views retain the live patrol's pending plan and keyboard square.
    if(replayReturn===null) replayReturn={active:saved.active,pending,focusSquare,message};
    trial=null;level=levels[i];saved.active=i;replayMoves=[...record];cursor=0;pending=null;message="";render();
  }
  function show(title,body) {
    $("dialogTitle").textContent=title;$("dialogBody").innerHTML=body;
    if(!$("dialog").open)$("dialog").showModal();
  }
  function restart(){
    saved.runs[level.id]=[];pending=null;replayMoves=null;trial=null;message="New patrol started.";persist(["runs"]);render();
  }
  function log(){
    const replaying=replayMoves!==null;
    show("Patrol log",'<p>'+Object.keys(saved.best).length+' of 3 reserves held. Each victory opens the next reserve.</p>'+levels.map((l,i)=>{
      const best=saved.best[l.id],latest=saved.last[l.id];
      const status=best?"Best "+E.result(l,E.replay(l,best)).score+" pts":unlocked(i)?"Open":"Locked";
      return '<div class="logrow"><span class="kicker">RESERVE '+pad(i+1)+'</span><h3>'+l.name+'</h3><p>'+status+'</p><div class="logbuttons">'+(unlocked(i)?'<button data-open="'+i+'">Open patrol</button>':'')+(latest?'<button data-last="'+i+'">Last replay</button>':'')+(best?'<button data-best="'+i+'">Best replay</button>':'')+'</div></div>';
    }).join("")+(replaying?'':'<button id="reset">Restart current reserve</button>'));
    $("dialogBody").querySelectorAll("[data-open]").forEach(b=>b.onclick=()=>{
      $("dialog").close();
      const i=Number(b.dataset.open);
      if(replayReturn?.active===i) returnToPatrol();
      else {replayReturn=null;switchTo(i);}
    });
    for(const type of ["best","last"])$("dialogBody").querySelectorAll("[data-"+type+"]").forEach(b=>b.onclick=()=>{
      const i=Number(b.dataset[type]);$("dialog").close();watch(i,saved[type][levels[i].id]);
    });
    if($("reset")) $("reset").onclick=()=>{
      show("Restart "+level.name+"?",'<p>Start this reserve again from turn one. Your completed replays and campaign progress are kept.</p><div class="duo"><button id="cancel">Keep playing</button><button id="confirm">Restart</button></div>');
      $("cancel").onclick=()=>$("dialog").close();
      $("confirm").onclick=()=>{$("dialog").close();restart();};
    };
  }
  $("guide").onclick=()=>show("Field guide",'<p>Keep the required number of sites standing until the final turn or until the fronts die out.</p><ol><li><b>Read the wind.</b> Each front moves one square along each of the two compass directions. Northeast reaches north and east separately.</li><li><b>Plan one barrier.</b> Select any unburned forest square. Select another to move it or select it again to clear. The dashed forecast updates immediately.</li><li><b>Advance the turn.</b> Your barrier becomes permanent first. All existing fronts spread together, then become ash. New fronts wait for the next turn. Water, barriers and ash stop spread.</li></ol><p>Each surviving site earns 100 points, each green forest square 1, and each unused barrier 3. A site is lost as soon as fire reaches it.</p><p>Use the arrow keys to explore the map and Enter or Space to plan a barrier. Each committed patrol turn saves in this browser. During replay, use Try a different move to play an alternate continuation and compare both outcomes. Trials last only for this visit.</p>');
  $("journal").onclick=log;$("close").onclick=()=>$("dialog").close();$("forecast").onchange=render;
  $("columns").innerHTML=[..."ABCDEFGH"].map(x=>"<span>"+x+"</span>").join("");
  $("rows").innerHTML=[1,2,3,4,5,6].map(x=>"<span>"+x+"</span>").join("");
  for(const [label,type] of [["Front","*"],["Forecast","?"],["Site","1"],["Barrier","="],["Water","~"],["Ash","x"]]){
    const item=document.createElement("span"),icon=document.createElement("canvas");icon.setAttribute("aria-hidden","true");
    paintTile(icon,type==="?"?".":type,5,type==="?",false);item.append(icon,document.createTextNode(label));$("legend").append(item);
  }
  render();
})();
