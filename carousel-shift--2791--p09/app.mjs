import {step,shortest,replay,status,pack,unpack,gateAt,LABEL} from "./engine.mjs";
import {draw,number,letter,station} from "./board.mjs";

import {records} from "./records.mjs";

const $=id=>document.getElementById(id);
const response=await fetch(new URL("./levels.json",import.meta.url));
if(!response.ok) throw new Error("班次工单读取失败");
const levels=await response.json();
let storage;
try{storage=window.localStorage;}catch{}
const ledger=records(levels,storage);
const best=ledger.best;
let {index,route}=ledger.initial;
window.addEventListener("storage",event=>{
  if(ledger.receive(event.key,event.newValue))render();
});
const level=()=>levels[index], current=()=>replay(level(),route);
const minimum=levels.map(l=>shortest(l).length);
const posLabel=p=>p<0?"已签收":(p<6?"外环 ":"内环 ")+station(p%6);
const tell=s=>{$("notice").textContent=s;};
function save(){ledger.save(level(),route);}
function transferReason(l,state){
  const gate=gateAt(l,state.tick);
  if(gate===null)return "本拍闭桥";
  if(state.positions.includes(gate+6))return "内环桥位已占用";
  if(!state.positions.includes(gate))return station(gate)+" 号桥外环没有行李";
  return "";
}
function render(){
  const l=level(), state=current(), outcome=status(l,state), won=outcome==="won";
  $("chapter").innerHTML=levels.map((v,i)=>`<option value="${i}">${v.id} · ${v.title}${best[v.id]?" ✓":""}</option>`).join("");
  $("chapter").value=String(index);
  $("serial").textContent=l.id+" / "+number(levels.length);
  $("levelname").textContent=l.title;$("lesson").textContent=l.lesson;
  $("clock").textContent=outcome==="playing"?"第 "+number(state.tick+1)+" 拍":(won?(index===levels.length-1?"末班完成":"本班已签收"):"行李逾期")+" · "+state.tick+" 拍";
  $("board").innerHTML=draw(l,state);
  $("manifest").innerHTML=l.bags.map((bag,i)=>`<div class="manifest"><b>${letter(i)}</b><span>${posLabel(state.positions[i])} → 出口 ${station(bag.exit)}</span><em>${state.positions[i]<0?"已到达":"限 "+bag.due+" 拍"}</em></div>`).join("");
  $("scheduleStrip").hidden=outcome!=="playing";
  $("schedule").innerHTML=Array.from({length:4},(_,i)=>{
    const g=gateAt(l,state.tick+i);
    return `<span>${g===null?"闭桥":station(g)+" 桥"}</span>`;
  }).join("");
  $("undo").disabled=route.length===0;
  $("hint").disabled=outcome!=="playing";
  const reason=transferReason(l,state);
  document.querySelectorAll("[data-op]").forEach(button=>{
    button.disabled=outcome!=="playing" || (button.dataset.op==="T" && Boolean(reason));
  });
  $("transferState").textContent=outcome!=="playing"?"":reason||"桥位已对齐，可移交";
  $("bestRow").hidden=!best[l.id];
  $("bestScore").textContent=best[l.id]?"本班最佳 "+best[l.id].length+" 拍":"";
  $("history").textContent=route.length?[...route].map((op,i)=>number(i+1)+" "+LABEL[op]).join("　·　"):"尚未操作";
  $("result").hidden=outcome==="playing";
  if(outcome!=="playing"){
    const finished=won&&index===levels.length-1;
    $("endtag").textContent=won?"DELIVERY RECEIPT":"DEADLINE MISSED";
    $("endtitle").textContent=finished?"末班交运完成":won?"本班行李已签收":"行李逾期";
    $("enddetail").textContent=won?`实际 ${route.length} 拍 · 最短 ${minimum[index]} 拍 · 已签收 ${Object.keys(best).length}/${levels.length} 班。`:
      l.bags.map((b,i)=>state.positions[i]>=0&&b.due<=state.tick?letter(i):null).filter(Boolean).join("、")+" 未及时到达。可撤销最后一拍，或重新调度。";
    $("next").textContent=won?(finished?"回到首班":"下一班 →"):"重试本班";
  }
  $("saved").textContent=ledger.available?"本机记录 · 已签收 "+Object.keys(best).length+"/6":"临时会话 · 可复制重放码";
}
function switchLevel(n){index=n;route="";tell("");save();render();}
function act(op){
  const l=level(), before=current(), next=step(l,before,op);
  if(!next){
    if(status(l,before)!=="playing")return;
    tell(transferReason(l,before)+"，本拍未消耗。");
    return;
  }
  route+=op;
  const arrived=next.positions.flatMap((p,i)=>p<0&&before.positions[i]>=0?[letter(i)]:[]);
  tell(arrived.length?"已签收 "+arrived.join("、")+"。":"已执行「"+LABEL[op]+"」。");
  if(status(l,next)==="won")ledger.add(l,route);
  save();render();
}
document.querySelectorAll("[data-op]").forEach(b=>b.onclick=()=>act(b.dataset.op));
$("chapter").onchange=e=>switchLevel(Number(e.target.value));
$("undo").onclick=()=>{route=route.slice(0,-1);tell("已撤销上一拍。");save();render();};
$("reset").onclick=()=>switchLevel(index);
$("next").onclick=()=>switchLevel(status(level(),current())==="won"?(index+1)%levels.length:index);
$("hint").onclick=()=>{
  const path=shortest(level(),current());
  tell(path===null?"当前路线已赶不上期限。撤销或重开可以重新安排。":`从这里最少还需 ${path.length} 拍。下一步可「${LABEL[path[0]]}」。`);
};
document.addEventListener("keydown",e=>{
  if(e.ctrlKey||e.altKey||e.metaKey||e.repeat||$("dialog").open||["INPUT","SELECT","TEXTAREA"].includes(e.target.tagName))return;
  const op={"1":"O","2":"I","3":"T","4":"W"}[e.key];
  if(op){e.preventDefault();act(op);}
});
function show(title,body){
  $("dialogtitle").textContent=title;$("dialogbody").innerHTML=body;
  $("dialog").showModal();
}
$("close").onclick=()=>$("dialog").close();
$("guide").onclick=()=>show("操作手册",`<ol><li>六个槽位顺时针编号 01–06。「转外环」将外环整圈顺时针挪一格；「转内环」将内环整圈逆时针挪一格。按钮上的箭头表示方向。</li><li>在黄桥上按「移交」，可把桥位上的一件行李从外环送至空着的内环槽。移交失败不消耗拍数。</li><li>成功操作或等一拍后，桥位预告前进一格。每件行李到达清单指定的内环出口就自动签收；期限最后一拍送达也有效。</li><li>数字键 1、2、3、4 顺序对应四个动作。可反复撤销、求下一步提示或逐拍回看。各班可自由重玩。</li></ol>`);
function openReplay(bestFirst=false){
  show("逐拍重放",`<p>复制本局记录，或粘贴同版本的重放码。回看不会更改当前调度。</p><p id="replayScore"></p><div class="replayform"><label for="code">重放码</label><input id="code" maxlength="120" spellcheck="false"><button id="loadcode">载入重放</button></div><p id="replayerror" role="alert" class="replaymsg"></p><div id="viewer"></div>`);
  $("code").value=pack(level(),bestFirst?best[level().id]:route);
  const score=best[level().id];
  if(bestFirst && score){
    const gap=score.length-minimum[index];
    $("replayScore").textContent="本班最佳 "+score.length+" 拍 · 理论最短 "+minimum[index]+" 拍 · "+(gap?"多 "+gap+" 拍":"与最短相同");
  }
  const load=()=>{
    let parsed;
    try{parsed=unpack(levels,$("code").value);}catch(err){$("replayerror").textContent=err.message;$("viewer").replaceChildren();return;}
    $("replayerror").textContent="";
    const l=levels[parsed.index];let cursor=0;
    const frame=()=>{
      const st=replay(l,parsed.route.slice(0,cursor));
      const stateName={playing:"调度中",won:"全部签收",lost:"期限已到"}[status(l,st)];
      $("viewer").innerHTML=`<div class="viewer"><b>${l.id} · ${l.title}</b><p id="frame">第 ${cursor} / ${parsed.route.length} 拍 · ${cursor?LABEL[parsed.route[cursor-1]]:"初始位置"} · ${stateName}</p><p>${st.positions.map((p,i)=>letter(i)+" "+posLabel(p)).join("　")}</p><svg viewBox="0 0 560 370" role="img" aria-labelledby="replayTitle replayDesc" style="width:100%;max-height:220px;background:#1e3832">${draw(l,st,"replay")}</svg><div class="tools"><button id="prevframe" ${cursor===0?"disabled":""}>上一拍</button><button id="nextframe" ${cursor===parsed.route.length?"disabled":""}>下一拍</button></div></div>`;
      for(const [id,delta] of [["prevframe",-1],["nextframe",1]])$(id).onclick=()=>{cursor+=delta;frame();const restored=$(id);(restored.disabled?$(delta>0?"prevframe":"nextframe"):restored).focus();};
    };frame();
  };
  $("loadcode").onclick=()=>{$("replayScore").textContent="";load();};load();
}
$("replays").onclick=()=>openReplay();
$("bestReplay").onclick=()=>openReplay(true);
const narrow=matchMedia("(max-width:620px)");
function fitBoard(){$("board").setAttribute("viewBox",narrow.matches?"92 0 376 370":"0 0 560 370");}
narrow.addEventListener("change",fitBoard);fitBoard();
render();
