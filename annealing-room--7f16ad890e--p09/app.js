"use strict";
const $=id=>document.getElementById(id);
const bay="ABC", titles=["琥珀环","海青筒","橄榄碟"], casts=["amber","flute","shell"];
let book, frame=0, busy=false, film;
const targets = new Map();
function targetFor(level) {
  if (!targets.has(level)) targets.set(level,Kiln.minimumBoards(level));
  return targets.get(level);
}
const lvl=()=>orders[book.order], row=()=>book.rows[book.order], path=()=>row().run;
const state=()=>Kiln.replay(lvl(),path());
async function commit(run, choice=0) {
  if(busy)return;
  busy=true;
  document.querySelector("main").setAttribute("aria-busy","true");
  try {
    const result=await Archive.commit(row(),run);
    book.rows[book.order]=result.row;
    book.choice=result.ok?choice:0;
    $("notice").textContent=result.ok?"":"另一标签页已修改此窑。已载入最新一拍，请核对后重新操作。";
    if(!result.ok) $("notice").scrollIntoView({block:"nearest"});
    Archive.remember(book.order,book.choice);
    render();
  } catch {
    $("notice").textContent="本拍未能保存。请重试或重新打开页面。";
  } finally {busy=false;document.querySelector("main").setAttribute("aria-busy","false")}
}
const pad=n=>String(n).padStart(2,"0");
const endText={won:"合格出窑",cracked:"应力破裂",hot:"出窑超温"};
function problem(s) {
  if(s.status==="cracked"){
    const i=s.s.findIndex((v,i)=>v>lvl().cap[i]);
    return bay[i]+" 应力 "+s.s[i]+" 超过上限 "+lvl().cap[i];
  }
  if(s.status==="hot")return bay.split("").filter((_,i)=>s.t[i]>lvl().target).join("、")+" 超过出窑热量 "+lvl().target;
  return "";
}
function render() {
  const l=lvl(),s=state(),active=s.status==="playing";
  if(!s.left||!active)book.choice=0;
  const next=active?Kiln.step(l,s,book.choice):s;
  $("orderId").textContent="退火工单  /  "+pad(book.order+1)+" OF "+pad(orders.length);
  $("name").textContent=l.name;
  $("goal").textContent="共 "+l.wind.length+" 拍。完好出窑，每件热量 ≤ "+l.target+"。";
  $("pulse").textContent=active?"第 "+(s.turn+1)+" / "+l.wind.length+" 拍":endText[s.status];
  $("rack").innerHTML=titles.map((title,i)=>{
    const cap=l.cap[i],risk=next.s[i]>cap;
    const boundary=risk?(active?"超限 · 将裂":"超限 · 已裂"):next.s[i]===cap?"达限 · 可承受":"有余量";
    return '<article class="sample '+(risk?"risk ":"")+(book.choice===i && i?"barrier":"")+'"><div class="tag"><b>'+bay[i]+'</b>'+title+'</div><img class="specimen" alt="" src="assets/'+casts[i]+'.png"><div class="label">热量</div><div class="measure"><b>'+s.t[i]+'</b><span>'+(active?"→ "+next.t[i]:"")+'</span></div><div class="strain"><span>应力</span><b>'+s.s[i]+(active?"→"+next.s[i]:"")+' / '+cap+'</b></div><div class="meter"><i style="width:'+Math.min(100,next.s[i]/cap*100)+'%"></i></div><div class="boundary">'+boundary+'</div></article>';
  }).join("");
  $("stock").textContent=s.left+" / "+l.budget;
  for(const b of document.querySelectorAll("[data-choice]")){
    const a=Number(b.dataset.choice);
    b.setAttribute("aria-pressed",String(book.choice===a));
    b.disabled=!active||(!s.left&&a>0);
  }
  $("wind").innerHTML=l.wind.map(([w,p],i)=>'<div class="beat '+(i<s.turn?'done':active&&i===s.turn?'active':'')+'" aria-label="第 '+(i+1)+' 拍，'+bay[w]+' 额外散热 '+p+'"><small>'+pad(i+1)+(i<s.turn?" ✓":active&&i===s.turn?" ◀":"")+'</small><b>'+bay[w]+' −'+p+'</b></div>').join("");
  const forecast=$("forecast");
  forecast.className=problem(next)?"danger":"";
  forecast.textContent=active?(problem(next)?"预警 · "+problem(next):next.status==="won"?"预估 · 三件均可合格出窑":"预估 · 本拍无玻璃破裂"):s.status==="won"?"合格 · 三件玻璃均已冷却":endText[s.status]+" · "+problem(s);
  $("advance").textContent=active?"推进第 "+(s.turn+1)+" 拍  →":s.status==="won"?(book.order===orders.length-1?"打开工单册  ↗":"进入下一窑  →"):"重新入窑  ↺";
  $("undo").disabled=!s.turn;
  $("restart").disabled=!s.turn;
  $("record").textContent=s.turn?"已记录 "+s.turn+" 拍 · 用板 "+(l.budget-s.left)+" 块":"等待第一拍";
  $("review").disabled=!s.turn;
  const best=Archive.bestRoute(row());
  $("achieved").hidden=!best;
  if(best) {
    const cost=Kiln.boardsUsed(best), optimum=targetFor(l);
    $("bestScore").textContent="个人最佳 "+cost+" 块 / 最少 "+optimum+" 块";
    if(s.status==="won")
      forecast.textContent="合格 · 本次用板 "+Kiln.boardsUsed(path())+" 块。"+(cost===optimum?"个人已达最少用量。":"这张工单还能再省 "+(cost-optimum)+" 块。");
  }
}
function choose(a){if(busy)return;book.choice=a;Archive.remember(book.order,a);render()}
document.querySelectorAll("[data-choice]").forEach(b=>b.onclick=()=>choose(Number(b.dataset.choice)));
function switchTo(i){
  if(busy)return;
  book.order=i;book.choice=0;Archive.remember(i,0);render();if($("modal").open)$("modal").close();
}
function reset(){return commit([])}
$("advance").onclick=()=>{
  const s=state();
  if(s.status==="won"){
    if(book.order===orders.length-1)catalog();
    else switchTo(book.order+1);
    return;
  }
  if(s.status!=="playing"){reset();return}
  return commit([...path(),book.choice]);
};
$("undo").onclick=()=>{if(path().length)return commit(path().slice(0,-1),path().at(-1))};
$("restart").onclick=reset;
function modal(title,html){
  $("dialogtitle").textContent=title;
  $("dialogbody").innerHTML=html;
  if(!$("modal").open)$("modal").showModal();
}
$("close").onclick=()=>$("modal").close();
$("guide").onclick=()=>{
  const l=lvl();
  modal("操作手册",'<ol class="rules"><li>选择直通或隔开一对工位。观察三件玻璃的箭头：左边是当前读数，右边是执行后的准确预估。应力斜线后为上限。</li><li>每个开放接缝同时由热向冷传递温差的四分之一，取整数。一块隔板只保留一拍，阻断该接缝。</li><li>然后全窑热量各减 1，风口工位再减时序标出的数值，最低为 0。</li><li>每件应力加上本拍热量变化的绝对值，再减其缓冲值，最低为 0。本窑 A / B / C 的缓冲值为 '+l.safe.join(" / ")+'。超过各自上限会立刻破裂。</li><li>在最后一拍结算热量。允许随时撤回、重排或从工单册挑选另一窑。进度自动保存在本机浏览器。</li></ol>');
};
async function catalog(){
  if(busy)return;
  busy=true;
  try {book.rows=await Archive.readAll();render()}
  catch {$("notice").textContent="未能刷新工单册，显示本标签页的最近记录。"}
  finally {busy=false}
  modal("工单册",'<p class="tip">已完成 '+book.rows.filter(r=>r.won).length+' / '+orders.length+' 窑。每张工单单独保留进度。</p>'+orders.map((l,i)=>'<button class="outline orderrow" data-order="'+i+'"><span>'+pad(i+1)+'　'+l.name+'</span><small>'+(book.rows[i].won?"已出窑":book.rows[i].run.length?"已记录 "+book.rows[i].run.length+" 拍":l.wind.length+" 拍")+'</small></button>').join(""));
  document.querySelectorAll("[data-order]").forEach(b=>b.onclick=()=>switchTo(Number(b.dataset.order)));
}
$("catalog").onclick=catalog;
function showFrame(){
  const l=lvl(), route=film.route, s=Kiln.replay(l,route.slice(0,frame));
  const action=route[frame-1],wind=l.wind[frame-1];
  const message=frame?Kiln.labels[action]+" · 风口 "+bay[wind[0]]+" −"+wind[1]:"入窑时刻";
  const trace=[0,...route].map((_,i)=>'<button data-frame="'+i+'" aria-label="'+(i?"第 "+i+" 拍":"入窑")+'" aria-pressed="'+(i===frame)+'">'+(i||"入窑")+'</button>').join("");
  const comparison=film.best && frame>0 && frame<=path().length && action!==path()[frame-1]
    ? '<p class="tip">当前这次试排在同一拍选择了「'+Kiln.labels[path()[frame-1]]+'」。</p>':"";
  const score=film.best?'<p class="score">个人最佳 '+Kiln.boardsUsed(route)+' 块 · 理论最少 '+targetFor(l)+' 块</p>':"";
  modal(film.best?"节料纪录回放":"逐拍回放",'<div class="replaybox"><div class="micro">'+l.name+' / '+pad(frame)+' OF '+pad(route.length)+'</div>'+score+'<nav class="trace" aria-label="选择回放拍数">'+trace+'</nav><p>'+message+'</p>'+comparison+'<div class="framevals">'+titles.map((_,i)=>bay[i]+'　热量 '+s.t[i]+'　应力 '+s.s[i]+' / '+l.cap[i]).join("<br>")+'</div><p>隔板余量 '+s.left+(s.status!=="playing"?" · "+endText[s.status]:"")+'</p></div><div class="secondary"><button class="outline" id="prev">← 上一拍</button><button class="outline" id="next">下一拍 →</button></div>');
  $("prev").disabled=!frame;$("next").disabled=frame===route.length;
  $("prev").onclick=()=>{frame--;showFrame();($("prev").disabled?$("next"):$("prev")).focus()};
  $("next").onclick=()=>{frame++;showFrame();($("next").disabled?$("prev"):$("next")).focus()};
  for(const button of document.querySelectorAll("[data-frame]"))button.onclick=()=>{
    frame=Number(button.dataset.frame);showFrame();document.querySelector('[data-frame="'+frame+'"]').focus();
  };
}
function startFilm(best) {
  const route=best?Archive.bestRoute(row()):path();
  if(!route?.length)return;
  frame=0;film={route:route.slice(),best};showFrame();
}
$("review").onclick=()=>startFilm(false);
$("bestReview").onclick=()=>startFilm(true);
Archive.open().then(saved=>{
  book=saved;
  render();
  document.querySelector("main").inert=false;
  document.querySelector("main").setAttribute("aria-busy","false");
  $("guide").disabled=false;
});
