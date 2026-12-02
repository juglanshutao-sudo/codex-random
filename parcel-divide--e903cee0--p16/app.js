"use strict";
(() => {
  const E=Parcel, $=id=>document.getElementById(id), key="parcel-divide-survey-v1";
  const blank=()=>({events:[],best:null,draft:null});
  const db={v:1,active:0,books:E.orchards.map(blank)};
  let message="", replay=null, studyIndex=null, o, book, mill, state, cut, pick, places, lastTrigger;
  const leftName=i=>String.fromCharCode(65+i);
  const labelLine=c=>c.axis==="v"?leftName(c.line-1)+" / "+leftName(c.line):c.line+" / "+(c.line+1);
  const splitLabel=c=>(c.axis==="v"?"Columns ":"Rows ")+labelLine(c);
  function load(){
    try{
      const raw=localStorage.getItem(key);
      if(!raw)return;
      const d=JSON.parse(raw);
      if(d?.v!==1||!Array.isArray(d.books)||!Number.isInteger(d.active)||!E.orchards[d.active])throw Error();
      db.active=d.active;
      d.books.slice(0,E.orchards.length).forEach((b,i)=>{
        try {
          E.legalHistory(E.orchards[i],b.events);
          db.books[i].events=b.events;
          db.books[i].draft=b.draft;
          if(b.best && !E.legalHistory(E.orchards[i],b.best).rect)db.books[i].best=b.best;
        }catch{message="One orchard record could not be read. Its playable survey has been restored.";}
      });
    }catch{message="Saved progress could not be read. You can play a fresh survey.";}
  }
  function save(){
    book.draft=state.rect ? {axis:cut.axis,line:cut.line,pick}:null;
    try{localStorage.setItem(key,JSON.stringify(db));}
    catch{message="Browser storage is unavailable. This survey will last for this tab only.";showNotice();}
  }
  function showNotice(){ $("notice").hidden=!message; $("notice").textContent=message; }
  function enter(i){
    db.active=i;o=E.orchards[i];book=db.books[i];mill=E.solver(o,1);replay=null;
    state=E.legalHistory(o,book.events);prepare(book.draft);
  }
  function prepare(draft){
    if(!state.rect){cut=null;pick=0;return;}
    places=E.cuts(state.rect);
    if(state.cutter===1)cut=mill.cut(state);
    else {
      const [x,y,X,Y]=state.rect, axis=X-x>=Y-y?"v":"h";
      const center=axis==="v"?(x+X)/2:(y+Y)/2;
      cut=places.find(c=>c.axis===draft?.axis && c.line===draft?.line)
        ||places.find(c=>c.axis===axis && c.line===Math.floor(center))||places[0];
    }
    pick=(draft?.pick===1)?1:0;
  }
  function displayState(){return replay===null?state:E.legalHistory(o,book.events.slice(0,replay));}
  function render(focus){
    const s=displayState(),playing=replay===null&&!!s.rect;
    $("issue").textContent="Orchard contract "+String(db.active+1).padStart(2,"0")+" / 03";
    $("name").textContent=o.name;
    $("mission").textContent="Gather "+o.goal+" points before the orchard is divided.";
    $("mapsize").textContent=o.rows[0].length+" × "+o.rows.length+" plots";
    $("you").textContent=s.scores[0];$("mill").textContent=s.scores[1];
    $("tariff").innerHTML=o.prices[0].map((v,i)=>'<span class="price">'+FruitArt(i)+'<span>'+v+'<small>'+E.fruits[i]+'</small></span></span>').join("");
    $("ledger-note").textContent=s.rect?"Your contract target is "+o.goal+" points.":"Contract "+(s.scores[0]>=o.goal?"fulfilled":"missed")+" · target "+o.goal+" points";
    draw(s,playing);
    if(replay!==null) drawReplay(s); else if(playing) drawAction(); else drawEnding();
    drawHistory(s);
    $("jump").textContent=replay!==null?"Playback ↓":playing?(s.cutter?"Choose parcel ↓":"Adjust cut ↓"):"Result ↓";
    $("jump").onclick=()=>{
      const panel=$("control").closest(".action");
      panel.scrollIntoView({block:"start"});
      panel.querySelector("button:not(:disabled)")?.focus({preventScroll:true});
    };
    showNotice();
    if(focus){const target=$(focus);if(target&&!target.disabled)target.focus({preventScroll:true});}
  }
  function draw(s,playing,studyEvent=null){
    const board=$("board"),w=o.rows[0].length,h=o.rows.length;
    const r=s.rect, current=playing?cut:studyEvent, parts=current?E.halves(r,current):null;
    const style=$("boardwrap").style;
    style.setProperty("--w",w);style.setProperty("--h",h);style.setProperty("--ratio",w+"/"+h);style.setProperty("--mapwidth",(360*w/h)+"px");
    $("cols").innerHTML=Array.from({length:w},(_,i)=>"<span>"+leftName(i)+"</span>").join("");
    $("rows").innerHTML=Array.from({length:h},(_,i)=>"<span>"+(i+1)+"</span>").join("");
    const html=[];
    for(let y=0;y<h;y++)for(let x=0;x<w;x++){
      const f=Number(o.rows[y][x]),owned=s.plots.find(p=>E.contains(p.r,x,y));
      const half=parts ? parts.findIndex(p=>E.contains(p,x,y)):-1;
      const chosen=playing ? s.cutter && half===pick : !!studyEvent && half===studyEvent.pick;
      const marker=half>=0 && x===parts[half][0] && y===parts[half][1];
      const name=leftName(x)+(y+1)+", "+E.fruits[f]+", "+o.prices[0][f]+" points"+(owned?", "+(owned.who?"mill":"yours"):half>=0?", parcel "+leftName(half):"");
      html.push('<div class="tree '+(owned?"owned "+(owned.who?"mill":"you"):"")+(half===1?" b":"")+(chosen?" chosen":"")+(playing && half>=0?" choose":"")+'" data-x="'+x+'" data-y="'+y+'" role="img" aria-label="'+name+'" title="'+name+'">'+(marker?'<span class="plot-id">'+leftName(half)+'</span>':'')+FruitArt(f)+(owned?'<span class="mark">'+(owned.who?"M":"Y")+'</span>':'')+'</div>');
    }
    if(current){
      const v=current.axis==="v";
      const pos=v?'left:'+100*current.line/w+'%;top:'+100*r[1]/h+'%;height:'+100*(r[3]-r[1])/h+'%':'top:'+100*current.line/h+'%;left:'+100*r[0]/w+'%;width:'+100*(r[2]-r[0])/w+'%';
      html.push('<div class="cutline '+current.axis+'" style="'+pos+'"></div>');
    }
    board.innerHTML=html.join("");
    $("map-key").innerHTML=(playing?'<span><i class="linekey"></i>'+(s.cutter?"Mill’s boundary":"Proposed boundary")+'</span>':studyEvent?'<span><i class="linekey"></i>Studied boundary</span>':'')+(s.plots.length?'<span><i class="swatch you"></i>Y · You</span><span><i class="swatch mill"></i>M · Mill</span>':'');
  }
  function stamp(n,label){
    $("turn").textContent=label;
    $("pips").innerHTML=Array.from({length:o.depth},(_,i)=>'<i class="'+(i<n?"on":"")+'"></i>').join("");
  }
  function button(id,content,cls,attr=""){return '<button id="'+id+'" class="'+cls+'" '+attr+'>'+content+'</button>';}
  function drawAction(){
    const n=state.turns.length+1,isCut=state.cutter===0;
    stamp(n,"Turn "+n+" of "+o.depth+" · "+(isCut?"You cut":"You choose"));
    $("actiontitle").textContent=isCut?"Draw a boundary":"Pick your parcel";
    $("instruction").textContent=isCut?(state.left===1?"Make the final cut. The mill banks one side and you receive the other.":"Divide the active land. The mill banks one side and cuts the rest."):(state.left===1?"Bank one side. The mill receives every tree on the other side.":"The mill has drawn its line. Bank a side and cut what remains.");
    const opts=places.filter(c=>c.axis===cut.axis),index=opts.findIndex(c=>c.line===cut.line);
    let str="";
    if(isCut){
      str='<div class="seg" role="group" aria-label="Boundary direction">'+["v","h"].map((a,i)=>button("axis-"+a,(i?"─  Horizontal":"│  Vertical"),"",(!places.some(c=>c.axis===a)?"disabled ":"")+'aria-pressed="'+(cut.axis===a)+'"')).join("")+'</div><div class="roll">'+button("prev","−","","aria-label=\"Previous boundary\" "+(index===0?"disabled":""))+'<span>'+splitLabel(cut)+'</span>'+button("next","+","","aria-label=\"Next boundary\" "+(index===opts.length-1?"disabled":""))+'</div>';
    }else str='<p class="smallcaps">'+splitLabel(cut)+' · Your choices</p>';
    str+='<p class="preview-label"><b>Your parcel values</b> · Mill prices are private</p><div class="offers">'+E.halves(state.rect,cut).map((r,i)=>{
      const content='<b>'+leftName(i)+'</b>'+E.worth(o,r,0)+' pts';
      return isCut?'<span class="offer" title="Value at your tariff">'+content+'</span>':button("pick-"+i,content,"offer",'aria-pressed="'+(i===pick)+'" aria-label="Select parcel '+leftName(i)+', '+E.worth(o,r,0)+' points"');
    }).join("")+'</div>';
    str+=button("commit",(isCut?"Offer this cut":"Bank parcel "+leftName(pick))+'<span aria-hidden="true">→</span>',"primary");
    $("control").innerHTML=str;
    if(isCut){
      ["v","h"].forEach(a=>$("axis-"+a).onclick=()=>{const arr=places.filter(c=>c.axis===a);if(arr.length){cut=arr[Math.floor((arr.length-1)/2)];change("axis-"+a);}});
      $("prev").onclick=()=>{if(index>0){cut=opts[index-1];change(index===1?"next":"prev");}};
      $("next").onclick=()=>{if(index<opts.length-1){cut=opts[index+1];change(index===opts.length-2?"prev":"next");}};
    }else [0,1].forEach(i=>$("pick-"+i).onclick=()=>{pick=i;change("pick-"+i);});
    $("commit").onclick=commit;
  }
  function change(focus){save();render(focus);$("live").textContent=state.cutter?"Selected parcel "+leftName(pick):splitLabel(cut);}
  $("board").onclick=e=>{
    if(!state.rect||replay!==null)return;
    const t=e.target.closest(".tree");if(!t)return;
    const x=+t.dataset.x,y=+t.dataset.y;
    if(!E.contains(state.rect,x,y))return;
    if(state.cutter)pick=E.halves(state.rect,cut).findIndex(p=>E.contains(p,x,y));
    else {
      const b=t.getBoundingClientRect(),v=cut.axis==="v";
      const seam=v ? x+(e.clientX-b.left>b.width/2?1:0):y+(e.clientY-b.top>b.height/2?1:0);
      cut=places.filter(c=>c.axis===cut.axis).sort((a,z)=>Math.abs(a.line-seam)-Math.abs(z.line-seam))[0];
    }
    change();
  };
  function commit(){
    const event={...cut,pick:state.cutter?pick:mill.pick(state,cut)};
    state=E.apply(o,state,event);book.events.push(event);
    if(!state.rect && (!book.best || state.scores[0]>E.legalHistory(o,book.best).scores[0]))book.best=book.events.slice();
    prepare(null);save();render();
    $("live").textContent=turnText(state.turns.at(-1))+" "+$("actiontitle").textContent;
    (state.rect?$("commit"):$("review")).focus({preventScroll:true});
  }
  function drawEnding(){
    stamp(state.turns.length,"Survey complete");const score=state.scores[0];
    $("actiontitle").textContent=score>=o.goal?"Contract fulfilled":"Contract missed";
    $("instruction").textContent="You banked "+score+" of the "+o.goal+" points needed. The mill banked "+state.scores[1]+" at its own tariff.";
    $("control").innerHTML='<div class="stack">'+button("review",'Watch recorded turns <span>→</span>',"primary")+button("retry","Start a new attempt","outline")+button("openchapters","Browse orchards","outline")+'</div><p class="tariff-reveal"><b>Mill tariff</b> · '+E.fruits.map((f,i)=>f+' '+o.prices[1][i]).join(", ")+'</p>';
    $("review").onclick=()=>{replay=0;studyIndex=null;render("forward");};$("retry").onclick=()=>{book.events=[];enter(db.active);save();render("commit");};$("openchapters").onclick=openContracts;
  }
  function drawReplay(s){
    stamp(replay,"Survey replay");$("actiontitle").textContent=replay?"After turn "+replay:"Opening field";
    $("instruction").textContent=replay?turnText(s.turns.at(-1)):"Both baskets are empty. Step through the saved decisions.";
    $("control").innerHTML='<div class="roll">'+button("back","←","","aria-label=\"Previous replay turn\" "+(!replay?"disabled":""))+'<span>'+replay+' / '+book.events.length+'</span>'+button("forward","→","","aria-label=\"Next replay turn\" "+(replay===book.events.length?"disabled":""))+'</div>'+button("exitreplay","Return to survey","outline");
    $("back").onclick=()=>{replay--;studyIndex=null;render(replay?"back":"forward");};
    $("forward").onclick=()=>{replay++;studyIndex=null;render(replay===book.events.length?"back":"forward");};
    $("exitreplay").onclick=()=>{replay=null;studyIndex=null;render(state.rect?"commit":"review");};
    if(!state.rect)drawStudy(s);
  }
  function sameEvent(a,b){return a.axis===b.axis && a.line===b.line && a.pick===b.pick;}
  function actionLabel(s,e){return s.cutter===0?splitLabel(e):"Bank parcel "+leftName(e.pick);}
  function drawStudy(s){
    const box=document.createElement("section");
    box.className="study";
    const tariff='<p class="tariff-reveal"><b>Revealed mill tariff</b><br>'+E.fruits.map((f,i)=>f+' '+o.prices[1][i]).join(" · ")+'</p>';
    if(!s.rect){
      const top=Math.max(...E.study(o,E.initial(o)).map(option=>option.ceiling));
      box.innerHTML='<h3>Closing account</h3><p>You finished on <b>'+s.scores[0]+' points</b>. The best possible finish against these mill decisions was <b>'+top+'</b>.</p>'+tariff;
    }else{
      const options=E.study(o,s),saved=book.events[replay];
      const actual=options.findIndex(option=>sameEvent(option.event,saved));
      const index=studyIndex??actual;
      const selected=options[index], chosen=selected.event,delta=selected.ceiling-options[actual].ceiling;
      const [a,b]=E.halves(s.rect,chosen);
      const reply=s.cutter===0?"The mill banks "+leftName(chosen.pick)+" for "+E.worth(o,[a,b][chosen.pick],1)+" at its tariff.":"You bank "+leftName(chosen.pick)+" for "+E.worth(o,[a,b][chosen.pick],0)+" at your tariff.";
      const menu=options.map((alt,i)=>'<option value="'+i+'" '+(i===index?"selected":"")+'>'+actionLabel(s,alt.event)+(i===actual?" · recorded":"")+'</option>').join("");
      let compare="Recorded decision";
      if(index!==actual) compare=delta===0?"Same best finish as your recorded choice":Math.abs(delta)+" pts "+(delta>0?"above":"below")+" your recorded choice ("+options[actual].ceiling+" pts)";
      box.innerHTML='<h3>Study turn '+(replay+1)+'</h3><label for="alternate">Compare decisions</label><select id="alternate">'+menu+'</select><p id="reply">'+reply+'</p><div class="study-total"><span>Best possible finish</span><strong id="ceiling">'+selected.ceiling+' pts</strong></div><p id="advantage">'+compare+'</p><p class="study-help">Each finish assumes your best later moves against the same mill policy.</p>'+tariff;
      draw(s,false,chosen);
    }
    $("control").append(box);
    if($("alternate"))$("alternate").onchange=e=>{studyIndex=Number(e.target.value);render("alternate");};
  }

  function turnText(t){
    const who=t.cutter===0?"The mill":"You", owner=1-t.cutter;
    const line=(t.axis==="v"?"columns ":"rows ")+labelLine(t);
    let entry=(t.cutter===0?"You cut":"The mill cut")+" between "+line+". "+who+" banked "+leftName(t.pick)+" for "+E.worth(o,t.parts[t.pick],owner)+" points.";
    if(t.settled)entry+=" "+(t.cutter===0?"You":"The mill")+" received the remaining "+E.worth(o,t.parts[1-t.pick],t.cutter)+" points.";
    return entry;
  }
  function drawHistory(s){
    const area=$("historyarea");
    if(!s.turns.length){area.innerHTML="";return;}
    area.innerHTML='<h2>Survey notes</h2>'+s.turns.map((t,i)=>'<div class="historyrow"><b>'+(i+1)+'.</b> '+turnText(t)+'</div>').join("");
    if(replay===null&&state.rect){area.insertAdjacentHTML("beforeend",button("inspect","Watch recorded turns","quiet"));$("inspect").onclick=()=>{replay=0;render("forward");};}
  }
  function showDialog(markup){
    lastTrigger=document.activeElement;$("dialogbody").innerHTML=markup;$("dialog").showModal();$("close").focus();
  }
  function openContracts(){
    showDialog('<h2>Orchard contracts</h2>'+E.orchards.map((v,i)=>{
      const b=db.books[i],completed=b.best?E.legalHistory(v,b.best).scores[0]:null;
      const badge=completed===null?(b.events.length?"In progress":"Open"):"Best "+completed+" / "+v.goal;
      return '<button class="chapter" data-chapter="'+i+'"><span><strong>'+v.name+'</strong><small>'+v.landscape+' · target '+v.goal+'</small></span><span class="badge">'+badge+' →</span></button>';
    }).join(""));
    $("dialogbody").querySelectorAll(".chapter").forEach(b=>b.onclick=()=>{$("dialog").close();enter(+b.dataset.chapter);save();render();$("contracts").focus();});
  }
  $("contracts").onclick=openContracts;
  $("rules").onclick=()=>showDialog('<h2>How to play</h2><p>Fill your own harvest contract. Each tree pays the price in your tariff. The mill has a different private tariff.</p><ol><li><b>Cut.</b> Place one straight boundary through the active rectangle. Preview A and B at your own prices.</li><li><b>Choose.</b> The other player banks one entire side and becomes the next cutter of the remaining land.</li><li><b>Settle.</b> On the last cut, or when just one tree remains, the last cutter banks the remainder. Meet your target to fulfill the contract.</li></ol><p>The mill plays for the points it can guarantee against any reply. Its tariff is revealed at settlement. Every orchard keeps your progress on this browser.</p>');
  $("close").onclick=()=>$("dialog").close();
  $("dialog").addEventListener("close",()=>{if(lastTrigger?.isConnected)lastTrigger.focus();});
  load();enter(db.active);render();if(message)showNotice();
})();
