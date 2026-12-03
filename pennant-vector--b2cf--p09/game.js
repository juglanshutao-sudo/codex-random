"use strict";
const $=id=>document.getElementById(id), E=Rally, T=COURSES;
const standard=[6,6,14], storageKey="pennant-rally/1", blank=()=>({course:T[0].id,runs:{},best:{}});
let book=blank(), message="", savedOK=true;
const record=(t,actions)=>({format:"pennant/1",course:t.id,actions});
function checked(actions,t){return E.replay(T,record(t,actions)).frames;}
try{
  const raw=localStorage.getItem(storageKey);
  if(raw){
    const doc=JSON.parse(raw);
    if(!doc||typeof doc!=="object") throw Error();
    if(T.some(t=>t.id===doc.course)) book.course=doc.course;
    for(const t of T){
      for(const slot of ["runs","best"]){
        if(doc[slot]?.[t.id]===undefined) continue;
        try{
          const seq=doc[slot][t.id], f=checked(seq,t);
          if(slot==="best" && f.at(-1).state.status!=="finished") throw Error();
          book[slot][t.id]=seq;
        }catch{message="此赛段有损坏的记录，已跳过。";}
      }
    }
  }
}catch{message="无法读取本机存档，可继续比赛或读入记录。";}
let track=T.find(t=>t.id===book.course), actions=book.runs[track.id]||[], frames=checked(actions,track);
let imported=false;
let selected=[1,0], watching=false, idx=frames.length-1, showGhost=true, bestFrames=null;
const arrows=["↖","↑","↗","←","·","→","↙","↓","↘"], digits=[7,8,9,4,5,6,1,2,3];
const pad2=x=>String(x).padStart(2,"0"), pair=(x,y)=>"("+x+", "+y+")";
function save(){
  book.course=track.id;book.runs[track.id]=actions;
  try{localStorage.setItem(storageKey,JSON.stringify(book));savedOK=true;}catch{savedOK=false;}
}
function normalize(){
  const s=frames[idx].state;
  if((s.lock==="X"&&selected[0])||(s.lock==="Y"&&selected[1])) selected=[0,0];
}
function best(){bestFrames=book.best[track.id]?checked(book.best[track.id],track):null;}
function load(t){
  imported=false;track=t;actions=book.runs[t.id]||[];frames=checked(actions,t);idx=frames.length-1;watching=false;selected=[1,0];message="";normalize();best();save();paint();
}
function paint(){
  const s=frames[idx].state, i=T.indexOf(track),count=track.stages.length, driving=!watching&&s.status==="racing";
  const preview=driving?E.step(track,s,selected):null;
  for(const [j,b] of [...$("courses").children].entries()){
    b.classList.toggle("active",j===i);b.setAttribute("aria-current",j===i?"step":"false");
    b.querySelector("span").textContent=T[j].name+(book.best[T[j].id]?" ✓":"");
  }
  $("region").textContent="赛段 "+pad2(i+1)+" / "+track.region;
  $("title").textContent=track.name;$("mapname").textContent=track.en;$("clock").textContent=pad2(s.turn);
  $("par").textContent=pad2(standard[i]);$("pb").textContent=bestFrames?pad2(bestFrames.length-1):"—";
  $("ghost").disabled=!bestFrames;$("ghost").setAttribute("aria-pressed",!!bestFrames&&showGhost);
  $("velocity").textContent=pair(s.vx,s.vy);$("target").textContent=s.stage>=count?"完赛":(s.stage===count-1?"FIN":"G"+pad2(s.stage+1));
  $("condition").textContent=watching?"回放 "+idx+"/"+(frames.length-1):s.status==="crashed"?"撞壁 · 退赛":s.status==="finished"?(s.turn===standard[i]?"金牌 · 完赛":"完赛"):"行驶中";
  $("lock").textContent=s.lock?"本拍锁 "+s.lock+" 轴":"双轴可调";$("hint").disabled=!driving; $("compare").disabled=!driving;
  $("restore").hidden=!imported;
  for(const [n,b] of [...$("pad").children].entries()){
    const a=E.moves[n],locked=s.lock==="X"&&a[0]||s.lock==="Y"&&a[1];
    b.classList.toggle("selected",driving&&a[0]===selected[0]&&a[1]===selected[1]);
    b.setAttribute("aria-pressed",b.classList.contains("selected"));b.disabled=!driving||!!locked;
  }
  $("readout").textContent=preview?"预计"+(preview.state.status==="crashed"?"撞壁":preview.state.status==="finished"?"冲线":"落点")+" "+pair(+preview.state.x.toFixed(2),+preview.state.y.toFixed(2)):watching?"逐拍查看位置与分段计时":s.status==="crashed"?"碰线位置 "+pair(+s.x.toFixed(2),+s.y.toFixed(2)):"本场已冲线";
  $("drive").textContent=watching?(idx===frames.length-1?"返回驾驶台":"回放下一拍 →"):s.status==="finished"?(i<T.length-1?"进入下一赛段 →":"再挑战本段 →"):s.status==="crashed"?"重新发车 →":"提交第 "+pad2(s.turn+1)+" 拍 →";
  $("watch").textContent=watching?"退出回放":"回看本场";$("watch").disabled=!actions.length;
  $("restart").textContent=watching?"回放上一拍":"本段重开";$("restart").disabled=watching&&!idx;
  if(imported) $("watch").textContent="退出外部回放";
  $("message").textContent=message||track.tip;
  $("saved").textContent=(savedOK?"本机自动存档":"本机存档不可用，请导出记录")+" · 战役 "+Object.keys(book.best).length+" / "+T.length+" 已完赛";
  const crossing=(fs,stage)=>fs?.find(f=>f.gates.some(g=>g.stage===stage))?.state.turn;
  $("splits").innerHTML="";
  for(let j=1;j<=count;j++){const el=document.createElement("div");el.textContent=j===count?"终点":"旗门 "+pad2(j);
    const val=document.createElement("b");val.textContent=(crossing(frames.slice(0,idx+1),j)??"—")+" / "+(crossing(bestFrames,j)??"—");el.append(val);$("splits").append(el);}
  drawMap(track,frames,idx,showGhost?bestFrames:null,preview,selected);
}
function restart(){actions=[];frames=checked(actions,track);idx=0;selected=[1,0];watching=false;message="重新发车。";save();paint();}
function score(){
  const s=frames.at(-1).state;
  if(s.status==="finished" && (!book.best[track.id]||s.turn<book.best[track.id].length)){book.best[track.id]=actions.slice();best();return true;}
  return false;
}
function drive(){
  if(watching){if(idx<frames.length-1){idx++;}else if(imported){load(T.find(t=>t.id===book.course));return;}else{watching=false;normalize();}message="";paint();return;}
  const s=frames[idx].state;
  if(s.status==="crashed"){restart();return;}
  if(s.status==="finished"){if(T.indexOf(track)<T.length-1)load(T[T.indexOf(track)+1]);else restart();return;}
  if(actions.length>=4096){message="已到单场 4096 拍上限，请导出记录后重开。";paint();return;}
  const f=E.step(track,s,selected);actions=actions.concat([selected.slice()]);frames.push(f);idx++;const improved=score();
  message=f.state.status==="crashed"?"触及山壁，本场退赛。可回看碰线前的速度，再重新发车。":f.state.status==="finished"?"冲线！"+(improved?"已保存个人最佳影线。":"本场已计时。"):
    f.gates.length?"已通过 "+f.gates.map(g=>"G"+pad2(g.stage)).join("、")+(f.state.lock?"，下一拍锁 "+f.state.lock+" 轴。":"。"):"已落点 "+pair(f.state.x,f.state.y)+"。";
  normalize();save();paint();
}
for(const [i,t] of T.entries()){const b=document.createElement("button");b.innerHTML="<em>"+pad2(i+1)+"</em><span></span>";b.onclick=()=>load(t);$("courses").append(b);}
for(const [i,a] of E.moves.entries()){
  const b=document.createElement("button");b.textContent=arrows[i];b.title=digits[i]+" · 加速度 "+pair(...a);
  b.setAttribute("aria-label","加速度 "+a.join(","));b.onclick=()=>{selected=a;message="";paint();};$("pad").append(b);
}
$("drive").onclick=drive;$("restart").onclick=()=>{if(watching){idx=Math.max(0,idx-1);paint();}else restart();};
$("watch").onclick=()=>{if(imported){load(T.find(t=>t.id===book.course));return;}watching=!watching;idx=watching?0:frames.length-1;message="";normalize();paint();};
$("ghost").onclick=()=>{showGhost=!showGhost;paint();};
$("hint").onclick=()=>{
  const route=E.solve(track,frames[idx].state);
  message=route?"最短余程 "+route.actions.length+" 拍；本拍可选 "+arrows[E.moves.findIndex(a=>a.join()===route.actions[0].join())]+" "+pair(...route.actions[0])+"。":"当前位置已无完赛路径，可回看或重开。";paint();
};
$("compare").onclick=()=>{
  const state=frames[idx].state;
  function outcome(acceleration){
    const next=E.step(track,state,acceleration).state;
    if(next.status==="crashed") return "本拍撞壁";
    const route=E.solve(track,next);
    return route ? "最快 "+(1+route.actions.length)+" 拍冲线" : "失去完赛路径";
  }
  message="从当前位置：选择 "+pair(...selected)+"，"+outcome(selected)+"；原速滑行，"+outcome([0,0])+"。";
  paint();
};
$("restore").onclick=()=>{
  if(!imported) return;
  if((book.runs[track.id]||[]).length && !window.confirm("用这份记录替换本机该赛段的进度？个人最佳会保留。"))return;
  imported=false;watching=false;idx=frames.length-1;selected=[0,0];save();
  message="此段进度已恢复。个人最佳保持原记录。";paint();
};
$("guide").onclick=()=>$("rules").showModal();$("close").onclick=()=>$("rules").close();
$("export").onclick=()=>{const blob=new Blob([JSON.stringify(record(track,actions),null,2)],{type:"application/json"});
  const url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download=track.id+"-run.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
$("import").onclick=()=>$("file").click();
$("file").onchange=async ev=>{
  const file=ev.target.files[0];if(!file) return;
  try{if(file.size>150000) throw Error("文件过大");
    const rec=JSON.parse(await file.text()), result=E.replay(T,rec);
    track=result.t;frames=result.frames;actions=rec.actions;idx=0;watching=true;imported=true;selected=[0,0];best();message="外部回放。退出可返回自己的比赛；恢复此赛段会写入本机进度。";
  }catch(e){message="读入失败，当前赛事仍可继续。"+(e instanceof SyntaxError?"JSON 无效。":e.message);}
  ev.target.value="";paint();
};
document.addEventListener("keydown",e=>{
  if($("rules").open||e.ctrlKey||e.metaKey||e.altKey||e.repeat) return;
  const n=digits.indexOf(Number(e.key));
  if(n>=0 && !$("pad").children[n].disabled){e.preventDefault();$("pad").children[n].focus({preventScroll:true});$("pad").children[n].click();}
  if(e.key==="Enter" && (document.activeElement===document.body || $("pad").contains(document.activeElement))){e.preventDefault();drive();}
});
best();normalize();paint();
