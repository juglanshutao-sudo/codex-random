"use strict";
(() => {
  const G=DistrictGame, M=DistrictMath, $=id=>document.getElementById(id);
  const fmt=b=>b.map(v=>v>0?"+"+v:String(v)).join(" / ");
  const code=i=>String.fromCharCode(65+i);
  const two=i=>String(i).padStart(2,"0");
  const place=i=>G.names[i];
  const signs={held:"本单结清",found:"找到破产单",bankrupt:"预报失守",timeout:"本次手数用尽",escaped:"这单可以偿还"};
  const labels={play:"正在调度",plan:"拨款预报",attack:"对手席",result:"本单结算"};
  const stageNotes=[
    ["街道决定资金能流向哪里","每步只能选择一个街区。它与每个相邻街区各往来一枚，整张地图的钱数保持不变。"],
    ["落点也能改变胜负","在不同街区增加一枚拨款，可能改变可达的余额布局。比较两种拨款方案的全部提款单。"],
    ["同一街区可以连提","两笔提款可以分散，也可以都落在同一个街区。承诺守住两笔，就要能应对全部十五种布局。"],
    ["破产也需要证据","一条走不通的操作路线无法证明破产。检验会把余额化到以旧船坞为根的唯一约化形式。"]
  ];
  let state=G.initial(), events=[], note="",timer, auditK=1, auditRow=null, auditStep=0;
  let guiding = false;
  const saveKey="debt-district-shift-v1";
  const record=()=>({format:"debt-district/1",events});
  try {const raw=localStorage.getItem(saveKey);if(raw){const r=JSON.parse(raw);state=G.replay(r);events=r.events;}}
  catch {note="存档读取失败，已打开教学关。";}
  function tell(msg){$("toast").textContent=msg;$("toast").classList.add("visible");clearTimeout(timer);timer=setTimeout(()=>$("toast").classList.remove("visible"),3500);}
  function save(){try{localStorage.setItem(saveKey,JSON.stringify(record()));}catch{tell("浏览器存储不可用，可在“存档”里下载本班次。");}}
  function act(...event){
    try{state=G.apply(state,event);events.push(event);note="";
      if (["retry","level","dispatch"].includes(event[0])) guiding=false;
      save();render();}catch(e){tell(e.message);}
  }
  function btn(text,op,cl="",disabled=false){
    return '<button'+(op?' data-op="'+op+'"':'')+(cl?' class="'+cl+'"':'')+(disabled?' disabled':'')+'>'+text+'</button>';
  }
  function takeText(a){return a.map((v,i)=>v?place(i)+" ×"+v:"").filter(Boolean).join("、")||"尚未提款";}
  function render(){
    const def=G.levels[state.l], b=G.balance(state);
    $("chapters").innerHTML=G.levels.map((x,i)=>'<button data-op="level '+i+'" aria-current="'+(i===state.l?'step':'false')+'" class="'+(i===state.l?'current':'')+'"><span class="num">'+(state.cleared.includes(i)?'✓':two(i+1))+'</span>'+x.name+'</button>').join("");
    $("leveltag").textContent='CHAPTER '+two(state.l+1)+' / 04　·　'+def.type;
    $("levelname").textContent=def.name;
    $("phase").textContent=labels[state.phase];
    $("maptotal").textContent="全图总额 "+M.total(b)+" 枚";
    $("logorder").textContent="余额顺序 A–"+code(def.n-1);
    $("edges").innerHTML=def.edges.map(([a,b])=>{const [x,y]=def.pos[a],[u,v]=def.pos[b];const line=' x1="'+x+'" y1="'+y+'" x2="'+u+'" y2="'+v+'"';return '<line class="edge-under"'+line+'/><line class="edge-top"'+line+'/>';}).join("");
    $("nodes").innerHTML=def.pos.map(([x,y],i)=>'<button class="node '+(b[i]<0?'owes ':'')+(state.selected===i?'active':'')+'" style="left:'+x+'%;top:'+y+'%" data-op="node '+i+'" aria-label="'+place(i)+'，余额 '+b[i]+'" aria-pressed="'+(state.selected===i)+'"><span class="amount">'+(b[i]>0?'+'+b[i]:b[i])+'</span><span class="placard"><small>'+code(i)+'</small>'+place(i)+'</span></button>').join("");
    $("panel").innerHTML=panel(def,b);
    $("notetitle").textContent=stageNotes[state.l][0];$("notetext").textContent=stageNotes[state.l][1];
    const rows=[];
    const add=(k,title,v)=>rows.push('<div class="entry"><span class="num">'+k+'</span><b>'+title+'</b><span class="sequence">'+fmt(v)+'</span></div>');
    add("入账",state.grant===null?"开账余额":place(state.grant)+" 收到拨款",G.funded(state));
    if(M.total(state.take)) add("提款",takeText(state.take),G.start(state));
    let prev=G.start(state);
    for(const [j,[i,s]] of state.history.entries()){prev=M.move(def.graph,prev,i,s);add(two(j+1),place(i)+(s===1?" 借入":" 贷出"),prev);}
    $("log").innerHTML=rows.reverse().join("");
  }
  function guidance(def,b) {
    if (!guiding) return "";
    const path = M.shortestRoute(def.graph,b);
    if (!path) {
      return '<section class="coach blocked" aria-live="polite"><b>此单无法清债</b><p>这张提款单有负根证据。可以先查看归约过程，再提交破产判定。</p>'+btn("查看破产证据","witness")+'</section>';
    }
    const [vertex,sign] = path[0];
    const remain = def.limit-state.history.length;
    const shortfall = path.length-remain;
    const instruction = "可尝试让"+place(vertex)+(sign===1?"借入":"贷出")+"。";
    const advice = shortfall>0 ? "还差 "+shortfall+" 手，可退回先前局面。" : "按最短路线可在本轮结清。";
    return '<section class="coach'+(shortfall>0?' blocked':'')+'" aria-live="polite"><strong>最短 '+path.length+' 手</strong><span>本轮剩 '+remain+' 手</span><p>'+advice+instruction+'</p>'+
      (state.selected===vertex?'':btn("选中"+place(vertex),"node "+vertex))+'</section>';
  }
  function panel(def,b){
    const tries='<div class="statusbits"><span>挑战 <b>'+state.attempt+' / '+def.tries+'</b></span><span>'+(state.l===3?'提款 <b>'+M.total(state.take)+' / '+def.goal:'手数 <b>'+state.history.length+' / '+def.limit)+'</b></span></div>';
    const message=note?'<p class="notice" role="status">'+note+'</p>':'';
    const i=state.selected, debt=b[i]<0;
    const picked='<div class="picked"><div><small>当前街区　'+code(i)+'</small><br><strong>'+place(i)+'</strong></div><span class="money '+(debt?'negative':'')+'">'+(b[i]>0?'+'+b[i]:b[i])+'</span></div>';
    if(state.phase==="plan"){
      return tries+'<h3>'+def.short+'</h3><p>'+def.hint+'</p><div class="field"><label>新增 1 枚拨款到</label>'+def.grant.map(j=>btn(place(j),'grant '+j,state.grant===j?'chosen':'')).join("")+'</div><div class="field"><label>承诺可守住的提款总额</label>'+[def.goal,def.goal+1].map(k=>btn(k+" 笔",'forecast '+k,state.k===k?'chosen':'')).join("")+'</div>'+btn("发出预报，交给对手 →","dispatch","primary")+message;
    }
    if(state.phase==="attack"){
      return tries+'<h3>'+def.short+'</h3><p>'+def.hint+'</p>'+picked+'<p>本单提款：'+takeText(state.take)+'</p><div class="actions">'+btn("在此提 1 枚","take "+i,"secondary",M.total(state.take)>=def.goal)+btn("撤回 1 枚","remove "+i,"",!state.take[i])+'</div>'+btn("提交破产单 →","judge","primary",M.total(state.take)!==def.goal)+message;
    }
    if(state.phase==="result"){
      const r=state.outcome;
      const explanations={held:"全部街区余额已非负。此单已经偿还。",found:"这张提款单无法通过借还清债。",bankrupt:"对手找到了无法偿还的提款布局。",timeout:"本次挑战到达手数上限。可在覆盖表核对该单的数学可解性。",escaped:"对手有一条偿还路径。查看参考回放，再试另一张提款单。"};
      if (r==="held") {
        const optimal=M.shortestRoute(def.graph,G.start(state));
        explanations.held+=" 本次 "+state.history.length+" 手，最短 "+optimal.length+" 手。";
      }
      const passed=["held","found"].includes(r);
      return tries+'<div><div class="micro">SETTLEMENT</div><h2>'+signs[r]+'</h2></div><p>'+explanations[r]+'</p><p>本单提款：'+takeText(state.take)+'</p>'+btn("查看本单证据与回放","witness","secondary")+
        (passed?btn(state.l<3?"进入下一关 →":"查看班次结算 →",state.l<3?"level "+(state.l+1):"summary","primary"):btn(state.attempt<def.tries?"重新挑战 →":"重开本关（恢复 3 次） →","retry","primary"))+
        '<div class="quietrow">'+(state.history.length?btn("↶ 退一步","undo"):"")+(passed?btn("本关重赛","retry"):"")+'</div>'+message;
    }
    const neighbors=def.graph[i].map(place).join("、");
    const desc=state.l===0&&!state.history.length?def.hint:"对手提款："+takeText(state.take)+"。让所有街区余额恢复到零或以上。";
    return tries+picked+'<p>'+desc+'</p><p>此处借入可得 <b>'+def.graph[i].length+'</b> 枚，'+neighbors+'各付 1 枚。贷出时方向相反。</p><div class="actions">'+btn("↓ 借入","move "+i+" 1","primary")+btn("↑ 贷出","move "+i+" -1","secondary")+'</div><div class="quietrow">'+btn("↶ 退一步","undo","",!state.history.length)+btn(guiding?"收起提示":"路线提示","hint")+btn("提交破产判定","prove")+'</div>'+guidance(def,b)+message;
  }
  function modal(title,body){$("dialogtitle").textContent=title;$("dialogbody").innerHTML=body;if(!$("modal").open)$("modal").showModal();}
  function audit(witness=false) {
    const def=G.levels[state.l];
    if(witness){auditK=M.total(state.take);auditRow=null;auditStep=0;}
    const rows=M.coverage(def.graph,G.funded(state),auditK);
    if(witness) auditRow=rows.findIndex(row=>row.take.every((v,i)=>v===state.take[i]));
    const ok=rows.filter(x=>x.proof.ok).length;
    let body='<p class="dialogcopy">每行都是恰好 '+auditK+' 笔提款的一种分布。顺序不影响余额，同一街区可以重复提款。</p><label>提款总额 <select id="audit-k">'+Array.from({length:Math.max(def.goal+2,auditK+1)},(_,k)=>'<option '+(k===auditK?'selected':'')+'>'+k+'</option>').join('')+'</select></label><p><b>'+ok+' / '+rows.length+' 种可偿还</b>　'+(ok===rows.length?'本预案覆盖全部布局。':'一张破产单即可推翻该额度的承诺。')+'</p>';
    if(auditRow!==null&&rows[auditRow]) {
      const row=rows[auditRow],p=row.proof, seq=p.ok?M.shortestRoute(def.graph,row.start,p):p.moves;
      const path=seq.slice(0,auditStep).reduce((b,[i,s])=>M.move(def.graph,b,i,s),row.start);
      let title='提款后';if(auditStep){const [i,s]=seq[auditStep-1];title=place(i)+(s===1?' 借入':' 贷出');}
      body+='<div class="replaybox"><b>'+takeText(row.take)+' · '+(p.ok?'最短偿还回放':'破产证据')+'</b><p>'+title+'　'+auditStep+' / '+seq.length+' 步</p><pre>'+fmt(path)+'</pre><div class="quietrow">'+btn("上一步","back","",auditStep===0)+btn("下一步","forward","",auditStep===seq.length)+'</div>';
      if(!p.ok) body+='<div class="prooftext">各区净借入次数 ['+p.potential+'] 将提款后的余额化为 ['+p.reduced+']。根为旧船坞。烧图顺序为 '+p.order.map(place).join(' → ')+'，每次新点接入已烧区域的边数严格超过当地余额。根余额 '+p.reduced[0]+'，故同类中没有全非负布局。</div>';
      body+='</div>';
    }
    body+='<div class="tablewrap"><table><thead><tr><th>提款街区</th><th>结果</th><th>回放</th></tr></thead><tbody>'+rows.map((r,i)=>'<tr><td>'+takeText(r.take)+'</td><td class="'+(r.proof.ok?'goodtext':'badtext')+'">'+(r.proof.ok?'可偿还':'破产')+'</td><td>'+btn("查看","row "+i)+'</td></tr>').join("")+'</tbody></table></div>';
    modal("提款覆盖表",body);
  }
  function arch(){modal("班次存档",'<p>下载本班次的操作记录。导入后会重放记录，恢复关卡、已用次数与当前余额。</p><div class="actions">'+btn("下载存档","download","primary")+btn("导入存档","upload","secondary")+'</div>');}
  function dispatch(raw,source){
    const [op,...args]=raw.split(" "), x=Number(args[0]);
    if(op==="level" && x===state.l) return;
    if(op==="node"){act("select",x);return;}
    if(op==="hint"){guiding=!guiding;note="";render();return;}
    if(op==="prove"&&M.solve(G.levels[state.l].graph,G.balance(state)).ok){note="这单仍可偿还。可以查看提示后继续调度。";render();return;}
    if(op==="witness"){audit(true);return;}
    if(op==="row"||op==="back"||op==="forward"){if(op==="row"){auditRow=x;auditStep=0;}else auditStep+=op==="forward"?1:-1;audit();$("dialogbody").querySelector(".replaybox")?.scrollIntoView({block:"nearest"});return;}
    if(op==="summary"){modal("班次结算",'<p>已完成 <b>'+state.cleared.length+' / 4</b> 关。</p>'+G.levels.map((l,i)=>'<p>'+(state.cleared.includes(i)?'✓ ':'○ ')+l.name+' · '+l.short+'</p>').join("")+btn("下载班次存档","download","primary"));return;}
    if(op==="upload"){$("upload").click();return;}
    if(op==="download"){const url=URL.createObjectURL(new Blob([JSON.stringify(record(),null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download="debt-district-shift.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);return;}
    act(op,...args.map(Number));
    if(source&&document.activeElement===document.body)document.querySelector('[data-op="'+raw+'"]:not(:disabled)')?.focus({preventScroll:true});
  }
  document.addEventListener("click",e=>{const el=e.target.closest("[data-op]");if(el)dispatch(el.dataset.op,el);});
  document.addEventListener("change",e=>{if(e.target.id==="audit-k"){auditK=Number(e.target.value);auditRow=null;auditStep=0;audit();}});
  $("audit").onclick=()=>{auditK=state.k;auditRow=null;auditStep=0;audit();};$("archive").onclick=arch;
  $("rules").onclick=()=>modal("借还规则",'<h3>1 / 接单</h3><p>第一关从提款后的账单开始。第二、三关先选拨款点和承诺额，对手可以在同一街区重复提款。</p><h3>2 / 调度</h3><p>点选街区。借入时每位邻居付一枚，贷出时给每位邻居一枚。途中可以欠款，所有街区非负即结清。</p><h3>3 / 结算</h3><p>每关一班三次机会。超过手数只结束本次挑战，破产需另有证据。第四关换你设计破产单。覆盖表收录每种提款的回放。</p>');
  $("close").onclick=()=>$("modal").close();
  $("upload").onchange=async e=>{const file=e.target.files[0];e.target.value="";if(!file)return;
    try{if(file.size>1e6)throw Error("文件超过 1 MB");const r=JSON.parse(await file.text());const restored=G.replay(r);state=restored;events=r.events;note="";guiding=false;save();$("modal").close();render();tell("已恢复班次。");}
    catch{tell("无法导入：文件内容无效，当前班次已保留。");}
  };
  render();
})();
