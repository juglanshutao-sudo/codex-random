"use strict";
const g=Oven, $=id=>document.getElementById(id);
const TAB_SHIFT = "oven-tide.selected-shift";
let id = 0, paths = g.shifts.map(() => []), s = g.start(), notice = "";
let db = null;
let pending = 0;
let queue = Promise.resolve();

function selectShift(shift) {
  id = shift;
  try { sessionStorage.setItem(TAB_SHIFT, String(shift)); } catch {}
}

// Keep UI operations issued by one tab in order. Other tabs have separate queues.
function enqueue(operation) {
  pending++;
  document.body.setAttribute("aria-busy", "true");
  queue = queue.then(operation).catch(() => {
    notice = "无法完成存档操作，本次操作未执行。请重试或刷新后查看。";
    render();
  }).finally(() => {
    if (--pending === 0) document.body.removeAttribute("aria-busy");
  });
}

async function restore() {
  let record;
  try {
    db = await OvenProgress.open();
    record = (await OvenProgress.read(db)).record;
  } catch {
    if (db) db.close();
    db = null;
    try { record = OvenProgress.readLegacy(); } catch { /* Keep the damaged source intact. */ }
    notice = "无法打开可靠的存档，本页只在内存中游玩。可导出班记。";
  }
  if (record) { paths = record.paths; id = record.id; }
  try {
    const selected = sessionStorage.getItem(TAB_SHIFT);
    if (g.shifts.some((_, shift) => String(shift) === selected)) id = Number(selected);
  } catch { /* Tab preferences are optional. */ }
  selectShift(id);
  render();
  document.body.inert = false;
}

function changeProgress(shift, expected, actions, takeOver = false) {
  const change = {shift, expected, actions};
  enqueue(async () => {
    $("saveNote").textContent = "正在保存本班进度…";
    const result = db ? await OvenProgress.write(db, change)
                      : OvenProgress.edit({v: 1, id, paths}, change);
    paths = result.record.paths;
    if (!result.changed) {
      notice = "「" + g.shifts[shift].name + "」已变更。已读回最新班记，本次操作未执行。";
    } else if (db) {
      notice = result.mirrorFailed ? "本班已保存。浏览器未能更新旧版兼容副本。" : "";
    }
    if (result.changed && takeOver) selectShift(shift);
    render();
    if (result.changed && takeOver) window.scrollTo(0,0);
    else if (result.changed && id === shift && g.ended(s)) $("result").scrollIntoView({block:"nearest"});
  });
}
function clock(t,shift=id){const mins=g.shifts[shift].start+t*5;return [Math.floor(mins/60),mins%60].map(n=>String(n).padStart(2,"0")).join(":");}
function dish(i,shift=id){return g.recipes[g.shifts[shift].orders[i][0]];}
function actionName(a,shift=id){return a==="wait"?"等待一轮":a.startsWith("heat:")?"调至 "+a.slice(5)+"°":dish(Number(a.slice(5)),shift).name+"入炉";}
function turnLine(prev,next,action){
  const shift=next.id, events=[];
  next.jobs.forEach((job,i)=>{
    if(job.state===prev.jobs[i].state) return;
    const name=dish(i,shift).name;
    if(job.state==="sold") events.push(name+"出炉交付");
    if(job.state==="lost"){
      const missedWindow=prev.jobs[i].state==="rack" && next.t>g.shifts[shift].orders[i][2];
      events.push(name+(missedWindow?"错过入炉窗口":"收班前未完成"));
    }
  });
  const actionTime=clock(prev.t,shift)+" "+actionName(action,shift);
  return actionTime+(events.length?" → "+clock(next.t,shift)+" "+events.join("、"):"");
}
function history(){
  let prev=g.start(id);
  return paths[id].map(action=>{
    const next=g.step(prev,action), line=turnLine(prev,next,action);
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
  const paused=job.state==="oven" && Math.abs(s.heat-r.heat)>10;
  const state=paused?"停烤 · 余 "+job.left+" 轮<small>恢复 "+(r.heat-10)+"–"+(r.heat+10)+"°</small>":why || "送入炉";
  const label=why?'<span class="state '+("job-"+job.state+(paused?" paused":""))+'">'+state+'</span>':'<button data-action="load:'+i+'" aria-label="'+r.name+'送入炉">送入炉 ↗</button>';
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
function switchTo(shift) {
  enqueue(async () => {
    if (db) paths = (await OvenProgress.read(db)).record.paths;
    selectShift(shift);
    render();
    window.scrollTo(0,0);
  });
}
function confirmReset(){
  const shift = id, expected = paths[shift];
  modal("重新开炉？","<p>这会清空本班的动作记录，回到开班时刻。其他班次的进度会保留。</p>",[["继续本班"],["重开",()=>changeProgress(shift, expected, [])]]);
}
document.addEventListener("click",e=>{
  const el=e.target.closest("button[data-action]");
  if(!el || el.disabled || !g.legal(s).includes(el.dataset.action)) return;
  changeProgress(id, paths[id], [...paths[id], el.dataset.action]);
});
$("shift").onchange=e=>switchTo(Number(e.target.value));
$("undo").onclick=()=>changeProgress(id, paths[id], paths[id].slice(0, -1));
$("reset").onclick=confirmReset;
$("help").onclick=()=>modal("炉班手册",'<p>把发酵好的面包在收班前全部烤好。阅读与思考时，游戏时钟停住。</p><ol><li><b>看单。</b>入炉时段含首尾时刻。超时仍在架上的面团会过发。</li><li><b>入炉。</b>实温恰好等于单上温度，且有空位，便可装入一单。一次动作推进五分钟。</li><li><b>控温。</b>选目标温度算一轮。先以本轮起始实温烘烤，再向目标升降 10°C。等待也会推进一轮。</li><li><b>出炉。</b>实温距配方 ±10°C 以内累计一轮，差距更大则暂停烘烤。烤满轮数自动交付，无需另行操作。</li></ol><p>每班独立自动保存。撤销可回到上一轮。</p>',[["回到工作台"]]);
document.body.inert = true;
enqueue(restore);

// A replay preview operates on a copy. Writing a branch is a separate confirmed action.
let archive=null, cursor=0, readRequest=0;
function setPreview(shift,actions,position){
  archive={id:shift,actions:[...actions],expected:paths[shift]};
  cursor=position;
  showFrame();
}
function showFrame(){
  const shift=archive.id, actions=archive.actions, frame=g.replay(shift,actions.slice(0,cursor));
  const sh=g.shifts[shift], current=cursor ? actions[cursor-1] : null;
  $("replayTitle").textContent=sh.name+" · 回放";
  $("seek").max=actions.length;$("seek").value=cursor;$("seek").disabled=!actions.length;
  $("position").textContent=cursor+" / "+actions.length+" 轮";
  $("replayNumbers").textContent=clock(cursor,shift)+"　实温 "+frame.heat+"° / 目标 "+frame.target+"°　交付 "+g.score(frame)+" / "+sh.orders.length;
  const baking=frame.jobs.map((j,i)=>({i,...j})).filter(j=>j.state==="oven");
  $("replayRacks").textContent=baking.length?baking.map(j=>{
    const recipe=dish(j.i,shift), paused=Math.abs(frame.heat-recipe.heat)>10;
    return String.fromCharCode(65+j.slot)+" 炉位　"+recipe.name+" · "+(paused?"停烤，":"")+"余 "+j.left+" 轮";
  }).join(" / "):"A、B 炉位空闲";
  let note="开班";
  if(current){
    const prev=g.replay(shift,actions.slice(0,cursor-1));
    note=turnLine(prev,frame,current);
  }
  $("playNote").textContent=note;
  $("backStep").disabled=cursor===0;$("nextStep").disabled=cursor===actions.length;
}
$("records").onclick=()=>{
  readRequest++;
  $("importReplay").value="";$("fileFeedback").textContent="";
  setPreview(id,paths[id],paths[id].length);
  $("archive").showModal();
};
$("archive").onclose=()=>{readRequest++;};
$("closeArchive").onclick=()=>$("archive").close();
$("seek").oninput=e=>{cursor=Number(e.target.value);showFrame();};
$("backStep").onclick=()=>{if(cursor){cursor--;showFrame();}};
$("nextStep").onclick=()=>{if(cursor<archive.actions.length){cursor++;showFrame();}};
$("exportReplay").onclick=()=>{
  const recording={format:"oven-tide",version:1,id,actions:[...paths[id]]};
  const file=new Blob([JSON.stringify(recording,null,2)+"\n"],{type:"application/json"});
  const link=document.createElement("a"),url=URL.createObjectURL(file);
  link.href=url;link.download="oven-tide-shift-"+(id+1)+"-turn-"+paths[id].length+".json";
  document.body.append(link);link.click();link.remove();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
  $("fileFeedback").textContent="已导出 "+g.shifts[id].name+"，共 "+paths[id].length+" 轮。";
};
$("importReplay").onchange=async e=>{
  const file=e.target.files[0], request=++readRequest;
  if(!file) return;
  try{
    if(file.size>16384) throw Error("文件超过 16 KiB");
    const record=JSON.parse(await file.text());
    if(request!==readRequest) return;
    g.validateRecording(record);
    setPreview(record.id,record.actions,0);
    $("fileFeedback").textContent="已打开 "+file.name+"。拖动刻度或逐轮查看。";
  }catch(err){
    if(request===readRequest) $("fileFeedback").textContent="无法打开："+(err instanceof SyntaxError?"JSON 语法有误":err.message)+"。";
  }finally{if(request===readRequest) e.target.value="";}
};
$("branch").onclick=()=>{
  const shift=archive.id, expected=archive.expected, actions=archive.actions.slice(0,cursor);
  $("archive").close();
  modal("从第 "+cursor+" 轮接班？","<p>「"+g.shifts[shift].name+"」的当前进度将替换为这一轮的局面。其他班次可照常继续。</p>",[
    ["返回回放",()=>$("archive").showModal()],
    ["确认接班",()=>changeProgress(shift, expected, actions, true)]
  ]);
};
