"use strict";
const byId = id => document.getElementById(id);
const saveKey = "tidal-cache-p12-v1";
const button = (id, text, disabled=false) => '<button id="'+id+'"'+(disabled?' disabled':'')+'>'+text+'</button>';
let chart = Ebb.makeCase(SURVEYS,0,24), state = Ebb.fresh(chart), message="", reviewQuery=null;
try {
  const raw=localStorage.getItem(saveKey);
  if (raw) ({chart,state}=Ebb.restore(SURVEYS,JSON.parse(raw)));
} catch { message="未能读取存档，已打开初始海图。"; }
function save() {
  try {localStorage.setItem(saveKey,JSON.stringify(state));byId("saved").textContent="已存于此浏览器";}
  catch {byId("saved").textContent="浏览器储存不可用";}
}
function modal(html) {
  byId("dialogBody").innerHTML=html;
  if (!byId("dialog").open) byId("dialog").showModal();
}
const coordList = ids => ids.length ? ids.map(Ebb.label).join("、") : "无";
function describe(i) {
  const port=chart.docks.indexOf(i);
  if (port>=0) return Ebb.ports[port];
  if (chart.candidates.includes(i)) return "候选高地";
  return chart.heights[i]<state.tide?"水域":"可步行滩地";
}
function queryName(q) { return Ebb.ports[Math.floor(q/3)]+" · "+Ebb.tides[q%3]; }
function drawMap() {
  const geo=byId("geography"), key=[chart.level,chart.seed,state.tide].join("/");
  if (geo.dataset.key!==key) {geo.innerHTML=drawCoast(chart,state.tide);geo.dataset.key=key;}
  const live=Ebb.remain(chart,state.queries), review=state.dug!==null && reviewQuery!==null;
  const route=review?Ebb.route(chart,reviewQuery,chart.target):[];
  const focus=document.activeElement, focused=focus && focus.dataset.tile;
  byId("cells").innerHTML=chart.heights.map((h,i)=>{
    const port=chart.docks.indexOf(i), candidate=chart.candidates.includes(i);
    const mark=state.marks.includes(i), filtered=state.aid && candidate && !live.includes(i);
    const classes=["cell",port>=0?"dock":"",port===state.dock?"portOn":"",candidate?"candidate":"",
      mark?"marked":"",filtered?"filtered":"",state.dug!==null && i===chart.target?"target":"",route.includes(i)?"route":""].filter(Boolean).join(" ");
    const name=Ebb.label(i)+" "+describe(i)+(mark?" 已划记":"")+(filtered?" 已排除":"");
    const symbol=port>=0 ? ["Ⅰ","Ⅱ","Ⅲ"][port] : candidate ? "" : h<state.tide ? "≈":"·";
    return '<button type="button" class="'+classes+'" data-tile="'+i+'" aria-current="'+(state.selected===i)+'" aria-label="'+name+'" tabindex="'+(i===(state.selected??chart.docks[state.dock])?0:-1)+'"><span class="symbol">'+symbol+'</span></button>';
  }).join("");
  if (focused!==undefined) document.querySelector('[data-tile="'+(state.selected??Number(focused))+'"]')?.focus({preventScroll:true});
}
function drawSelection(){
  let el=byId("selection");
  if (state.selected===null) {el.innerHTML='<span>点选海格，核对路线或标记藏点。</span>';return;}
  const i=state.selected, q=state.dock*3+state.tide, can=chart.candidates.includes(i);
  const potential=chart.rows[q][i];
  el.innerHTML='<span><strong>'+Ebb.label(i)+'</strong> · '+describe(i)+'<br>从当前码头测得 '+Ebb.report(potential)+'</span><span>'+
    (can && state.dug===null ? button("mark",state.marks.includes(i)?"撤销划记":"划记排除")+button("dig","开挖此格"):"")+'</span>';
}
function drawLog() {
  let prior=chart.candidates;
  byId("log").innerHTML=state.queries.length ? state.queries.map((q,idx)=>{
    const actual=chart.rows[q][chart.target];
    const keep=prior.filter(i=>chart.rows[q][i]===actual);
    const eliminated=prior.filter(i=>!keep.includes(i));
    prior=keep;
    const detail=eliminated.map(i=>Ebb.label(i)+" ("+Ebb.report(chart.rows[q][i])+")").join("，");
    return '<details><summary>'+String(idx+1).padStart(2,"0")+'　'+queryName(q)+' → <strong>'+Ebb.report(actual)+'</strong></summary><p>排除 '+eliminated.length+' 处：'+(detail||"无")+'。余 '+keep.length+' 处：'+coordList(keep)+'。</p></details>';
  }).join("") : '<p class="empty">尚未收到报告。选择码头和潮位，向测绘员发出第一签。</p>';
  byId("count").textContent=Ebb.remain(chart,state.queries).length+" 处待定";
}
let strategyPrefix=0;
function strategyPanel(recommend=false) {
  const closed=state.dug!==null, queries=state.queries.slice(0,strategyPrefix);
  const selected=closed && strategyPrefix<state.queries.length?state.queries[strategyPrefix]:state.dock*3+state.tide;
  // Only answers already paid for at this point in the log are passed to the planner.
  const publicReports=queries.map(q=>({q,answer:chart.rows[q][chart.target]}));
  const data=TideStrategy.investigate(chart.rows,chart.candidates,publicReports,chart.budget,selected);
  const {remaining,depth,chosen,best}=data;
  const prefixSelect=closed?'<label class="settings">推演起点<select id="strategyPrefix">'+
    Array.from({length:state.queries.length+1},(_,i)=>'<option value="'+i+'" '+(i===strategyPrefix?"selected":"")+'>'+
    (i===0?"出发前":"收到第 "+i+" 份报告后")+'</option>').join("")+'</select></label>':"";
  const safety=depth===0?"证据已经足够。在笔记核对唯一候选后就能开挖。":
    depth<=remaining?"你还有保证定位的问法，即使遇到最难区分的回报。":
    remaining===0?"调查签已耗尽，现有证据仍留下多个可能地点。":"剩余签数已无法保证每种回报都能定位。某些分支仍可能解出。";
  const used=queries.includes(selected);
  const current=chosen.branches.length===1?"所有候选都会给出同一回报，这次调查无法缩小范围。":
    "该组合会分出 "+chosen.branches.length+" 种回报。先用它，最坏共需 "+chosen.cost+" 签。";
  const guide=best && remaining>0?'<button id="showRecommendation" class="secondary">看一项调查建议</button>':"";
  let advice="";
  if (recommend && best && remaining>0) {
    advice='<div class="strategyAdvice"><h3>可以先问 '+queryName(best.q)+'</h3><p>下表列出每一种可能回报。「后续签」是收到该回报后，保证定位所需的最少签数。</p></div>'+
      '<table class="branchTable"><thead><tr><th>可能回报</th><th>余下候选</th><th>后续签</th></tr></thead><tbody>'+
      best.branches.map(b=>'<tr><td>'+Ebb.report(b.answer)+'</td><td>'+b.count+' 处</td><td>'+b.extra+' 签</td></tr>').join("")+
      '</tbody></table>'+(closed?"":'<button id="previewBest" class="primary" data-suggestion="'+best.q+'">预览建议组合</button>');
  }
  modal('<h2>'+(closed?"调查决策复盘":"调查策略推演")+'</h2>'+prefixSelect+
    '<div class="strategyNumbers"><div><small>当前候选</small><strong>'+data.count+'</strong> 处</div><div><small>剩余预算</small><strong>'+remaining+'</strong> 签</div><div><small>保证定位最少</small><strong>'+depth+'</strong> 签</div></div>'+
    '<p id="strategyStatus">'+safety+'</p>'+
    (depth>0?'<p><strong>'+queryName(selected)+'</strong>　'+(used?"此组合已经调查过。":current)+'</p>':"")+
    (recommend?advice:guide));
}
function openStrategy(){
  strategyPrefix=state.dug===null ? state.queries.length : 0;
  strategyPanel();
}
function drawEnd() {
  const el=byId("debrief");
  el.hidden=state.dug===null;
  if (el.hidden) return;
  const sites=Ebb.remain(chart,state.queries);
  let text=state.dug===chart.target?"信匣就在 "+Ebb.label(chart.target)+"。":"挖开 "+Ebb.label(state.dug)+" 后只剩沙砾。信匣在 "+Ebb.label(chart.target)+"。";
  text+=" 本局证据支持 "+sites.length+" 处："+coordList(sites)+"。";
  const paths=state.queries.map(q=>'<button class="secondary" data-replay="'+q+'" aria-pressed="'+(q===reviewQuery)+'">'+queryName(q)+'</button>').join("");
  const route=reviewQuery===null?null:Ebb.route(chart,reviewQuery,chart.target);
  el.innerHTML='<small>勘察结案</small><h3>'+Ebb.outcome(chart,state)+'</h3><p>'+text+'</p>'+
    (paths?'<p>查看原潮位与实走路线</p>'+paths:"")+
    (route?'<p id="reviewRoute">'+queryName(reviewQuery)+'：'+(route.length?route.map(Ebb.label).join(" → ")+"，共 "+(route.length-1)+" 步。":"潮水阻断步行路线。")+'</p>':"")+
    '<p>'+button("again","重玩本局")+' '+button("newgame","换海图或种子")+' '+button("analyzeRun","复盘调查决策")+'</p>';
}
function drawMobileStation(done,left,used) {
  byId("mobileStation").hidden=done;
  const q=state.dock*3+state.tide, last=state.queries.at(-1);
  byId("quickSetup").textContent=queryName(q)+"　⌄";
  const act=byId("quickAsk");
  act.disabled=done || !left || used;
  act.textContent=done?"已结案":!left?"签已用尽":used?"✓ 已勘察":"发签　→";
  const feedback=last===undefined ? "选择组合后发签" : "最近："+queryName(last)+" → "+Ebb.report(chart.rows[last][chart.target]);
  byId("quickFeedback").textContent="余 "+left+" 签　·　"+feedback;
}
function mobileSetup() {
  if (state.dug!==null) return;
  modal('<h2>选择调查组合</h2><div class="settings"><label>出发码头<select id="mobilePort">'+
    Ebb.ports.map((name,i)=>'<option value="'+i+'" '+(i===state.dock?"selected":"")+'>'+name+' · '+Ebb.label(chart.docks[i])+'</option>').join("")+
    '</select></label><label>观测潮位<select id="mobileTide">'+Ebb.tides.map((name,i)=>'<option value="'+i+'" '+(i===state.tide?"selected":"")+'>'+name+'</option>').join("")+
    '</select></label></div><p>预览组合免费，发签才消耗一次勘察。</p><button class="primary" id="applyQuick">预览此组合</button>');
}
function render(){
  const done=state.dug!==null,q=state.dock*3+state.tide,used=state.queries.includes(q), left=chart.budget-state.queries.length;
  byId("chartTitle").textContent=chart.name;
  byId("mapno").innerHTML="海图 "+String(chart.level+1).padStart(2,"0")+" / 03<br>SEED "+String(chart.seed).padStart(6,"0");
  byId("ports").innerHTML=Ebb.ports.map((name,d)=>'<button data-port="'+d+'" aria-pressed="'+(state.dock===d)+'">'+name+'<span>'+["Ⅰ","Ⅱ","Ⅲ"][d]+" · "+Ebb.label(chart.docks[d])+'</span></button>').join("");
  byId("tides").innerHTML=Ebb.tides.map((name,t)=>'<button data-tide="'+t+'" aria-pressed="'+(state.tide===t)+'">'+["▁","▄","▇"][t]+"　"+name+'</button>').join("");
  byId("tokens").innerHTML=left+" / "+chart.budget+"<small>剩余勘察签</small>";
  byId("forecast").textContent=Ebb.tides[state.tide]+"时，"+chart.heights.filter(h=>h>=state.tide).length+" 格露出水面。横纵相邻才可通行。";
  const ask=byId("ask");
  ask.disabled=done || used || !left;
  ask.textContent=done?"本局已结案":!left?"签已用尽 · 选高地开挖":used?"已勘察此组合":"发出勘察签　→";
  byId("hint").textContent=message;
  byId("aid").checked=state.aid;
  drawMap();drawSelection();drawLog();drawEnd();drawMobileStation(done,left,used);save();
}
function pick(i) {state.selected=i;drawMap();drawSelection();save();}
function newCase(level,seed) {
  chart=Ebb.makeCase(SURVEYS,level,seed);state=Ebb.fresh(chart);
  reviewQuery=null;message="";byId("dialog").close();render();window.scrollTo(0,0);
}
function caseMenu() {
  modal('<h2>选择海图</h2><p>三份港湾档案各有独立地形。相同海图和种子可重现同一谜局。</p><div class="settings"><label>港湾<select id="chooselevel">'+
    SURVEYS.map((b,i)=>'<option value="'+i+'" '+(i===chart.level?"selected":"")+'>'+b.name+" · "+b.budget+" 签</option>").join("")+
    '</select></label><label>种子号（0–999999）<input id="seed" inputmode="numeric" value="'+chart.seed+'"></label></div><p id="invalid" class="err" role="alert"></p><p>开始后会替换本机当前存档。</p><button id="start" class="primary">开始这局</button>');
}
document.addEventListener("click",event=>{
  const btn=event.target.closest("button"); if (!btn) return;
  const d=btn.dataset;
  if (d.tile!==undefined) {pick(Number(d.tile));return;}
  if (d.port!==undefined || d.tide!==undefined) {
    const key=d.port!==undefined?"dock":"tide";
    state[key]=Number(d.port??d.tide); reviewQuery=null;message="";render();
    document.querySelector('[data-'+(key==="dock"?"port":"tide")+'="'+state[key]+'"]').focus({preventScroll:true});return;
  }
  if (d.replay!==undefined) {
    reviewQuery=Number(d.replay);state.tide=reviewQuery%3;state.dock=Math.floor(reviewQuery/3);
    render();byId("chartTitle").scrollIntoView({block:"start"});return;
  }
  switch(btn.id){
    case "strategy":case "analyzeRun":openStrategy();break;
    case "showRecommendation":strategyPanel(true);break;
    case "previewBest":{
      const suggested=Number(d.suggestion);state.dock=Math.floor(suggested/3);state.tide=suggested%3;
      byId("dialog").close();message="已预览建议组合。确认调查时再发签。";render();break;
    }
    case "quickSetup":mobileSetup();break;
    case "applyQuick":
      state.dock=Number(byId("mobilePort").value);state.tide=Number(byId("mobileTide").value);
      byId("dialog").close();message="";render();break;
    case "quickAsk":case "ask": {
      const q=state.dock*3+state.tide;
      if (Ebb.ask(chart,state,q)) message=queryName(q)+"：测绘员回报「"+Ebb.report(chart.rows[q][chart.target])+"」。";
      render();break;
    }
    case "mark":{
      const i=state.selected;
      state.marks=state.marks.includes(i)?state.marks.filter(j=>j!==i):[...state.marks,i];render();
      byId("mark").focus({preventScroll:true});break;
    }
    case "dig":
      modal('<h2>在 '+Ebb.label(state.selected)+' 开挖？</h2><p>落铲即结案。目前证据支持 '+Ebb.remain(chart,state.queries).length+' 处。证明唯一位置并挖中信匣才算成功。</p><button class="primary" id="confirmDig">确认开挖</button> '+button("cancel","继续调查"));break;
    case "confirmDig":
      Ebb.dig(chart,state,state.selected);byId("dialog").close();message="";render();byId("debrief").scrollIntoView();break;
    case "cancel":byId("dialog").close();break;
    case "cases":case "newgame":caseMenu();break;
    case "again":newCase(chart.level,chart.seed);break;
    case "start":{
      const value=byId("seed").value.trim();
      if (!/^\d{1,6}$/.test(value)) {byId("invalid").textContent="请输入 0 至 999999 的整数。";break;}
      newCase(Number(byId("chooselevel").value),Number(value));break;
    }
    case "rules":modal('<h2>勘察员手册</h2><ol><li>菱形都是候选高地。信匣始终在其中一格，三码头以罗马数字标示。</li><li>先选码头，再选潮位。切换预览免费，发一签获得到信匣的最短步行距离区间。无法抵达时回报「不通」。</li><li>只能向上下左右走。点任一格，可查看若信匣在此会收到什么回报。与实测不符就划记排除；划记可以撤销。</li><li>展开航测笔记可逐格核查排除理由。辅助叠图会自动画出不相符的地点。</li><li>签数用尽后仍可落铲。证据只支持一格且挖中才算成功。每局都存在预算内的必胜调查策略。</li></ol><p>键盘：Tab 切换工具；方向键在海图逐格移动，Enter 选中。Esc 关闭手册。</p>');break;
  }
});
byId("dialogBody").addEventListener("change",event=>{
  if (event.target.id==="strategyPrefix") {strategyPrefix=Number(event.target.value);strategyPanel();byId("strategyPrefix").focus();}
});
byId("cells").addEventListener("keydown",event=>{
  const current=Number(event.target.dataset.tile);
  const offsets={ArrowLeft:-1,ArrowRight:1,ArrowUp:-6,ArrowDown:6};
  if (!Object.hasOwn(offsets,event.key)) return;
  event.preventDefault();
  const next=current+offsets[event.key];
  if (Ebb.neighbors(current).includes(next)) {pick(next);byId("cells").querySelector('[data-tile="'+next+'"]').focus();}
});
byId("aid").addEventListener("change",event=>{state.aid=event.target.checked;drawMap();save();});
render();
