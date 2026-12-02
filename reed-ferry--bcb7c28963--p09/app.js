(() => {
  "use strict";
  const R=Reed, $=id=>document.getElementById(id), key="reed-ferry-ledger-v1";
  const blank=()=>({day:0,runs:[[],[],[]],best:[null,null,null],picks:[[],[],[]],priorPicks:[[],[],[]]});
  let book=blank(), hint="", focusBefore=null;
  function loadBook(){
    try {
      const raw=localStorage.getItem(key);
      if(!raw) return;
      const data=JSON.parse(raw);
      if(!Number.isInteger(data.day)||!R.days[data.day]||![data.runs,data.best,data.picks].every(a=>Array.isArray(a)&&a.length===3)) throw Error();
      for(let i=0;i<3;i++){
        const run=R.replay(i,data.runs[i]),d=R.days[i],picks=data.picks[i];
        if(data.best[i]!==null && R.status(d,R.replay(i,data.best[i]))!=="won") throw Error();
        if(!Array.isArray(picks)||picks.length>2||picks.some((p,j)=>!Number.isInteger(p)||!d.people[p]||picks.indexOf(p)!==j||!R.eligible(d,run,p)) || (R.status(d,run)!=="playing" &&picks.length)) throw Error();
        if(i>0 && !data.best[i-1]&&(data.best[i]||data.runs[i].length||data.picks[i].length||data.day===i)) throw Error();
      }
      // Older logs record the crossed load, but have no selection for a wait.
      const history=data.priorPicks;
      data.priorPicks=data.runs.map((run,i)=>run.map((action,t)=>{
        const saved=history?.[i]?.[t], before=R.replay(i,run.slice(0,t));
        if(Array.isArray(saved) && saved.length<=2 && saved.every((id,j)=>
          Number.isInteger(id) && R.days[i].people[id] && saved.indexOf(id)===j && R.eligible(R.days[i],before,id))) return saved;
        return action.type==="cross"?action.ids.slice():[];
      }));
      book=data;
    } catch(e){$("storageNotice").textContent="旧存档不可读。本次从首班开始，可在航簿导出新记录。";}
  }
  function save(){
    try{localStorage.setItem(key,JSON.stringify(book));}catch(e){$("storageNotice").textContent="本地保存不可用。离开前可在航簿导出本班记录。";}
  }
  const day=()=>R.days[book.day], actions=()=>book.runs[book.day], picks=()=>book.picks[book.day], state=()=>R.replay(book.day,actions());
  function time(d,t){const m=d.hour*60+t*15;return String(Math.floor(m/60)).padStart(2,"0")+":"+String(m%60).padStart(2,"0");}
  const num=["一","二","三"], optimum=R.days.map(d=>R.solve(d).length);
  function summary(d,s){
    const missed=d.people.filter((p,i)=>!R.done(s,i)&&s.t>=p.due).map(p=>p.name);
    if(missed.length) return missed.join("、")+"未能在限时内抵岸。";
    return d.people.length+" 位客人全部按时抵岸，用了 "+s.t+" 刻。最短可达 "+optimum[book.day]+" 刻。";
  }
  function render(){
    const d=day(),s=state(),ids=picks(),st=R.status(d,s),over=st!=="playing";
    const current=R.water(d,s.t),draft=1+R.weight(d,ids),other=1-s.bank;
    $("chapter").textContent="第"+num[book.day]+"班 · "+d.people.length+" 位渡客";
    $("name").textContent=d.title;
    paintRiver($("landscape"),book.day,s,draft-1,ids.length);
    $("position").textContent="停靠"+R.banks[s.bank]+"岸";
    $("clock").textContent=time(d,s.t)+"  ·  第 "+s.t+" 刻";
    $("direction").textContent=R.banks[s.bank]+" → "+R.banks[other];
    $("cue").textContent=over?"本班客票已封存。":"点客票上船，抵岸时须赶在票面限时内。";
    $("tickets").replaceChildren();
    const present=d.people.map((p,i)=>({p,i})).filter(({p,i})=>!R.done(s,i)&&p.bank===s.bank&&p.ready<=s.t);
    for(const {p,i} of present){
      const b=document.createElement("button"),sel=ids.includes(i);
      b.className="ticket";b.dataset.passenger=i;b.disabled=over;
      b.setAttribute("aria-pressed",String(sel));
      b.innerHTML='<span class="check" aria-hidden="true">'+(sel?"✓":"")+'</span><span><strong>'+p.name+'</strong><span class="weight">载重 '+p.weight+' 格</span><span class="ticket-sub">'+p.item+'</span></span><span class="due">'+time(d,p.due)+'<span class="clockpair">抵岸限时</span></span>';
      b.onclick=()=>{if(sel) ids.splice(ids.indexOf(i),1);else if(ids.length<2) ids.push(i);else {hint="两个客位已满，请先点一张已选客票下船。";render();$("tickets").querySelector('[data-passenger="'+i+'"]').focus();return;}
        ids.sort((a,b)=>a-b);hint="";save();render();$("tickets").querySelector('[data-passenger="'+i+'"]').focus({preventScroll:true});};
      $("tickets").append(b);
    }
    if(!present.length) $("tickets").innerHTML='<p class="empty">'+(over?"本岸无候渡客人。":"本岸此刻无人，可查看全班客单安排空渡或等潮。")+'</p>';
    $("draft").textContent=draft;$("available").textContent="本刻水深 "+current+" 格";
    $("equation").textContent="空船 1 + 载重 "+(draft-1);$("seat").textContent=ids.length+" / 2 客位";
    $("meter").innerHTML=Array.from({length:Math.max(8,draft)},(_,i)=>'<i class="'+(i<draft?(i<current?"full":"over"):(i<current?"under":""))+'"></i>').join("");
    $("margin").textContent=draft>current?"超深 "+(draft-current)+" 格":draft===current?"恰好等深，可通航":"余深 "+(current-draft)+" 格";
    $("preview").disabled=over;
    const tooDeep=draft>current;
    $("feedback").className=tooDeep||hint?"alert":"";
    $("feedback").textContent=over?"":hint||(tooDeep?"超深 "+(draft-current)+" 格，减载或等涨潮。":!ids.length?"空船也能过河。":"可通行，抵岸 "+time(d,s.t+1)+"。");
    $("cross").disabled=over||tooDeep;$("wait").disabled=over;
    $("cross").textContent=(ids.length?"载 "+ids.length+" 人":"空船")+"渡往"+R.banks[other]+" →";
    $("bars").innerHTML=Array.from({length:6},(_,k)=>{
      const t=s.t+k,v=R.water(d,t);
      return '<div class="tide '+(k?"":"now")+'"><b>'+v+'</b><span class="rod"><i style="height:'+v*12+'%"></i></span><em>'+R.tides[R.phase(d,t)]+'</em><small>'+(k?time(d,t):"此刻")+'</small></div>';
    }).join("");
    $("forecastNote").textContent="开船看出发水深。渡河、等潮各走一刻（15 分钟）。";
    const rec=R.records(book.day,actions()).at(-1);
    $("last").textContent=rec?(time(d,rec.tick)+" "+(rec.action==="等潮"?"在"+rec.from+"等潮一刻。":(rec.passengers.join("、")||"空船")+"由"+rec.from+"渡至"+rec.to+"。")):"";
    $("undo").disabled=!actions().length;
    const n=d.people.filter((_,i)=>R.done(s,i)).length;
    $("progress").textContent="本班抵岸 "+n+" / "+d.people.length+" 人　·　已过 "+book.best.filter(Boolean).length+" / 3 班";
    $("ending").hidden=!over;
    if(over){
      const won=st==="won",last=book.day===2;
      $("ending").innerHTML='<h3>'+(won?(last?"三班收渡":d.title+" · 交班"):"误了渡期")+'</h3><p>'+summary(d,s)+'</p><button class="primary" id="after">'+(won?(last?"查看三班成绩":"接下一班"):"撤回一刻")+'</button>';
      $("after").onclick=()=>won?(last?campaign():switchDay(book.day+1)):undo();
    }
  }
  function act(a){
    const s=state(),d=day(),e=R.reason(d,s,a);
    if(e){hint=e;render();return;}
    book.priorPicks[book.day].push(picks().slice());actions().push(a);book.picks[book.day]=[];hint="";
    if(R.status(d,state())==="won" && (!book.best[book.day]||actions().length<book.best[book.day].length)) book.best[book.day]=structuredClone(actions());
    save();render();
    if(R.status(d,state())!=="playing") $("after").focus({preventScroll:false});
  }
  function undo(){
    if(!actions().length) return;
    actions().pop();book.picks[book.day]=book.priorPicks[book.day].pop();hint="";save();render();
  }
  function reset(){book.runs[book.day]=[];book.picks[book.day]=[];book.priorPicks[book.day]=[];hint="";save();render();close();}
  function switchDay(i){
    book.day=i;hint="";save();render();close();$("campaign").focus({preventScroll:true});window.scrollTo({top:0});
  }
  function dialog(title,html){
    $("dialogTitle").textContent=title;$("dialogBody").innerHTML=html;
    if(!$("dialog").open){focusBefore=document.activeElement;$("dialog").showModal();}
  }
  function close(){if($("dialog").open) $("dialog").close();}
  $("dialog").onclose=()=>{if(focusBefore?.isConnected)focusBefore.focus({preventScroll:true});};
  $("close").onclick=close;
  $("guide").onclick=()=>dialog("摆渡须知",'<p>三班共十八位客人。每班从苇西开船，把来客在各自限时内送往对岸，便能接下一班。</p><h3>先看票，再看潮</h3><ol><li>点选本岸已到的客人，点第二次可下船。每航最多两人。</li><li>空船吃水 1 格，加上客票载重，即为本航吃水。吃水小于或等于出发刻的水深才能航行。</li><li>渡河或原地等潮各耗一刻，等于 15 分钟。恰好在限时抵岸算准时。等潮后须重新选客。</li><li>水深每六刻循环。查看「全班客单」可预知两岸客人和到埠时间。空船能换岸，撤回可重排。</li></ol><p class="footnote">本班操作会在此浏览器保存。航簿可导出及复验每一个行动。</p>');
  $("preview").onclick=()=>{
    const d=day(),s=state();
    function forecast(action) {
      const error=R.reason(d,s,action);
      if(error) return error+"。";
      const next=R.step(d,s,action), path=R.solve(d,next);
      const landing=time(d,next.t)+"，停靠"+R.banks[next.bank]+"岸。";
      if(path===null) return landing+"从该状态已无法全员准时抵岸。";
      return landing+(path.length?"最快还需 "+path.length+" 刻完成本班。":"本班全部准时抵岸。");
    }
    dialog("试算下一刻","<h3>按当前配载渡河</h3><p>"+forecast({type:"cross",ids:picks().slice()})+
      "</p><h3>原地等潮</h3><p>"+forecast({type:"wait"})+"</p>");
  };
  function campaign(){
    dialog("三班渡程",R.days.map((d,i)=>{
      const unlocked=i===0||Boolean(book.best[i-1]),best=book.best[i];
      const label=unlocked?(i===book.day?"本班":"进入"):"待交班";
      return '<div class="entry"><button data-day="'+i+'" '+(!unlocked?"disabled":"")+'>'+label+'</button><div><b>'+num[i]+" · "+d.title+'</b><p>'+d.note+'</p><small>'+(best?"个人最短 "+best.length+" 刻":unlocked?"已开放":"先完成上一班")+'　/　'+d.people.length+' 位渡客</small></div></div>';
    }).join(""));
    $("dialogBody").querySelectorAll("[data-day]").forEach(b=>b.onclick=()=>switchDay(Number(b.dataset.day)));
  }
  function manifest(){
    const d=day(),s=state();
    dialog("全班客单",'<p class="footnote">已知全部客票与行李载重。到埠后可上船，限时前或当刻须抵达对岸。</p>'+R.banks.map((bank,side)=>'<h3>'+bank+'出发</h3><table class="data"><thead><tr><th>渡客</th><th>载重</th><th>到埠</th><th>限时</th><th>状态</th></tr></thead><tbody>'+d.people.map((p,i)=>p.bank!==side?"":'<tr><td>'+p.name+'</td><td>'+p.weight+' 格</td><td>'+time(d,p.ready)+'</td><td>'+time(d,p.due)+'</td><td>'+(R.done(s,i)?"已抵岸":s.t>=p.due?"已误期":p.ready>s.t?"在路上":"候渡")+'</td></tr>').join("")+'</tbody></table>').join(""));
  }
  function log(){
    const d=day(),rows=R.records(book.day,actions());
    const table=rows.length?'<table class="data"><thead><tr><th>出发</th><th>动作 / 渡客</th><th>两岸</th><th>吃水 / 水深</th></tr></thead><tbody>'+rows.map(r=>'<tr><td>'+time(d,r.tick)+'</td><td>'+(r.action==="等潮"?"等潮":r.passengers.join("、")||"空渡")+'</td><td>'+r.from+(r.from===r.to?"":"→"+r.to)+'</td><td>'+(r.draft??"—")+' / '+r.water+'</td></tr>').join("")+'</tbody></table>':'<p>本班还没有行动。第一航起，逐刻入簿。</p>';
    dialog(d.title+" · 航簿",table+'<div class="dlrow"><button id="download">导出本班 JSON</button><button id="choosefile">复验航簿文件</button><input type="file" accept=".json,application/json" id="file" hidden></div><p class="footnote">复验按关卡原始客票和潮尺重演动作，检查逐刻记录与结算。</p><p id="validation" class="inspect" role="status"></p>');
    $("download").onclick=()=>{
      const file=new Blob([JSON.stringify(R.report(book.day,actions()),null,2)],{type:"application/json"}),a=document.createElement("a");
      const url=URL.createObjectURL(file);a.href=url;a.download="reed-ferry-day-"+(book.day+1)+".json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
    };
    $("choosefile").onclick=()=>$("file").click();
    $("file").onchange=async e=>{
      const f=e.target.files[0];if(!f) return;
      const result=$("validation");
      try{
        if(f.size>65536)throw Error("文件超过 64 KiB");
        const r=R.verify(JSON.parse(await f.text()));
        result.textContent="复验通过 · "+R.days[r.day].title+"，"+r.result.t+" 刻，"+({won:"全部抵岸",lost:"已误期",playing:"进行中"})[r.result.status]+"。";
      }catch(err){result.textContent="复验失败 · "+err.message;}
      e.target.value="";
    };
  }
  $("cross").onclick=()=>act({type:"cross",ids:picks().slice()});
  $("wait").onclick=()=>act({type:"wait"});$("undo").onclick=undo;
  $("campaign").onclick=campaign;$("manifest").onclick=manifest;$("log").onclick=log;
  $("restart").onclick=()=>{
    dialog("重开"+day().title,"<p>本班从第 0 刻重新开航。已经取得的最短成绩保留。</p><div class='dlrow'><button id='confirm' class='primary'>确认重开</button><button id='cancel'>继续当前航次</button></div>");
    $("confirm").onclick=reset;$("cancel").onclick=close;
  };
  loadBook();render();
})();
