(() => {
  const P=Post, B=P.book, $=s=>document.querySelector(s);
  const saveKey="last-post.v1.active",lastKey="last-post.v1.completed";
  let state=P.fresh(), archive=null, view="desk", playback=null, step=0, storeMessage="自动存档", notice="";
  try{
    const raw=localStorage.getItem(saveKey);
    if(raw)state=P.restore(raw);
  }catch(e){notice="无法读取本机邮班，已打开新班次。";}
  try{
    const raw=localStorage.getItem(lastKey);
    if(raw){const saved=P.restore(raw);if(saved.done)archive=saved;}
  }catch(e){notice="上一班的回放档案无法读取。";}
  function persist(){
    if(state.done)archive=state;
    try{
      localStorage.setItem(saveKey,P.archive(state));
      if(state.done)localStorage.setItem(lastKey,P.archive(state));
      storeMessage="已自动存档";
    }catch(e){storeMessage="本机存档不可用";}
  }
  const el=(tag,attrs,body)=>"<"+tag+(attrs?" "+attrs:"")+">"+body+"</"+tag+">";
  const button=(attrs,label,cls="secondary")=>el("button",'class="'+cls+'" '+attrs,label);
  function logRows(log){
    let s=P.fresh();
    return log.map(id=>{const before=s,a=P.options(s).find(x=>x.id===id);s=P.act(s,id);return {before,a,after:s};});
  }
  function clockBag(s){
    const stamps=logRows(s.log).filter(r=>r.a.type==="give");
    const arrival=P.earliest(s.place,s.time);
    const delivered=s.mail.filter(x=>x==="fast"||x==="slow").length;
    return '<aside><div class="clock"><div class="overline">邮路时钟 / ROUTE CLOCK</div><div class="clockface"><span class="digits">'+P.clock(s.time)+'</span><span class="station-meta">'+B.places[s.place].name+'</span></div><div class="track"><i style="width:'+100*(s.time-P.start)/(P.close-P.start)+'%"></i></div><div class="closing"><span>23:34 开班</span><span>00:14 收班</span></div></div><div class="bag"><div class="sectionhead"><h3>随身邮袋</h3><span class="mini">'+delivered+' / 3 已交付</span></div>'+B.letters.map((l,i)=>{
      const status=s.mail[i],label=status==="open"?(arrival[l.id]+2>l.due?"已赶不上":"签收截止"):status==="missed"?"未投递":status==="slow"?"已亲递":"已签收";
      const receipt=stamps.find(r=>r.a.i===i);
      return '<div class="letter"><span class="stamp">'+l.code+'</span><div><strong>'+l.name+'</strong><small>'+B.places[l.id].name+' · '+l.recipient+'</small></div><div class="due '+(status==="open"?"":status==="missed"?"missed":"delivered")+'">'+P.clock(receipt?receipt.after.time:l.due)+'<small>'+(status==='missed'?'截止 · ':'')+label+'</small></div></div>';
    }).join("")+'</div></aside>';
  }
  function urgency(s){
    const open=B.letters.filter((l,i)=>s.mail[i]==="open");
    if(!open.length)return "";
    const soon=P.earliest(s.place,s.time);
    const next=open.find(l=>soon[l.id]+2<=l.due)||open[0];
    const reachable=soon[next.id]+2<=next.due;
    return '<details class="urgency"><summary><span>'+(reachable?"最近截止":"已赶不上")+'　<b>'+B.places[next.id].name+' '+P.clock(next.due)+'</b></span><span>收班 '+P.clock(P.close)+'</span></summary><div>'+open.map(l=>B.places[l.id].name+' · '+l.name+'　'+P.clock(l.due)+(soon[l.id]+2>l.due?'　已赶不上':'')).join('<br>')+'</div></details>';
  }
  function actionRow(a,s){
    const notes=P.forecast(s,a);
    const symbol={ride:"→",walk:"⋯",give:"✉"}[a.type];
    return '<button class="action '+a.type+'" data-act="'+a.id+'"><span class="symbol" aria-hidden="true">'+symbol+'</span><span><strong>'+a.label+'</strong><small>'+a.sub+'</small>'+(notes.length?'<small class="forecast">'+notes.join(' · ')+'</small>':'')+'</span><span class="action-time">'+P.clock(a.at)+'<i aria-hidden="true">›</i></span></button>';
  }
  function desk(s){
    const loc=B.scene(s),last=logRows(s.log).at(-1);
    if(s.done){
      const end=P.ending(s);
      return '<div class="overline">终班回执 / EPILOGUE</div><h2 tabindex="-1">'+end.title+'</h2><p class="body">'+end.text+'</p><div class="sectionhead"><h3>他们后来的事</h3><span class="mini">'+P.clock(s.time)+' 封袋</span></div>'+B.letters.map((l,i)=>'<div class="outcome"><strong>'+l.name+' · '+(s.mail[i]==="missed"?"未投递":"已签收")+'</strong><p>'+(s.mail[i]==="missed"?l.missed:l[s.mail[i]+"Text"])+'</p></div>').join("")+(playback?"":'<div class="controls">'+button('data-replay="active"',"逐步回放","primary")+button('data-new="true"',"再开一班")+'</div>');
    }
    const options=P.options(s),narrative=last?'<p class="last">'+P.receipt(last.before,last.a,last.after)+'</p>':"";
    const actions=options.filter(a=>!["wait","seal"].includes(a.type)).map(a=>actionRow(a,s)).join("");
    return '<div class="overline">'+loc.name+' / '+loc.en.toUpperCase()+'<span class="mobiletime">'+P.clock(s.time)+'</span></div><h2 tabindex="-1">'+loc.title+'</h2><p class="body">'+loc.desc+'</p><p class="body">'+loc.detail+'</p>'+narrative+urgency(s)+(playback?"":'<div class="sectionhead"><h3>下一步行动</h3><span class="mini">右侧为完成时间</span></div>'+actions+'<div class="quiet">'+options.filter(a=>["wait","seal"].includes(a.type)).map(a=>button('data-act="'+a.id+'"',a.label+(P.forecast(s,a).length?'<small class="quietnote">'+P.forecast(s,a).join(" · ")+"</small>":""),"textbtn")).join("")+'</div>');
  }
  function schedule(s){
    return '<div class="overline">海湾夜线 / NIGHT SERVICES</div><h2 tabindex="-1">全线时刻表</h2><p class="body">发车当分钟仍可上车。时间跨过午夜后继续向前。</p><table class="schedule"><thead><tr><th>起点 → 终点</th><th class="service">班次</th><th>发车</th><th>车程</th></tr></thead><tbody>'+B.routes.map(r=>'<tr><td>'+B.places[r.from].name+' → '+B.places[r.to].name+'</td><td class="service">'+r.label+'</td><td>'+r.depart.map(t=>'<code class="'+(t<s.time?"past":"")+'">'+P.clock(t)+'</code>').join(" ")+'</td><td>'+r.ride+'分</td></tr>').join("")+'</tbody></table>';
  }
  function journal(s){
    const rows=logRows(s.log);
    const list=rows.length?'<ol class="journal">'+rows.map(r=>'<li><time>'+P.clock(r.after.time)+'</time>'+r.a.label+'</li>').join("")+'</ol>':'<p class="empty">邮袋刚刚交到你手上。采取一次行动，这里就会记下时间和去处。</p>';
    const controls=playback?"":'<div class="controls">'+
      (rows.length?button('data-replay="active"',"回放本班","primary"):"")+
      (archive?button('data-replay="archive"',"回放最近完结班次"):"")+
      button('id="export-log"',"导出存档")+button('id="import-log"',"载入存档")+
      '<input type="file" id="log-file" accept=".json,application/json" hidden></div>';
    return '<div class="overline">投递记录 / DISPATCH LOG</div><h2 tabindex="-1">'+(playback?"回放投递簿":"本班投递簿")+'</h2>'+list+controls;
  }
  function exportLog(){
    const url=URL.createObjectURL(new Blob([P.archive(state)+"\n"],{type:"application/json"}));
    const link=document.createElement("a");link.href=url;link.download="last-post-"+P.clock(state.time).replace(":","")+".json";
    link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  document.addEventListener("change",async e=>{
    if(e.target.id!=="log-file")return;
    const file=e.target.files[0];if(!file)return;
    try{
      if(file.size>16384)throw Error("档案过大");
      const imported=P.restore(await file.text());
      modal("载入这个邮班？","记录含 "+imported.log.length+" 步行动，停在 "+P.clock(imported.time)+"。载入会替换当前邮班。","载入邮班",()=>{
        state=imported;playback=null;view="desk";notice="已载入邮班。";persist();render(true);
      });
    }catch(err){notice="无法载入这个文件。请选择由末班邮路导出的 JSON 邮班存档。";render();}
    e.target.value="";
  });
  function render(focus=false){
    const shown=playback?P.replay(playback.slice(0,step)):state;
    $("#storage").textContent=playback?"只读回放":storeMessage;
    $("#notice").textContent=notice;
    $("#restart").hidden=!!playback;
    document.querySelectorAll("[data-view]").forEach(b=>{if(b.dataset.view===view)b.setAttribute("aria-current","page");else b.removeAttribute("aria-current");});
    const playbackBar=playback?'<div class="replaybar"><b>班次回放 '+step+' / '+playback.length+'</b>'+button('id="prev" '+(step===0?"disabled":""),"上一步")+button('id="next" '+(step===playback.length?"disabled":""),"下一步")+button('id="leave"',"返回当前邮班","textbtn")+'</div>':"";
    $("#player").innerHTML=playbackBar+'<div class="grid"><section class="bodycol">'+({desk,schedule,journal}[view](shown))+'</section>'+clockBag(shown)+'</div>';
    if(focus){const h=$("#player h2");h?.focus({preventScroll:true});if(h&&h.getBoundingClientRect().top<0)h.scrollIntoView({block:"start"});}
  }
  const dlg=$("#dialog");
  function modal(title,body,accept,task){
    $("#dialogtext").innerHTML='<h2>'+title+'</h2><p>'+body+'</p>';
    $(".dialogactions").innerHTML=(task?button('id="cancel"',"继续当前邮班"):"")+button('id="accept"',accept,"primary");
    if(task)$("#cancel").onclick=()=>dlg.close();
    $("#accept").onclick=()=>{dlg.close();if(task)task();};
    dlg.showModal();
  }
  function reset(){modal("重新开班？","当前班次将回到 23:34。最近一个已完结班次的回放会保留。","重新开班",()=>{playback=null;state=P.fresh();view="desk";notice="";persist();render(true);});}
  function take(id){state=P.act(state,id);notice="";persist();render(true);}
  document.addEventListener("click",e=>{
    const b=e.target.closest("button");if(!b)return;
    if(b.dataset.view){view=b.dataset.view;notice="";render();return;}
    if(b.id==="help"){modal("邮差须知","每次行动才会走时。车次自动等候至发车，步行立即出发。抵站后还需用 2 分钟签收，或用 5 分钟陪收件人完成一个心愿。完成时间刚好等于截止也算送达。时刻表与投递簿可随时翻阅。","回到邮班");return;}
    if(b.id==="restart"||b.dataset.new){reset();return;}
    if(b.dataset.act&&!playback){if(b.dataset.act==="seal")modal("提前封袋？","本班将结束，袋内尚未送达的信会记为未投递。","封袋并结算",()=>take("seal"));else take(b.dataset.act);return;}
    if(b.id==="export-log"){exportLog();return;}
    if(b.id==="import-log"){$("#log-file").click();return;}
    if(b.dataset.replay){playback=[...(b.dataset.replay==="archive"?archive:state).log];step=0;view="desk";render(true);return;}
    if(b.id==="prev"||b.id==="next"){step+=b.id==="next"?1:-1;render();$("#"+(step===playback.length?"prev":step===0?"next":b.id))?.focus({preventScroll:true});}
    if(b.id==="leave"){playback=null;view="journal";render(true);}
  });
  render();
})();
