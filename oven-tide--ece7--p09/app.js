"use strict";
const g=Oven, $=id=>document.getElementById(id);
const SAVE="oven-tide.records.v1";
let id=0, paths=g.shifts.map(()=>[]), s=g.start(), notice="";
try {
  const raw=localStorage.getItem(SAVE);
  if(raw){
    const data=JSON.parse(raw);
    if(data.v!==1 || !Number.isInteger(data.id) || !g.shifts[data.id] || !Array.isArray(data.paths) || data.paths.length!==g.shifts.length) throw Error();
    data.paths.forEach((path,i)=>g.replay(i,path));
    id=data.id; paths=data.paths;
  }
}catch{notice="浏览器记录无法读取，本次从早班开始。";}
function save(){
  try{localStorage.setItem(SAVE,JSON.stringify({v:1,id,paths}));}
  catch{notice="当前浏览器无法保存进度，可在本页继续游戏。";}
}
function clock(t){const mins=g.shifts[id].start+t*5;return [Math.floor(mins/60),mins%60].map(n=>String(n).padStart(2,"0")).join(":");}
function dish(i){return g.recipes[g.shifts[id].orders[i][0]];}
function actionName(a){return a==="wait"?"等待一轮":a.startsWith("heat:")?"调至 "+a.slice(5)+"°":dish(Number(a.slice(5))).name+"入炉";}
function history(){
  let prev=g.start(id);
  return paths[id].map(a=>{
    const next=g.step(prev,a), news=[];
    next.jobs.forEach((j,i)=>{
      if(j.state==="sold" && prev.jobs[i].state!=="sold") news.push(dish(i).name+"出炉");
      if(j.state==="lost" && prev.jobs[i].state!=="lost") news.push(dish(i).name+"错过交付");
    });
    const line=clock(prev.t)+" "+actionName(a)+(news.length?"；"+news.join("、"):"");
    prev=next;return line;
  });
}
function modal(title,body,buttons){
  $("dialogTitle").textContent=title;
  $("dialogText").innerHTML=body;
  $("dialogActions").replaceChildren();
  buttons.forEach(([name,cb])=>{
    const el=document.createElement("button");el.textContent=name;
    el.onclick=()=>{$("dialog").close();if(cb) cb();};
    $("dialogActions").append(el);
  });
  $("dialog").showModal();
}
function ticket(i){
  const sh=g.shifts[id],r=dish(i),job=s.jobs[i], [,lo,hi]=sh.orders[i],why=g.reason(s,i);
  const range=clock(lo)+"–"+clock(hi);
  const cells=Array.from({length:sh.length},(_,t)=>'<i class="'+(lo<=t && t<=hi?"window ":"")+(t===s.t?"now":"")+'"></i>').join("");
  const state=why || "送入炉";
  const label=why?'<span class="state '+("job-"+job.state)+'">'+state+'</span>':'<button data-action="load:'+i+'" aria-label="'+r.name+'送入炉">送入炉 ↗</button>';
  return '<article class="ticket">'+Draw.breadIcon(r.kind)+'<div><h3>'+r.name+'</h3><p>'+r.heat+'° · 烘 '+r.turns+' 轮</p><p>入炉 '+range+'</p><span class="strip" aria-hidden="true">'+cells+'</span></div>'+label+'</article>';
}
function render(){
  const a=document.activeElement?.dataset.action;
  s=g.replay(id,paths[id]);
  const sh=g.shifts[id], done=g.ended(s), count=g.score(s);
  $("shift").value=id;
  $("folio").textContent="SHIFT 0"+(id+1)+" / 03";
  $("title").textContent=sh.name;
  $("goal").textContent="在 "+clock(sh.length)+" 前交付 "+s.jobs.length+" 单面包。每步 5 分钟。";
  $("time").textContent=clock(s.t);
  $("remaining").textContent=done?"已收班":"余 "+(sh.length-s.t)+" 轮";
  $("temp").textContent=s.heat;
  const active=s.jobs.map((j,i)=>({i,...j})).filter(j=>j.state==="oven");
  $("load").textContent=active.length+" / 2";
  $("drawing").innerHTML=Draw.oven(s);
  $("racks").innerHTML=[0,1].map(n=>{const job=active.find(j=>j.slot===n);return '<span class="rack"><i>'+String.fromCharCode(65+n)+'</i>'+(!job?"空炉位":dish(job.i).name+" · 余 "+job.left+" 轮")+'</span>';}).join("");
  $("thermostat").innerHTML=g.settings.map(h=>'<button aria-label="设为 '+h+' 度" data-action="heat:'+h+'" aria-pressed="'+(s.target===h)+'" '+(done || s.target===h?"disabled":"")+'>'+h+'°</button>').join("");
  $("wait").disabled=done;
  $("drift").textContent=done?"本班结束":s.heat===s.target?"每轮最多升降 10°C":"下轮实温 "+(s.heat+Math.sign(s.target-s.heat)*10)+"° → 目标 "+s.target+"°";
  $("count").textContent="已交付 "+count+" / "+s.jobs.length;
  $("tickets").innerHTML=s.jobs.map((_,i)=>ticket(i)).join("");
  $("undo").disabled=!paths[id].length;
  $("reset").disabled=!paths[id].length;
  $("log").textContent=history().at(-1) || "发酵单标出可入炉时段。先选一单送入炉。";
  $("saveNote").textContent=notice;
  $("result").hidden=!done;
  if(done){
    const win=count===s.jobs.length;
    $("result").className=win?"":"fail";
    $("result").innerHTML='<h2>'+(win?"全单交付":"收班 · 未达标")+'</h2><p>'+clock(s.t)+' 收班，交付 '+count+' / '+s.jobs.length+' 单，耗时 '+s.t*5+' 分钟。</p><button id="seeLog">回看班记</button><button id="again">重玩此班</button>'+(win && id<2?'<button id="next">下一班 →</button>':'');
    $("seeLog").onclick=()=>modal("逐轮班记",'<ol class="history">'+history().map(l=>'<li>'+l+'</li>').join("")+'</ol>',[["返回"]]);
    $("again").onclick=confirmReset;
    if($("next")) $("next").onclick=()=>switchTo(id+1);
  }
  if(a){const restored=document.querySelector('[data-action="'+a+'"]:enabled');(restored || (done?$("seeLog"):$("wait"))).focus({preventScroll:true});}
}
function switchTo(n){id=n;save();render();window.scrollTo(0,0);}
function confirmReset(){
  modal("重新开炉？","<p>这会清空本班的动作记录，回到开班时刻。其他班次的进度会保留。</p>",[["继续本班"],["重开",()=>{paths[id]=[];save();render();window.scrollTo(0,0);}]]);
}
document.addEventListener("click",e=>{
  const el=e.target.closest("button[data-action]");
  if(!el || el.disabled || !g.legal(s).includes(el.dataset.action)) return;
  paths[id].push(el.dataset.action);save();render();
  if(g.ended(s)) $("result").scrollIntoView({block:"nearest"});
});
$("shift").onchange=e=>switchTo(Number(e.target.value));
$("undo").onclick=()=>{paths[id].pop();save();render();};
$("reset").onclick=confirmReset;
$("help").onclick=()=>modal("炉班手册",'<p>把发酵好的面包在收班前全部烤好。阅读与思考时，游戏时钟停住。</p><ol><li><b>看单。</b>入炉时段含首尾时刻。超时仍在架上的面团会过发。</li><li><b>入炉。</b>实温恰好等于单上温度，且有空位，便可装入一单。一次动作推进五分钟。</li><li><b>控温。</b>选目标温度算一轮。先以本轮起始实温烘烤，再向目标升降 10°C。等待也会推进一轮。</li><li><b>出炉。</b>实温距配方 ±10°C 以内累计一轮，差距更大则暂停烘烤。烤满轮数自动交付，无需另行操作。</li></ol><p>每班独立自动保存。撤销可回到上一轮。</p>',[["回到工作台"]]);
render();
