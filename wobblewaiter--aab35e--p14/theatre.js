"use strict";
(() => {
  const $=q=>document.querySelector(q);
  const {acts,band,motifs,actions,labels}=Supper;
  const roman=["I","II","III","IV"], numerals=["一","二","三","四"];
  const keys={L:"← / A",R:"→ / D",F:"F",T:"T",S:"S",W:"空格",C:"C"};
  const keymap={ArrowLeft:"L",ArrowRight:"R",a:"L",d:"R",f:"F",t:"T",s:"S",w:"W"," ":"W",c:"C"};
  const storage="tilting-plate-season-1";
  let book={};
  try{const value=JSON.parse(localStorage.getItem(storage)||"{}");if(value&&typeof value==="object")book=value;}catch{}
  let live=Supper.start(),replay=null,notice="";
  const view=()=>replay?replay.state:live;
  function button(text,click,attrs={}){
    const b=document.createElement("button");b.textContent=text;b.type="button";b.onclick=click;
    Object.assign(b,attrs);return b;
  }
  const actButtons=acts.map((a,i)=>{
    const b=button("",()=>changeAct(i));b.dataset.act=i;b.innerHTML='<span class="roman">'+roman[i]+'</span>'+a.part;$("#acts").append(b);return b;
  });
  function record(){
    const i=live.act,score=Supper.score(live),previous=book[i]?.best;
    book[i]={best:Number.isFinite(previous)?Math.max(score,previous):score,last:live.log.join(""),title:Supper.curtain(live).title,score};
    try{localStorage.setItem(storage,JSON.stringify(book));}catch{}
  }
  function changeAct(i){live=Supper.start(i);replay=null;notice="";$("#takes").open=false;render();}
  function command(a){
    if(replay||live.ended)return;
    const r=Supper.step(live,a);live=r.state;notice=r.message;
    if(r.ok&&live.ended)record();
    render();
  }
  function beginReplay(sequence,name){
    if(typeof sequence!=="string"||!sequence.length)return;
    try{const end=Supper.play(live.act,sequence);if(!end.ended)return;}catch{return;}
    replay={seq:sequence,at:0,state:Supper.start(live.act),name};notice="";render();
  }
  function nextFrame(){
    if(!replay||replay.at>=replay.seq.length)return;
    const a=replay.seq[replay.at++];replay.state=Supper.step(replay.state,a).state;render();
  }
  function endReplay(){replay=null;notice="";render();}
  function positions(s){
    const strip=$("#positions");strip.style.setProperty("--count",s.plates.length);
    strip.innerHTML=s.plates.map((p,i)=>{
      const label=Supper.motifs[p.id];
      const life=p.where==="rod"?(p.lean?(p.braced?"已托住":"余 "+(p.grace-p.lean)+" 拍"):"平稳"):({hand:"双手端盘",broken:"落地碎裂",fed:"已经送达",returned:"失单退盘"})[p.where];
      const speed=p.where==="rod"?'速 '+p.speed+' / −'+p.decay:"杆已空";
      return '<div class="position '+(s.pos===i?'here':'')+'" aria-label="'+Supper.station(i)+' '+label[1]+' '+life+'"><b>'+['①','②','③','④','⑤'][i]+' '+label[0]+' '+label[1]+'</b><small>'+speed+'</small><em class="'+(p.lean&&p.where==="rod"?"danger":"")+'">'+(p.where==="rod"&&p.lean?'⌁ ':'')+life+'</em></div>';
    }).join("");
  }
  function orderList(s){
    $("#orders").innerHTML=acts[s.act].orders.map(([id,who,pos,first,last])=>{
      const when=Supper.orderState(s,[id,who,pos,first,last]).reason;
      return '<li><div class="ordername"><span class="flower">'+motifs[id][0]+'</span>'+motifs[id][1]+' · '+band[who][0]+'</div><p>'+Supper.station(pos)+'　｜　第 '+first+'–'+last+' 拍</p><p class="window">'+when+'</p></li>';
    }).join("");
  }
  const actionButtons=actions.map(a=>{
    const b=button("",()=>command(a));b.dataset.action=a;b.innerHTML=labels[a]+'<kbd>'+keys[a]+'</kbd>';$("#actions").append(b);return b;
  });
  const nextButton=button("下一录制拍 →",nextFrame,{className:"replay",id:"replay-next"});
  const returnButton=button("返回自己的演出",endReplay,{className:"replay",id:"replay-return"});
  $("#actions").append(nextButton,returnButton);
  // Author styles for grid buttons set display. A hidden control must stay outside the tab order.
  function controls(s){
    actionButtons.forEach((b,i)=>{
      b.hidden=!!replay||s.ended||(actions[i]==="C"&&!!Supper.reason(s,"C"));
      if(actions[i]==="T")b.firstChild.data=Supper.heldLost(s)?"退盘":"撤盘";
      const error=Supper.reason(s,actions[i]);b.setAttribute("aria-disabled",String(!!error));b.title=error||labels[actions[i]]+"，经过一拍";
    });
    nextButton.hidden=!replay;returnButton.hidden=!replay;
    nextButton.disabled=!!replay&&replay.at===replay.seq.length;
    nextButton.textContent=nextButton.disabled?"录制结束":"下一录制拍 →";
  }
  function tapes(i){
    const target=$("#tapes"),signature=i+":"+(book[i]?.last||"");
    if(target.dataset.signature===signature)return;
    target.dataset.signature=signature;target.replaceChildren();
    const choices=[["新手",Recordings.safe[i]],["险救",Recordings.high[i]]];
    if(i===0)choices.push(["错过休止",Recordings.miss[0]]);
    if(book[i]?.last)choices.push(["我的上一场",book[i].last]);
    for(const [label,seq] of choices)target.append(button(label,()=>beginReplay(seq,label)));
  }
  let endingKey="";
  function ending(s){
    const el=$("#ending");el.hidden=!s.ended;
    if(!s.ended){endingKey="";return;}
    const key=[s.act,s.log.join(""),replay?"tape":"live"].join("|");
    if(key===endingKey)return;endingKey=key;
    const end=Supper.curtain(s);
    el.innerHTML='<p class="kicker">第'+numerals[s.act]+'幕尾声 · '+s.beat+' 拍</p><h3>'+end.title+'</h3><p>'+end.served+' 份送达　'+end.cheers+' 次险救　'+end.broken+' 只碎盘　合计 '+end.score+' 分</p><ul>'+end.reactions.map(([who,id,status,line])=>'<li><strong>'+who+' · '+id+' '+status+'</strong><br>'+line+'</li>').join("")+'</ul>';
    if(replay)return;
    if(s.act===3){
      const p=document.createElement("p"),rows=acts.map((a,i)=>book[i]?a.part+" "+book[i].score+" 分":a.part+" 未上演");
      const total=acts.reduce((sum,a,i)=>sum+(book[i]?.score||0),0);
      p.id="season";p.textContent="最近四幕节目单 · "+rows.join(" / ")+" · 合计 "+total+" 分";el.append(p);
    }
    const more=button(s.act===3?"回到开场":"下一幕 →",()=>changeAct((s.act+1)%4),{id:"continue"});
    const again=button("逐拍重看",()=>beginReplay(s.log.join(""),"刚才的演出"),{id:"review"});
    el.append(more,again);
  }
  let frame=0,lastPose="";
  function paintBeat(s){
    const canvas=$("#stage"),pose=s.act+"/"+s.beat+"/"+(replay?"r":"l");
    if(frame)cancelAnimationFrame(frame);
    if(lastPose===pose||s.beat===0||matchMedia("(prefers-reduced-motion: reduce)").matches){
      drawStage(canvas,s);lastPose=pose;return;
    }
    lastPose=pose;
    const began=performance.now();
    function paint(now){
      const t=Math.min(1,(now-began)/260);
      drawStage(canvas,s,t);if(t<1)frame=requestAnimationFrame(paint);else frame=0;
    }
    frame=requestAnimationFrame(paint);
  }
  function render(){
    const s=view(),act=acts[s.act];
    $("#act-name").textContent=act.name;$("#part").textContent="第"+numerals[s.act]+"幕　/　"+act.part+" · "+(replay?"走位重播":"逐拍排练");
    $("#beat").textContent=(s.ended?"—":String(s.beat+1).padStart(2,"0"))+" / "+act.limit;
    $("#hand").textContent=Supper.station(s.pos)+"　·　"+(s.held?"手中 "+motifs[s.held][0]+motifs[s.held][1]:"双手空闲");
    $("#actions").dataset.beat=String(s.beat);
    $("#score").textContent=Supper.score(s);$("#best").textContent=book[s.act]?.best??"—";$("#menu").textContent=act.dish;
    const nextOrder=act.orders.find(o=>Supper.orderState(s,o).available);
    const cue=nextOrder?" 下一单 "+motifs[nextOrder[0]][0]+motifs[nextOrder[0]][1]+" → 台位 "+(nextOrder[2]+1)+"，第 "+nextOrder[3]+"–"+nextOrder[4]+" 拍。":Supper.heldLost(s)?" 手中盘赶不上休止，按 T 退盘耗一拍，再接下一单。":" 剩余订单已无法送达，可按 C 提前谢幕，或继续照看舞台。";
    $("#feedback").textContent=replay?("重播「"+replay.name+"」 "+replay.at+"/"+replay.seq.length+" · "+(replay.at?labels[replay.seq[replay.at-1]]+"。":"")+" "+s.line):((notice||s.line)+(s.ended?"":cue));
    $("#restart").textContent=replay?"退出重播并重排本幕":"↻　从本幕第一拍重来";
    actButtons.forEach((b,i)=>b.setAttribute("aria-current",String(i===s.act)));
    positions(s);orderList(s);controls(s);tapes(s.act);ending(s);paintBeat(s);
  }
  $("#help").onclick=()=>$("#guide").showModal();
  $("#restart").onclick=()=>changeAct(live.act);
  document.addEventListener("keydown",e=>{
    if(e.ctrlKey||e.metaKey||e.altKey||e.repeat||$("#guide").open)return;
    if(e.key===" "&&e.target.closest("button:not([data-action]),summary"))return;
    if(replay){if(e.key==="ArrowRight"){e.preventDefault();nextFrame();}return;}
    const a=keymap[e.key]||keymap[e.key.toLowerCase()];
    if(a&&!live.ended){e.preventDefault();command(a);}
  });
  new ResizeObserver(()=>drawStage($("#stage"),view())).observe($("#stage"));
  render();
})();
