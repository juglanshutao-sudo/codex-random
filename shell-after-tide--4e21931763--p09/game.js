"use strict";
const E=window.Tide, A=window.Art, el=id=>document.getElementById(id);
const crabNames=["小栗","海松","豆豆","绯绯","苔青","月砂"], pools=["东池","西池"];
const key="shell-after-tide-v1";
let levelId=0, history=[], pending=".", busy=false, generation=0, note="", flash=null;
let frame=null, logs=[], loadedAddress="";
const level=()=>E.levels[levelId];
const base=()=>E.replay(level(),history);
const reduced=()=>window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const roman=["I","II","III"];
function valid(id,h){
  if(!Number.isInteger(id)||!E.levels[id]||!Array.isArray(h)||h.length>3) throw Error("棋谱格式有误");
  E.replay(E.levels[id],h);
}
function code(id,h) {
  const moves=h.map(a=>a==="."?"0":a.toLowerCase().replace(">","x"));
  return "T1-"+(id+1)+"-"+moves.join(".");
}
function decode(text) {
  const m=/^T1-([1-3])-((?:0|[ab](?:x|[1-5]))(?:\.(?:0|[ab](?:x|[1-5]))){2})$/.exec(text);
  if(!m) throw Error("棋谱格式有误");
  const id=Number(m[1])-1, h=m[2].split(".").map(v=>v==="0"?".":v.toUpperCase().replace("X",">"));
  valid(id,h);return {id,h};
}
function save(){
  if(location.hash)return;
  const snapshot={id:levelId,h:history.slice(),p:pending};
  try{localStorage.setItem(key,JSON.stringify(snapshot))}catch{}
  try{window.history.replaceState({tide:snapshot},"",location.href)}catch{}
}
function reset(id,h=[],plan="."){
  valid(id,h); levelId=id;history=h.slice();pending=".";frame=null;flash=null;note="";logs=[];
  let s=E.initial(level());
  for(const a of history){const res=E.run(level(),s,a);logs.push({a,trace:res.trace,s});s=res.state}
  if(s.t<3&&E.actions(s).includes(plan)) pending=plan;
  el("level").value=String(id);
  render();
}
function removeHash(){
  if(location.hash) window.history.pushState(null,"",location.pathname+location.search);
  loadedAddress=location.href;
}
function describe(s,a){
  if(a===".") return "沿用当前队列";
  const p=a[0]==="A"?0:1,q=s.q[p];
  if(a[1]===">")return crabNames[q[0]]+"从"+pools[p]+"队首移至"+pools[1-p]+"队尾";
  const k=Number(a[1]);return pools[p]+crabNames[q[k-1]]+"与"+crabNames[q[k]]+"交换次序";
}
function eventText(e){
  const sz=E.widths(level()), n=crabNames[e.crab], old=sz[e.old], incoming=sz[e.offered];
  return e.accepts?n+"搬入 "+incoming+" 号壳，交出 "+old+" 号壳。":n+"留下 "+old+" 号壳，"+incoming+" 号空壳在此停传。";
}
function render(){
  const s=base(), l=level(), sz=E.widths(l), current=frame||s;
  const q=frame?frame.q:E.reorder(s,pending);
  const end=s.t===3, shown=Math.min(s.t,2);
  const locked=busy||end||pending!=="."||s.left===0;
  el("guide").disabled=busy; el("level").disabled=busy; el("restart").disabled=busy;
  const fit=current.held.filter((v,i)=>sz[v]===l.ideal[i]).length;
  el("score").innerHTML='<span>合身 <strong>'+fit+'</strong> / 6</span><span aria-hidden="true">·</span><span>适配 <strong>'+E.score(l,current)+'</strong> / 60</span>';
  el("board").innerHTML=q.map((queue,p)=>{
    const prefix=p?"B":"A";
    const transfer='<button class="transfer" data-action="'+prefix+'>" '+(locked||!queue.length?"disabled":"")+' aria-label="'+pools[p]+'队首移至'+pools[1-p]+'队尾">队首换池 ↗</button>';
    const offer=frame?frame.offers[p]:6+shown*2+p;
    const member=(crab,k)=>{
      const match=flash&&flash.crab===crab;
      const adjust=k?'<button class="swap" data-action="'+prefix+k+'" '+(locked?"disabled":"")+' aria-label="'+pools[p]+'交换'+crabNames[queue[k-1]]+'和'+crabNames[crab]+'">⇄</button>':"";
      return '<div class="piece '+(match?(flash.accepts?"hit":"stop"):"")+'">'+adjust+A.crab(crab,current.held[crab])+'<strong>'+crabNames[crab]+'</strong><div class="measure" aria-label="现壳'+sz[current.held[crab]]+'，理想'+l.ideal[crab]+'">'+sz[current.held[crab]]+' <span>→</span> '+l.ideal[crab]+'</div></div>';
    };
    return '<section class="pool"><div class="poolbar"><div class="heading"><b>'+pools[p]+'</b><small>'+(p?"West Pool":"East Pool")+'</small></div>'+transfer+'</div><div class="lane"><div class="offered">'+A.empty(end?s.spent[4+p]:offer)+'<b>'+(end?"余壳":"空壳")+' <em>'+sz[end?s.spent[4+p]:offer]+'</em></b></div><div class="queue">'+(queue.map(member).join("")||'<span class="empty-pool">池中无蟹</span>')+'</div></div></section>';
  }).join("");
  el("tidecount").textContent=end?"退潮完毕":"第 "+(shown+1)+" / 3 潮";
  el("forecast").innerHTML=l.tides.map((v,i)=>'<tr class="'+(i<s.t?"done":i===s.t?"current":"")+'"><td>'+roman[i]+(i<s.t?" · 已过":i===s.t?" · 当前":"")+'</td><td>'+v[0]+'</td><td>'+v[1]+'</td></tr>').join("");
  const left=s.left-(pending==="."?0:1);
  el("tokens").innerHTML='<span>余下调位</span><span><b aria-hidden="true">'+"●".repeat(left)+"○".repeat(l.budget-left)+'</b> '+left+' / '+l.budget+'</span>';
  el("plan-title").textContent=end?"潮汐结算":busy?"正在交接":"本潮计划";
  el("plantext").textContent=note|| (end?"六只寄居蟹的退潮记录已归档。":pending==="."?"可交换邻蟹或把队首移去另一池队尾。":describe(s,pending)+"。");
  const controls=el("controls");
  controls.innerHTML=end?'<button class="primary" id="result">查看结局 →</button>':'<div class="control-row">'+(pending!=="."&&!busy?'<button class="secondary" id="undo">撤销</button>':'')+'<button class="primary" id="release" '+(busy?"disabled":"")+'>'+(busy?"交接中…":"放第 "+(s.t+1)+" 潮 →")+'</button></div>';
  el("result")?.addEventListener("click",resultDialog);
  el("undo")?.addEventListener("click",()=>{pending=".";note="";save();render();el("release").focus()});
  el("release")?.addEventListener("click",()=>release(false));
  renderLog();
}
function renderLog(){
  el("log").innerHTML=logs.length?logs.map((row,i)=>{
    const moves=row.trace.filter(e=>e.accepts).length;
    return '<details '+(i===logs.length-1?"open":"")+'><summary>第 '+(i+1)+' 潮 · '+moves+' 次换壳 · '+describe(row.s,row.a)+'</summary><ul>'+row.trace.map(e=>'<li><span class="log-pool">'+pools[e.pool]+'</span> '+eventText(e)+'</li>').join("")+'</ul></details>';
  }).reverse().join(""):'<p class="empty-log">放潮后，这里会记录谁接过了谁的壳。</p>';
}
el("board").addEventListener("click",ev=>{
  const btn=ev.target.closest("[data-action]");
  if(!btn||btn.disabled||busy||pending!=="."||base().t===3)return;
  const action=btn.dataset.action;
  if(!E.actions(base()).includes(action)) return;
  pending=action;note="";save();render();el("announce").textContent=describe(base(),action);el("release").focus({preventScroll:true});
});
async function release(isReplay){
  if((busy&&!isReplay)||base().t===3)return;
  const ticket=generation;
  busy=true;const s=base(),a=pending, res=E.run(level(),s,a), t=s.t;
  const speed=reduced()?0:isReplay?115:330;
  frame={...s,q:res.state.q,held:s.held.slice(),offers:[6+2*t,7+2*t]};
  for(const e of res.trace){
    flash=e;
    if(e.accepts){frame.held[e.crab]=e.offered;frame.offers[e.pool]=e.old}
    note=pools[e.pool]+" · "+eventText(e);
    render();if(speed)await wait(speed);
    if(ticket!==generation)return;
  }
  logs.push({a,s,trace:res.trace});history.push(a);pending=".";flash=null;frame=null;
  busy=isReplay; note=history.length===3?"":("上一潮共换壳 "+res.trace.filter(e=>e.accepts).length+" 次。可为本潮调位或直接放潮。");
  if(!isReplay)save();
  render();el("announce").textContent="第 "+(t+1)+" 潮交接结束";
  if(history.length===3&&!isReplay) resultDialog();
}
function dialog(html){
  el("dialoginner").innerHTML=html;
  if(!el("modal").open)el("modal").showModal();
}
function resultDialog(){
  const s=base(),l=level(), sz=E.widths(l);
  const n=s.held.filter((id,i)=>sz[id]===l.ideal[i]).length;
  const record=code(levelId,history);
  const u=new URL(location.href);u.hash=record;
  dialog('<div class="modal-art">'+A.crab(1,2)+'</div><div class="label">LOW TIDE</div><h2>'+ (n===6?"全员安居":"退潮时分")+'</h2><p><span class="score-big">'+E.score(l,s)+'</span> / 60 分<br>'+l.title+'有 '+n+' / 6 只寄居蟹穿上理想尺寸。</p><button class="study-button" id="study">打开策略复盘 <span>↗</span></button><label for="share">棋谱链接</label><code class="replay-code">'+record+'</code><input id="share" class="linkinput" readonly><p class="control-row"><button class="secondary" id="playagain">重播棋谱</button><button class="primary" id="next">'+(levelId<2?"进入下一关 →":"重玩本关 ↺")+'</button></p>');
  el("study").onclick=()=>openDebrief();
  el("share").value=u.href;el("share").addEventListener("focus",ev=>ev.target.select());
  el("playagain").onclick=()=>playReplay(levelId,history.slice());
  el("next").onclick=()=>{el("modal").close();removeHash();reset(levelId<2?levelId+1:levelId);save()};
}
async function playReplay(id,h){
  if(busy)return;
  const ticket=++generation;
  el("modal").close();busy=true;reset(id);
  for(const a of h){
    pending=a;await release(true);
    if(ticket!==generation)return;
  }
  busy=false;render();resultDialog();
}
el("close").onclick=()=>el("modal").close();
el("guide").onclick=()=>dialog('<div class="label">FIELD MANUAL</div><h2>怎样换壳？</h2><ul><li>三潮后尽量让六只蟹的现壳宽等于理想值，每差 1 便从 60 分扣 1 分。</li><li>两池分别从左侧空壳开始。新壳严格更接近理想值，蟹便搬入，旧壳传给下一只。一样合适也会拒绝，此池本潮就此停传。</li><li>全关共两次调位，每潮最多用一次。点 ⇄ 交换相邻两只，或把一池队首移到另一池队尾。队列持续到下一潮。</li><li>潮表预告全部空壳。放潮前可以撤销，放潮后可在换壳记录查看每次停传。</li><li>页面会在本机保存进度；终局棋谱链接可分享、重播。</li></ul>');
el("restart").onclick=()=>dialog('<h2>重开'+level().title+'？</h2><p>本关将回到第一潮，恢复两次调位。</p><button class="primary" id="confirmrestart">确定重开</button>');
el("restart").addEventListener("click",()=>{el("confirmrestart").onclick=()=>{el("modal").close();removeHash();reset(levelId);save()}});
el("level").innerHTML=E.levels.map((l,i)=>'<option value="'+i+'">'+String(i+1).padStart(2,"0")+' · '+l.title+' / '+l.grade+'</option>').join("");
el("level").onchange=ev=>{removeHash();reset(Number(ev.target.value));save()};
el("brand").innerHTML=A.wave+"<span>潮间手记</span>";document.querySelector(".specimen").innerHTML=A.crab(0);
function loadAddress(){
  generation++;
  busy=false;
  if(el("modal").open)el("modal").close();
  let invalid=false;
  if(location.hash){
    try{
      const record=decode(location.hash.slice(1));
      loadedAddress=location.href;
      reset(record.id,record.h);
      resultDialog();
      return;
    }catch{
      invalid=true;
      window.history.replaceState(null,"",location.pathname+location.search);
    }
  }
  loadedAddress=location.href;
  try{
    const data=window.history.state?.tide || JSON.parse(localStorage.getItem(key)||"null");
    if(data)reset(data.id,data.h,data.p);else reset(0);
  }catch{reset(0)}
  if(invalid){note="棋谱读取失败。已恢复本机棋局，可继续放潮。";render()}
  save();
}
window.addEventListener("popstate",loadAddress);
window.addEventListener("hashchange",()=>{if(loadedAddress!==location.href)loadAddress()});
loadAddress();
