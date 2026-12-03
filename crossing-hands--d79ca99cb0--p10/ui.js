"use strict";
(() => {
  const $=id=>document.getElementById(id);
  const key="circular-post/v1", names=["Letter","Parcel"], icons=["letter","parcel"];
  const tone=["#205f73","#a94731"], colors=["Blue","Red"];
  const pad=n=>String(n).padStart(2,"0"), idLabel=id=>String.fromCharCode(65+id);
  const icon=c=>'<svg class="icon" aria-hidden="true"><use href="#'+icons[c]+'"/></svg>';
  const blanks=()=>({version:1,level:0,drafts:{},best:{}});
  let storageNotice="";
  function read() {
    let raw;
    try {
      raw=localStorage.getItem(key);
      if(!raw) return blanks();
      const data=JSON.parse(raw);
      if(!data||data.version!==1) throw new Error();
      const out=blanks();
      if(Number.isInteger(data.level)&&Routes[data.level]) out.level=data.level;
      Routes.forEach((l,i)=>{
        if(Hands.validPlan(l,data.drafts?.[i])) out.drafts[i]=data.drafts[i];
        const best=data.best?.[i];
        if(Hands.validPlan(l,best)&&Hands.solved(Hands.trace(l,best).at(-1))) out.best[i]=best;
      });
      return out;
    } catch {
      storageNotice=raw?"Saved data could not be read. A new round is ready.":"Local saving is unavailable in this browser.";
      return blanks();
    }
  }
  const data=read();
  let index=data.level, queue=data.drafts[index]?.slice()||[];
  let mode="plan", completed=0, states=[], progress=0, frame=0, last=0;
  let replayOnly=false;
  let current=Hands.start(Routes[index]);
  const level=()=>Routes[index];
  function save() {
    data.level=index;
    if(!replayOnly) data.drafts[index]=[...queue];
    try {localStorage.setItem(key,JSON.stringify(data));}
    catch {storageNotice="Local saving is unavailable in this browser.";}
    $("storemsg").textContent=storageNotice;
  }
  function point(a,r) {
    const theta=a*Math.PI/6;
    return [220+r*Math.sin(theta),210-r*Math.cos(theta)];
  }
  function fixedDial(board=$("dial")) {
    const prefix=board.id==="dial"?"":"bench-";
    let svg='<circle cx="220" cy="213" r="189" fill="#819581" opacity=".28"/><circle cx="220" cy="210" r="190" fill="#eff0df" stroke="#506654" stroke-width="2"/><circle cx="220" cy="210" r="185" fill="#f9f6e8" stroke="#8b9c85"/><circle cx="220" cy="210" r="130" fill="#eeedda" stroke="#b4bba6"/><circle cx="220" cy="210" r="120" fill="none" stroke="#bcc4ae" stroke-dasharray="2 5"/><circle cx="220" cy="210" r="82" fill="none" stroke="#c8cbb5"/>';
    for(let j=0;j<60;j++){
      const major=j%5===0, [x,y]=point(j/5,181), [u,v]=point(j/5,major?166:174);
      svg+='<path d="M'+x+' '+y+'L'+u+' '+v+'" stroke="'+(major?'#3c5149':'#829283')+'" stroke-width="'+(major?2.6:1)+'"/>';
    }
    for(let n=0;n<12;n++){
      const [x,y]=point(n,148);
      svg+='<text x="'+x+'" y="'+(y+6.5)+'" text-anchor="middle" fill="#2f423a" font-family="Georgia,serif" font-size="22">'+pad(n)+'</text>';
    }
    svg+='<g fill="#89987f" font-family="Georgia,serif" text-anchor="middle"><path d="M179 262h22m38 0h22" stroke="#a4ae95"/><text x="220" y="265" font-size="12" font-style="italic">Post</text></g><g id="'+prefix+'targets" data-part="targets"></g><g id="'+prefix+'hands" data-part="hands"></g><circle cx="220" cy="210" r="13" fill="#304139" stroke="#f7f2da" stroke-width="3"/><circle cx="220" cy="210" r="4" fill="#cdb47c"/>';
    board.innerHTML=svg;
  }
  function draw(pos,load,stampProgress,board=$("dial")) {
    let marks="";
    for(let cargo=0;cargo<2;cargo++){
      const n=level().routes[cargo][stampProgress[cargo]];
      if(n===undefined) continue;
      const [x,y]=point(n,195);
      marks+='<g transform="translate('+x+' '+y+')"><rect x="-12" y="-11" width="24" height="22" rx="3" fill="#32443c"/><use href="#'+icons[cargo]+'" x="-8" y="-8" width="16" height="16" color="#fff9eb"/></g>';
    }
    board.querySelector('[data-part="targets"]').innerHTML=marks;
    const radii=[120,82];
    let hands="";
    pos.forEach((angle,i)=>{
      const r=radii[i], [x,y]=point(angle,r);
      hands+='<path transform="rotate('+angle*30+' 220 210)" d="M214 225 L210 213 L215 '+(210-r)+' L225 '+(210-r)+' L230 213 L226 225 Z" stroke="#f7f2dc" stroke-width="2" fill="'+tone[i]+'"/><circle cx="'+x+'" cy="'+y+'" r="15" fill="'+tone[i]+'" stroke="#f7f2dc" stroke-width="2"/>';
      if(load[i]!==null) hands+='<use href="#'+icons[load[i]]+'" x="'+(x-9)+'" y="'+(y-9)+'" width="18" height="18" color="white"/>';
      else hands+='<circle cx="'+x+'" cy="'+y+'" r="3" fill="#f5f0db"/>';
    });
    board.querySelector('[data-part="hands"]').innerHTML=hands;
  }
  function positionText(s) {
    return s.pos.map((n,i)=>colors[i]+" "+pad(n)+" · "+(s.load[i]===null?"empty":names[s.load[i]].toLowerCase())).join("   /   ");
  }
  function renderRecord() {
    const completedStates=states.slice(1,completed+1);
    $("log").innerHTML=completedStates.map((state,i)=>{
      const card=level().deck[queue[i]];
      const events=PostScore.cardEvents(states[i],state,card);
      const count=state.exchanges.length;
      const details=events.map(e=>'<div class="entry"><span class="time">t = '+e.time+'</span><div><strong>'+e.title+'</strong><span>'+e.detail+'</span></div></div>').join("");
      return '<li><details '+(i===completed-1?'open':'')+'><summary>Card '+idLabel(queue[i])+' · '+count+(count===1?' exchange':' exchanges')+'</summary><div class="eventlist"><p>Departure · '+positionText(states[i])+'</p>'+details+'<p>After arrival · '+PostScore.owners(state.load)+'</p></div></details></li>';
    }).join("");
  }
  function status(title,detail) {
    $("status").textContent=title;
    $("detail").textContent=detail;
  }
  function isLive() {return mode==="running"||mode==="paused";}
  function view() {
    const l=level(), planning=mode==="plan";
    $("levelcount").textContent=pad(index+1)+"/"+pad(Routes.length);
    $("routeid").textContent="DISPATCH NO. "+pad(index+1);
    $("par").textContent="PAR / "+l.par+" CARDS";
    $("routename").textContent=l.name;$("note").textContent=l.note;
    $("slips").innerHTML=names.map((nm,c)=>'<div class="slip">'+icon(c)+'<strong>'+nm+'</strong><span class="stops" aria-label="'+nm+' route">'+l.routes[c].map((n,j)=>(j?' → ':'')+'<span class="stop '+(current.progress[c]>j?'done':'')+'">'+pad(n)+'</span>').join("")+'</span></div>').join("");
    $("remaining").textContent=(l.deck.length-queue.length)+" remaining";
    if($("deck").children.length!==l.deck.length){
      $("deck").replaceChildren(...l.deck.map((card,id)=>{
        const b=document.createElement("button");
        b.className="card";
        b.setAttribute("aria-label","Queue card "+idLabel(id)+", blue clockwise "+card.move[0]+", red counterclockwise "+card.move[1]);
        b.innerHTML='<small>'+idLabel(id)+'</small><span class="blue">↻'+card.move[0]+'</span><span class="red">↺'+card.move[1]+'</span>';
        b.onclick=()=>{if(mode!=="plan"||queue.includes(id))return; queue.push(id);save();view();};
        return b;
      }));
    }
    Array.from($("deck").children).forEach((b,id)=>b.disabled=!planning||queue.includes(id));
    $("queue").innerHTML=queue.length?queue.map((id,i)=>'<span class="queued '+((isLive()&&i===completed)?'active':'')+'">'+idLabel(id)+'</span>').join('<span aria-hidden="true">›</span>'):"Choose the first card";
    $("inspect").disabled=isLive();
    $("undo").disabled=isLive()||(planning&&!queue.length);
    $("undo").textContent=mode==="done"?"Edit queue":"↶ Undo";
    const won=mode==="done"&&Hands.solved(current);
    $("run").disabled=planning&&!queue.length;
    $("run").textContent=planning?"▶  Run dispatch":mode==="running"?"Ⅱ  Pause":mode==="paused"?"▶  Resume":won&&index<Routes.length-1?"Next route  →":"Edit dispatch";
    const secondary=$("action2");secondary.hidden=planning;
    secondary.textContent=isLive()?"Stop & edit":"↻  Replay";
    if(planning) status("At the depot",positionText(current));
    else if(mode==="done")status(won?"Both items delivered":"Route unfinished",won?completed+" cards used · par "+l.par+" · best "+data.best[index]?.length:positionText(current)+". Edit the queue and try again.");
    else status((mode==="paused"?"Paused · ":"")+"Card "+idLabel(queue[completed])+" in transit","Move "+(completed+1)+" of "+queue.length+" · both hands move together.");
    draw(current.pos,current.load,current.progress);
    $("dial").setAttribute("aria-label",positionText(current));
    $("logwrap").hidden=!completed;
    $("logcount").textContent=completed+" / "+queue.length+" CARDS";
    renderRecord();
    $("storemsg").textContent=storageNotice;
    $("bestcount").textContent=Object.keys(data.best).length+" / "+Routes.length+" ROUTES DELIVERED";
  }
  const reduce=window.matchMedia("(prefers-reduced-motion: reduce)");
  function animate(now){
    if(mode!=="running")return;
    if(!last)last=now;
    progress=Math.min(1,progress+Math.min(90,now-last)/(reduce.matches?230:1200));last=now;
    const before=states[completed],after=states[completed+1],move=level().deck[queue[completed]].move;
    const swaps=after.exchanges.filter(e=>e.time<=progress).length;
    if(!reduce.matches){
      draw([before.pos[0]+move[0]*progress,before.pos[1]-move[1]*progress],swaps%2?[...before.load].reverse():before.load,before.progress);
    }
    if(progress===1){
      completed++;current=after;progress=0;
      if(Hands.solved(current)||completed===queue.length){
        mode="done";
        if(Hands.solved(current)&&(!data.best[index]||completed<data.best[index].length))data.best[index]=queue.slice(0,completed);
        save();view();return;
      }
      view();
    }
    frame=requestAnimationFrame(animate);
  }
  function play(){
    cancelAnimationFrame(frame);completed=0;progress=0;last=0;
    states=Hands.trace(level(),queue);current=states[0];mode="running";view();
    frame=requestAnimationFrame(animate);
  }
  function resetRound(){if(replayOnly){queue=[...(data.drafts[index]||[])];replayOnly=false;} cancelAnimationFrame(frame);completed=0;progress=0;states=[];current=Hands.start(level());mode="plan";view();}
  function change(i,best=false){
    replayOnly=false;index=i;queue=[...(data.drafts[i]||[])];
    $("deck").replaceChildren();resetRound();save();
    if(best){replayOnly=true;queue=[...data.best[i]];play();}
  }
  $("run").onclick=()=>{
    if(mode==="plan")play();
    else if(mode==="running"){mode="paused";cancelAnimationFrame(frame);$("run").textContent="▶  Resume";status("Paused on card "+idLabel(queue[completed]),"Resume to continue, or stop and edit your program.");}
    else if(mode==="paused"){mode="running";last=0;$("run").textContent="Ⅱ  Pause";status("Card "+idLabel(queue[completed])+" in transit","Move "+(completed+1)+" of "+queue.length+".");frame=requestAnimationFrame(animate);}
    else if(Hands.solved(current)&&index<Routes.length-1)change(index+1);
    else resetRound();
  };
  $("action2").onclick=()=>isLive()?resetRound():play();
  $("undo").onclick=()=>{if(mode==="done"){resetRound();return;} if(mode==="plan"){queue.pop();save();view();}};
  const modal=$("modal");
  function open(title,contents) {
    if(mode==="running")$("run").click();
    $("modalbody").innerHTML='<h2 id="modal-title">'+title+'</h2>'+contents;
    modal.showModal();
  }
  $("close").onclick=()=>modal.close();
  $("rules").onclick=()=>open("How to dispatch",'<ol><li>Stops run clockwise from 00 to 11. Blue moves clockwise (↻), red counterclockwise (↺). Each card gives their individual distances.</li><li>When the hands meet, the couriers trade their loads. An empty hand can receive an item. A full turn can cause a second trade.</li><li>At the end of each card, items receive their next stamp or are delivered. Passing over a stop does not count. An endpoint meeting exchanges loads first.</li><li>Queue cards and run them. The small icons outside the dial mark each item’s next stop. Match every stop on both delivery slips in order. Fewer cards earn a better record.</li></ol>');
  $("choose").onclick=()=>{
    open("Route book",Routes.map((l,i)=>'<button class="levelbtn" data-route="'+i+'"><strong><b>'+pad(i+1)+'</b>　'+l.name+'</strong><span>'+(data.best[i]?'✓ BEST '+data.best[i].length:'PAR '+l.par)+'</span></button>').join("")+(data.best[index]?'<p><button class="dialogbutton" id="best">Replay this route’s best</button></p>':''));
    $("modalbody").querySelectorAll("[data-route]").forEach(b=>b.onclick=()=>{modal.close();change(Number(b.dataset.route));});
    if($("best"))$("best").onclick=()=>{modal.close();change(index,true);};
  };
  $("inspect").onclick=()=>{
    if(isLive()) return;
    PostBench.open({
      modal, openDialog:open, level:level(), queue, fixedDial, draw,
      onApply:plan=>{
        replayOnly=false;
        queue=[...plan];
        resetRound();
        save();
        $("inspect").focus();
      }
    });
  };
  fixedDial();view();
})();
