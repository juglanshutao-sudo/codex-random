"use strict";
const $=id=>document.getElementById(id);
const P=Palace, witnesses=["钟正","书记","门吏"];
const key="palace-parcel-v1";
let state, game;
const fresh=(index=0,seed=P.campaign[index]?.seed)=>({index,seed,asked:[],selected:null,result:null});
function read(){
  try{
    const s=JSON.parse(localStorage.getItem(key));
    if(!s||![-1,0,1,2].includes(s.index)||typeof s.seed!=="string"||!s.seed.trim()||s.seed.length>64||
      (s.index>=0&&s.seed!==P.campaign[s.index].seed))return fresh();
    const g=P.create(s.seed,s.index<0?1:s.index);
    if(!Array.isArray(s.asked)||s.asked.length>g.budget||new Set(s.asked).size!==s.asked.length||
      !s.asked.every(q=>g.options.includes(q))||!(s.selected===null||P.all.includes(s.selected)))return fresh();
    const pool=P.candidates(g,s.asked);
    if(s.result!==null&&!(s.result==="delivered"&&s.selected===g.target&&pool.length===1)&&
      !(s.result==="wrong"&&s.selected!==null&&s.selected!==g.target&&pool.length===1)&&
      !(s.result==="late"&&s.asked.length===g.budget&&pool.length>1))return fresh();
    if(s.notes && (!Array.isArray(s.notes.held)||!s.notes.held.every(i=>P.all.includes(i))||
      new Set(s.notes.held).size!==s.notes.held.length||!g.options.includes(s.notes.probe)))delete s.notes;
    return s;
  }catch{return fresh();}
}
function save(){try{localStorage.setItem(key,JSON.stringify(state));}catch{/* Game remains playable with storage disabled. */}}
const address=i=>P.rooms[i]+" · "+game.doors[i]+" 号";
const label=q=>q===9?"门牌奇偶":"距"+P.rooms[q];
const value=(q,v)=>q===9?(v?"单号":"双号"):v+" 程";
const measurement=(q,room)=>label(q)+"为"+value(q,P.observed(game,q,room));
const statement=c=>c.q===9?"「收信人的门牌是"+value(c.q,c.value)+"。」":"「从"+P.rooms[c.q]+"出发，最短走 "+c.value+" 程。」";
function notify(msg){$("status").textContent=msg;}
function render(){
  const c=P.campaign[state.index];
  $("edition").textContent=c?"宫廷邮差手记　／　第 "+["一","二","三"][state.index]+" 案 · "+c.title:"自选案号　／　"+state.seed;
  $("case-name").textContent=c?c.intro:"自选案号 "+state.seed+" · 输入同一案号可重现此案";
  $("map").innerHTML=drawMap(game,state.selected);
  $("map").querySelectorAll(".room").forEach(el=>{
    function select(){
      if(state.result){ending();return;}
      state.selected=Number(el.dataset.room);save();render();
      $("map").querySelector('[data-room="'+state.selected+'"]').focus({preventScroll:true});
    }
    el.onclick=select;el.onkeydown=e=>{if(["Enter"," "].includes(e.key)){e.preventDefault();select();}};
  });
  $("chosen").textContent=state.selected===null?"请在图上选房":address(state.selected);
  $("deliver").disabled=!state.result&&state.selected===null;
  $("deliver").innerHTML=state.result?"查看回执 <b>↗</b>":"封缄投递 <b>→</b>";
  $("claims").innerHTML=game.claims.map((c,i)=>'<li><span class="witness">'+witnesses[i]+'</span><span class="claim-text">'+statement(c)+'</span></li>').join("");
  $("quota").textContent="余 "+(game.budget-state.asked.length)+" / "+game.budget+" 次";
  $("questions").innerHTML=game.options.map(q=>'<button data-q="'+q+'" '+(state.asked.includes(q)||state.result||state.asked.length>=game.budget?'disabled':'')+'>'+label(q)+'</button>').join("");
  $("questions").querySelectorAll("button").forEach(el=>el.onclick=()=>ask(Number(el.dataset.q)));
  $("answers").innerHTML=state.asked.map(q=>'<p>✓ '+measurement(q,game.target)+'</p>').join("");
}
function ask(q){
  if(state.result||state.asked.includes(q)||!game.options.includes(q)||state.asked.length>=game.budget)return;
  state.asked.push(q);
  const count=P.candidates(game,state.asked).length;
  if(count>1&&state.asked.length===game.budget)state.result="late";
  save();render();notify(count===1?"证据已足以锁定一个地址。请在图上选房后投递。":"实测入卷。尚有 "+count+" 个地址符合现有证据。");
  if(state.result)ending();
}
function modal(content){
  $("dialog-content").innerHTML=content;
  if(!$("dialog").open)$("dialog").showModal();
}
function closeModal(){$("dialog").close();}
$("close").onclick=closeModal;
$("dialog").onclick=e=>{if(e.target===$("dialog")){const r=$("dialog").getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)closeModal();}};
function start(s){if($("dialog").open)closeModal();state=s;game=P.create(s.seed,s.index<0?1:s.index);save();notify("");render();window.scrollTo(0,0);}
function how(){
  modal('<div class="eyebrow">COURIER HANDBOOK</div><h2>邮差须知</h2><ol><li>每条双线回廊长一程，同一房间距离为零。房间下方是门牌号。</li><li>三段口供至多一段不实。若某房与两段口供相悖，即可排除。</li><li>点「距某房」询问该处到收信处的最短距离，或查门牌单双。每次实测消耗一次机会，答案完全可靠。</li><li>证据足以唯一定位后，在图上选房并投递。机会用尽仍有歧义就会误期，投错则退回。回执可查看逐房推理。</li></ol><button class="primary" id="got">回到舆图</button>');
  $("got").onclick=closeModal;
}
function custom(){
  modal('<div class="eyebrow">PRIVATE DISPATCH</div><h2>自选案号</h2><p>输入任意案号，领取一封可重现的密信。开新案会替换当前进度。三案手记可从这里重新开始。</p><form id="seed-form"><label for="seed">案号</label><input id="seed" maxlength="64" required placeholder="例如 霜降七号" autocomplete="off"><div class="buttons"><button class="primary">领取密信</button><button type="button" class="secondary" id="campaign">重开三案手记</button></div></form>');
  $("seed-form").onsubmit=e=>{e.preventDefault();const seed=$("seed").value.trim();if(seed)start(fresh(-1,seed));else $("seed").focus();};
  $("campaign").onclick=()=>start(fresh());
}
// This notebook is a counterfactual scratchpad. Its forecasts only read the public floor plan.
function notebook(){
  if(!state.notes)state.notes={held:[...P.all],probe:game.options[0]};
  const notes=state.notes;
  modal('<div class="eyebrow">COURIER NOTEBOOK</div><h2>投前推演簿</h2><p>留下你认为可能的房间，预演一次核验。每一栏列出会给出同一答复的地址；推演不消耗额度。</p><fieldset class="hypotheses"><legend>我的候选房间</legend>'+P.all.map(i=>'<label><input type="checkbox" data-hyp="'+i+'" '+(notes.held.includes(i)?'checked':'')+'>'+P.rooms[i]+'</label>').join("")+'</fieldset><label for="trial" class="trial-label">预演核验</label><select id="trial">'+game.options.map(q=>'<option value="'+q+'" '+(notes.probe===q?'selected':'')+'>'+label(q)+'</option>').join("")+'</select><div id="forecast" aria-live="polite"></div><div class="buttons"><button class="primary" id="execute"></button><button class="secondary" id="back-map">回到舆图</button></div>');
  function forecast(){
    const groups=new Map();
    for(const room of notes.held){
      const answer=P.observed(game,notes.probe,room);
      if(!groups.has(answer))groups.set(answer,[]);
      groups.get(answer).push(P.rooms[room]);
    }
    $("forecast").innerHTML=groups.size?[...groups].sort(([a],[b])=>a-b).map(([v,list])=>'<p><b>'+value(notes.probe,v)+'</b> '+list.join("、")+'</p>').join(""):'<p>至少勾选一间房，才能预演可能的答复。</p>';
    $("execute").disabled=Boolean(state.result)||state.asked.includes(notes.probe)||state.asked.length>=game.budget;
    $("execute").textContent=state.result?"本案已结":state.asked.includes(notes.probe)?"已调取本项":"调取此项（用 1 次）";
    save();
  }
  $("dialog-content").querySelectorAll("[data-hyp]").forEach(el=>el.onchange=()=>{
    const i=Number(el.dataset.hyp);
    notes.held=el.checked?[...notes.held,i].sort((a,b)=>a-b):notes.held.filter(r=>r!==i);
    forecast();
  });
  $("trial").onchange=e=>{notes.probe=Number(e.target.value);forecast();};
  $("execute").onclick=()=>{closeModal();ask(notes.probe);};
  $("back-map").onclick=closeModal;forecast();
}
$("notebook").onclick=notebook;
function explain(room,used){
  const bad=P.errors(game,room);
  if(bad.length>1)return bad.map(i=>witnesses[i]).join("、")+"的口供都不符";
  for(const q of used){
    const v=P.observed(game,q,room),truth=P.observed(game,q,game.target);
    if(v!==truth)return label(q)+"应为"+value(q,v)+"，实测为"+value(q,truth);
  }
  return "与口供及实测相容";
}
function ending(){
  const success=state.result==="delivered", late=state.result==="late", finale=success&&state.index===2;
  const cert=P.certificate(game);
  const used=late?cert.asked:state.asked;
  const bad=P.errors(game,game.target);
  const title=late?"误了邮期":!success?"退件回执":finale?"三案结卷":"投递签收";
  const intro=late?"额度用尽，仍有 "+P.candidates(game,state.asked).length+" 个可能的地址。":success?(P.campaign[state.index]?.end||"门内传来拆封的纸响。这封密信已由主人签收。"):"信投到了"+address(state.selected)+"，门上的回执印章不符。";
  modal('<div class="eyebrow">DISPATCH RECEIPT</div><h2>'+title+'</h2><p>'+intro+'</p><p><b>正址　'+address(game.target)+'</b><br>'+ (bad.length?witnesses[bad[0]]+"的口供失实，实际"+measurement(game.claims[bad[0]].q,game.target)+"。":"三份口供都属实。")+'</p><details><summary>查看逐房排除证书</summary><p>'+(late?"可复现的核验路径":"本次核验")+'　'+used.map(q=>measurement(q,game.target)).join("；")+'。</p><ol class="certificate">'+P.all.map(i=>'<li><b>'+P.rooms[i]+'</b>　'+explain(i,used)+'</li>').join("")+'</ol></details><div class="buttons">'+(success&&state.index>=0&&state.index<2?'<button class="primary" id="next">领取下一封信 →</button>':'<button class="primary" id="another">'+(success?'领取自选案':'再投一次')+'</button>')+(success?'<button class="secondary" id="replay">重玩本案</button>':'')+'</div>');
  if($("next"))$("next").onclick=()=>start(fresh(state.index+1));
  if($("another"))$("another").onclick=success?custom:()=>start(fresh(state.index,state.seed));
  if($("replay"))$("replay").onclick=()=>start(fresh(state.index,state.seed));
}
$("help").onclick=how;$("custom").onclick=custom;
$("restart").onclick=()=>{
  modal('<h2>重开本案？</h2><p>舆图与密信相同，核验次数恢复，已录答复清空。</p><div class="buttons"><button class="primary" id="yes">重新领取</button><button class="secondary" id="cancel">继续本案</button></div>');
  $("yes").onclick=()=>start(fresh(state.index,state.seed));$("cancel").onclick=closeModal;
};
$("deliver").onclick=()=>{
  if(state.result){ending();return;}
  const pool=P.candidates(game,state.asked);
  if(pool.length!==1){notify("已有证据仍允许 "+pool.length+" 个地址。请调取实测后再投递。");return;}
  state.result=state.selected===game.target?"delivered":"wrong";save();render();ending();
};
state=read();game=P.create(state.seed,state.index<0?1:state.index);render();if(state.result)ending();
