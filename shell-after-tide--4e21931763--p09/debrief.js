"use strict";
// Each comparison starts with the actual position just before the selected tide.
function openDebrief() {
  const record=history.slice(), id=levelId, l=level();
  const rounds=record.map((chosen,t)=>{
    const state=E.replay(l,record.slice(0,t));
    const options=E.alternatives(l,state);
    const played=options.find(o=>o.action===chosen);
    const best=Math.max(...options.map(o=>o.ceiling));
    return {state,options,played,best};
  });
  let turn=rounds.findIndex(r=>r.played.ceiling<r.best);
  if(turn<0) turn=0;
  dialog('<div class="label">TIDE NOTES</div><h2>策略复盘</h2><p class="study-intro">'+l.title+' · 原局终分 '+E.score(l,base())+' / 60</p><div class="turns" aria-label="复盘潮次">'+rounds.map((_,i)=>'<button type="button" data-turn="'+i+'">第 '+(i+1)+' 潮</button>').join("")+'</div><section id="branch-chart"></section><button id="backresult" class="quiet">← 返回结算</button>');
  el("backresult").onclick=resultDialog;
  document.querySelector(".turns").addEventListener("click",ev=>{
    const t=ev.target.closest("[data-turn]");
    if(t){turn=Number(t.dataset.turn);showTurn()}
  });
  function showTurn(){
    const {options,played,best,state}=rounds[turn];
    const others=options.filter(o=>o.action!==played.action);
    const alternative=others.find(o=>o.ceiling===best && played.ceiling<best)
      || others.sort((a,b)=>b.immediate-a.immediate || a.ceiling-b.ceiling)[0] || played;
    document.querySelectorAll("[data-turn]").forEach(b=>b.setAttribute("aria-pressed",String(Number(b.dataset.turn)===turn)));
    el("branch-chart").innerHTML='<p class="original-move">原走法 · '+describe(state,played.action)+'</p><label for="variant">试算走法</label><select id="variant">'+options.map(o=>'<option value="'+o.action+'">'+describe(state,o.action)+'</option>').join("")+'</select><div id="comparison" aria-live="polite"></div><details id="continuation"><summary>查看达到上限的续走</summary><ol></ol></details><button id="practice" class="primary">从这一潮开始试走 →</button><p class="practice-hint">会保存为当前棋局。浏览器后退可返回原棋谱。</p>';
    el("variant").value=alternative.action;
    el("variant").onchange=showBranch;
    el("practice").onclick=()=>{
      // Give the original completed record its own back-stack entry, also after reload.
      const u=new URL(location.href);u.hash=code(id,record);
      window.history.replaceState(null,"",u.href);
      window.history.pushState(null,"",location.pathname+location.search);
      loadedAddress=location.href;
      const a=el("variant").value;
      el("modal").close();
      reset(id,record.slice(0,turn),a);save();
      el("release").focus();
    };
    showBranch();
  }
  function showBranch(){
    const {state,options,played}=rounds[turn];
    const choice=options.find(o=>o.action===el("variant").value);
    const row=(title,o)=>'<tr><th scope="row">'+title+'</th><td>'+o.immediate+'</td><td>'+o.ceiling+'</td></tr>';
    const sizes=E.widths(l);
    const chain=pools.map((pool,p)=>{
      const participants=choice.trace.filter(e=>e.pool===p);
      return '<div class="trace-pool"><b>'+pool+'</b> '+(participants.map(e=>crabNames[e.crab]+(e.accepts?'接 '+sizes[e.offered]:'拒 '+sizes[e.offered]+'，停')).join(' → ')||'空队')+'</div>';
    }).join("");
    el("comparison").innerHTML='<table class="outcomes"><caption class="sr">固定这一潮的动作后比较得分</caption><thead><tr><th>选择</th><th>潮后得分</th><th>终局上限</th></tr></thead><tbody>'+row("原走法",played)+row("试算",choice)+'</tbody></table><p class="ceiling-note">终局上限按余下各潮所有合法走法计算。</p><div class="trace-preview">'+chain+'</div>';
    const ol=document.querySelector("#continuation ol");
    ol.innerHTML="";
    let cursor=E.run(l,state,choice.action).state;
    for(const a of choice.path.slice(1)){
      const item=document.createElement("li");
      item.textContent='第 '+(cursor.t+1)+' 潮 · '+describe(cursor,a);
      ol.append(item);cursor=E.run(l,cursor,a).state;
    }
    el("continuation").hidden=choice.path.length===1;
  }
  showTurn();
}
