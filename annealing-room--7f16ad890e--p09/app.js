"use strict";
const $=id=>document.getElementById(id);
const key="annealing-room-7f16ad890e-v1";
const bay="ABC", titles=["琥珀环","海青筒","橄榄碟"], casts=["amber","flute","shell"];
const blank=()=>({order:0,runs:orders.map(()=>[]),wins:orders.map(()=>false),choice:0});
const validIndex=i=>Number.isInteger(i)&&i>=0&&i<orders.length;
function restore() {
  try {
    const raw=localStorage.getItem(key);
    if(raw===null)return blank();
    const v=JSON.parse(raw);
    if(!validIndex(v.order)||!Array.isArray(v.runs)||v.runs.length!==orders.length||!Array.isArray(v.wins)||v.wins.length!==orders.length||!v.wins.every(x=>typeof x==="boolean")||![0,1,2].includes(v.choice))throw Error();
    v.runs.forEach((path,i)=>{
      if(!Array.isArray(path)||path.length>orders[i].wind.length)throw Error();
      Kiln.replay(orders[i],path);
    });
    return v;
  } catch {
    $("notice").textContent="未能读取本机进度，已从第一张工单开始。";
    return blank();
  }
}
let book=restore(), frame=0;
const lvl=()=>orders[book.order], path=()=>book.runs[book.order], state=()=>Kiln.replay(lvl(),path());
function save() {
  try {localStorage.setItem(key,JSON.stringify(book))}
  catch {$("notice").textContent="本机无法写入存档。本次仍可继续。"}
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
    return '<article class="sample '+(risk?"risk ":"")+(book.choice===i && i?"barrier":"")+'"><div class="tag"><b>'+bay[i]+'</b>'+title+'</div><img class="specimen" alt="" src="assets/'+casts[i]+'.png"><div class="label">热量</div><div class="measure"><b>'+s.t[i]+'</b><span>'+(active?"→ "+next.t[i]:"")+'</span></div><div class="strain"><span>应力</span><b>'+s.s[i]+(active?"→"+next.s[i]:"")+' / '+cap+'</b></div><div class="meter"><i style="width:'+Math.min(100,next.s[i]/cap*100)+'%"></i></div></article>';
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
}
function choose(a){book.choice=a;save();render()}
document.querySelectorAll("[data-choice]").forEach(b=>b.onclick=()=>choose(Number(b.dataset.choice)));
function switchTo(i){
  book.order=i;book.choice=0;save();render();if($("modal").open)$("modal").close()
}
function reset(){book.runs[book.order]=[];book.choice=0;save();render()}
$("advance").onclick=()=>{
  const s=state();
  if(s.status==="won"){
    if(book.order===orders.length-1)catalog();
    else switchTo(book.order+1);
    return;
  }
  if(s.status!=="playing"){reset();return}
  path().push(book.choice);
  if(state().status==="won")book.wins[book.order]=true;
  book.choice=0;save();render();
};
$("undo").onclick=()=>{if(path().length){book.choice=path().pop();save();render()}};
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
function catalog(){
  modal("工单册",'<p class="tip">已完成 '+book.wins.filter(Boolean).length+' / '+orders.length+' 窑。每张工单单独保留进度。</p>'+orders.map((l,i)=>'<button class="outline orderrow" data-order="'+i+'"><span>'+pad(i+1)+'　'+l.name+'</span><small>'+(book.wins[i]?"已出窑":book.runs[i].length?"已记录 "+book.runs[i].length+" 拍":l.wind.length+" 拍")+'</small></button>').join(""));
  document.querySelectorAll("[data-order]").forEach(b=>b.onclick=()=>switchTo(Number(b.dataset.order)));
}
$("catalog").onclick=catalog;
function showFrame(){
  const l=lvl(),s=Kiln.replay(l,path().slice(0,frame));
  const a=path()[frame-1],wind=l.wind[frame-1];
  modal("逐拍回放",'<div class="replaybox"><div class="micro">'+l.name+' / '+pad(frame)+' OF '+pad(path().length)+'</div><p>'+(frame?Kiln.labels[a]+' · 风口 '+bay[wind[0]]+' −'+wind[1]:"入窑时刻")+'</p><div class="framevals">'+titles.map((_,i)=>bay[i]+'　热量 '+s.t[i]+'　应力 '+s.s[i]+' / '+l.cap[i]).join("<br>")+'</div><p>隔板余量 '+s.left+(s.status!=="playing"?" · "+endText[s.status]:"")+'</p></div><div class="secondary"><button class="outline" id="prev">← 上一拍</button><button class="outline" id="next">下一拍 →</button></div>');
  $("prev").disabled=!frame;$("next").disabled=frame===path().length;
  $("prev").onclick=()=>{frame--;showFrame();($("prev").disabled?$("next"):$("prev")).focus()};
  $("next").onclick=()=>{frame++;showFrame();($("next").disabled?$("prev"):$("next")).focus()};
}
$("review").onclick=()=>{frame=0;showFrame()};
render();
