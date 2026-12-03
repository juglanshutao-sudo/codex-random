"use strict";
const $ = id => document.getElementById(id);
const presets = {
  coincidence:{A:[[3,-1,2],[2,2,0],[4,0,-1]],B:[[3,2,-1],[3,2,-1],[3,2,-1]],rowOffsets:[0,1,0],colOffsets:[0,0,0]},
  iris:{A:[[51,35,14,2],[49,30,14,2],[47,32,13,2]],B:[[1,0],[0,1],[-1,0],[0,-1]],rowOffsets:[0,1,0],colOffsets:[0,0]},
};
presets.clean = {...presets.coincidence,rowOffsets:[0,0,0]};
const names = {matched:"同 k",cross:"异 k 乘积",single:"单侧空泡",idle:"双空泡",shifted:"同 k 错时",gap:"应有项缺席"};
let run, t, pos, timer, previousRepair;
function status(message="",error=false) {
  $("status").textContent=message;
  $("status").dataset.error=error;
}
function stop() {clearInterval(timer);timer=null;$("play").textContent="播放";}
function go(tick,where=pos) {stop();t=tick;pos=where;render();}
function accept(data,preset="custom",view=null) {
  const next = SkewScope.simulate(data);
  if (view && (!Number.isInteger(view.t) || view.t<next.start || view.t>next.end ||
      !Number.isInteger(view.i) || view.i<0 || view.i>=next.config.A.length ||
      !Number.isInteger(view.j) || view.j<0 || view.j>=next.config.B[0].length)) {
    throw Error("复现位置超出本次阵列或时钟范围");
  }
  const loc = view ?? next.firstCross ?? next.firstDeviation ?? {i:0,j:0,t:next.start};
  stop();run=next;t=loc.t;pos=[loc.i,loc.j];
  previousRepair=null;$("undo").hidden=true;
  $("preset").value=preset;
  $("input").value=JSON.stringify(run.config,null,2);
  $("scrub").min=run.start;$("scrub").max=run.end;
  const oldLane=$("lane").value;
  $("lane").replaceChildren();
  for (const [key,delays] of [["A",run.config.rowOffsets],["B",run.config.colOffsets]]) {
    delays.forEach((d,i)=> $("lane").add(new Option(key+(key==="A"?" 行 ":" 列 ")+i+" ("+(d>0?"+":"")+d+")",key+i)));
  }
  if ([...$("lane").options].some(o=>o.value===oldLane)) $("lane").value=oldLane;
  laneValue();drawAlignment();drawResults();render();status();
}
function laneValue() {
  const lane=$("lane").value;
  $("offset").value=(lane[0]==="A"?run.config.rowOffsets:run.config.colOffsets)[Number(lane.slice(1))];
}
function signed(d) {return d>0?"+"+d:String(d);}
function drawAlignment() {
  const plan=Alignment.inspect(run.config);
  const common=signed(plan.target)+" 拍";
  $("minimal").disabled=!plan.edits.length;
  if(plan.mode==="relative"){
    $("alignTitle").textContent="相对错拍 · "+plan.relativeCells+" 个单元配对受损";
    const edits=plan.edits.map(l=>l.name+"："+signed(l.value)+" → "+signed(plan.target));
    $("alignDetail").textContent="保留最多现有通道，统一至 "+common+"。仅改 "+edits.join("、")+"。";
  }else{
    $("alignTitle").textContent=plan.mode==="common"?"共同偏移 "+common:"理想入阵时序";
    $("alignDetail").textContent="全部同 k 配对完整，无需更改通道。";
  }
}
$("minimal").onclick=()=>{
  const previous={config:run.config,view:{t,i:pos[0],j:pos[1]}};
  const plan=Alignment.inspect(run.config);
  accept(Alignment.repair(run.config));
  previousRepair=previous;$("undo").hidden=false;
  status("重跑完成，修改 "+plan.edits.length+" 个通道；配对完整。");
};
$("undo").onclick=()=>{
  if(previousRepair)accept(previousRepair.config,"custom",previousRepair.view);
  status("已恢复改动前的输入、单元和时钟拍。");
};
function drawResults() {
  for (const id of ["actual","expected"]) {
    const matrix=document.createElement("div");matrix.className="matrix";
    matrix.style.setProperty("--cols",run.config.B[0].length);
    run[id].forEach((row,i)=>row.forEach((v,j)=>{
      const span=document.createElement("span");
      span.className="num"+(id==="actual"?(run.masked[i][j]?" mask":v!==run.expected[i][j]?" diff":""):"");
      span.textContent=v;span.title="C["+i+","+j+"]";matrix.append(span);
    }));
    $(id).replaceChildren(matrix);
  }
  const diff=run.actual.flat().filter((v,k)=>v!==run.expected.flat()[k]).length;
  const masked=run.masked.flat().filter(Boolean).length;
  $("verdict").textContent=diff+" 个数值偏差 · "+masked+" 个单元标签出错但数值偶合";
}
function drawGrid(cells) {
  const grid=$("grid"),n=run.config.B[0].length;
  const wasCell=grid.contains(document.activeElement);
  grid.replaceChildren();grid.style.gridTemplateColumns="26px repeat("+n+", minmax(58px, 1fr))";
  const port=(text,cls)=>{const el=document.createElement("span");el.className="port "+cls;el.textContent=text;grid.append(el);};
  port("","");for(let j=0;j<n;j++)port("B"+j+" ↓","");
  cells.forEach((row,i)=>{
    port("A"+i+" →","left");
    row.forEach((c,j)=>{
      const el=document.createElement("button"),selected=i===pos[0] && j===pos[1];
      el.type="button";el.className="cell "+c.kind;el.dataset.pos=i+","+j;
      el.setAttribute("aria-pressed",String(selected));
      el.setAttribute("aria-label","PE "+i+","+j+"，"+names[c.kind]+"，累加值 "+c.acc);
      const tags=[c.a,c.b].map(x=>x?"k"+x.k:"∅");
      for (const [cls,text] of [["addr","PE "+i+"·"+j],["tags",tags.join(" / ")],["sum","Σ "+c.acc]]) {
        const span=document.createElement("span");span.className=cls;span.textContent=text;el.append(span);
      }
      el.onclick=()=>go(t,[i,j]);grid.append(el);
      if (selected && wasCell) el.focus({preventScroll:true});
    });
  });
}
function render() {
  const [i,j]=pos, cells=run.frames[t-run.start].cells,c=cells[i][j];
  drawGrid(cells);
  $("time").textContent=String(t).padStart(2,"0");$("range").textContent=t+" / "+run.end;
  $("scrub").value=t;$("prev").disabled=t===run.start;$("next").disabled=t===run.end;
  $("pe").textContent="PE ["+i+", "+j+"]";$("state").textContent=names[c.kind];$("state").dataset.kind=c.kind;
  $("tokens").replaceChildren();
  for (const [key,token] of [["A",c.a],["B",c.b]]) {
    const entry=document.createElement("div");entry.className="laneTag";
    const label=document.createElement("span"),val=document.createElement("b");
    label.textContent=token?key+"["+(key==="A"?token.i+", "+token.k:token.k+", "+token.j)+"]":key+" [ ∅ ]";
    val.textContent=token?"k"+token.k+" · "+token.value:"空泡";entry.append(label,val);$("tokens").append(entry);
  }
  $("equation").textContent=c.product===null?c.before+" → "+c.acc:
    c.before+" + ("+c.a.value+" × "+c.b.value+") = "+c.acc;
  const desc={matched:"两个操作数属于同一个内积项。",cross:"本拍将两个不同内积项相乘，乘积仍写入累加器。",
    single:"只有一路令牌到达，本拍不乘加。",idle:"当前没有输入，累加器保持。",
    shifted:"两个令牌的 k 相同，但到达时间偏离理想时序。",gap:"理想时序要求乘加，但两路输入均为空泡。"};
  $("diagnosis").textContent=(c.expectedK===null?"理想状态为空泡。":"理想标签 k = "+c.expectedK+"。")+desc[c.kind];
  const absent=run.missing[i][j];
  $("missing").textContent="PE ["+i+", "+j+"] 全程缺失的同 k 项："+(absent.length?absent.join("、"):"无");
  $("jump").disabled=!run.firstDeviation;$("cross").disabled=!run.firstCross;
}
$("prev").onclick=()=>go(t-1);$("next").onclick=()=>go(t+1);
$("scrub").oninput=()=>go(Number($("scrub").value));
$("play").onclick=()=>{
  if(timer){stop();return;}
  if(t===run.end)t=run.start;
  render();$("play").textContent="暂停";
  timer=setInterval(()=>{if(t<run.end)t++;render();if(t===run.end)stop();},650);
};
for(const [id,key] of [["jump","firstDeviation"],["cross","firstCross"]]){
  $(id).onclick=()=>{const p=run[key];if(p)go(p.t,[p.i,p.j]);};
}
$("preset").onchange=()=>accept(presets[$("preset").value],$("preset").value);
$("lane").onchange=laneValue;
$("applyOffset").onclick=()=>{
  try{
    const d=$("offset").valueAsNumber;
    if(!Number.isInteger(d)||Math.abs(d)>4)throw Error("偏移必须是 −4 至 4 的整数");
    const config=structuredClone(run.config), lane=$("lane").value;
    (lane[0]==="A"?config.rowOffsets:config.colOffsets)[Number(lane.slice(1))]=d;
    accept(config);status("已应用 "+lane+" 的注入偏移。");
  }catch(error){status(error.message,true);}
};
$("repair").onclick=()=>{const config=structuredClone(run.config);config.rowOffsets.fill(0);config.colOffsets.fill(0);accept(config);status("已恢复理想入阵时序。");};
$("apply").onclick=()=>{try{accept(JSON.parse($("input").value));status("已运行输入。");}catch(error){status(error.message,true);}};
function download(text,type,filename) {
  const url=URL.createObjectURL(new Blob([text],{type}));
  const link=document.createElement("a");link.href=url;link.download=filename;link.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}
$("vcd").onclick=()=>download(waveform(run,...pos),"text/plain","pe-"+pos.join("-")+".vcd");
$("export").onclick=()=>{
  const saved={format:"skew-scope/1",config:run.config,view:{t,i:pos[0],j:pos[1]}};
  download(JSON.stringify(saved,null,2),"application/json","skew-scope-replay.json");
};
$("file").onchange=async()=>{
  try{
    const file=$("file").files[0];if(!file)return;
    if(file.size>65536)throw Error("文件超过 64 KiB");
    const data=JSON.parse(await file.text());
    if(data && "format" in data){
      if(data.format!=="skew-scope/1" || !data.view)throw Error("无法识别复现文件版本或视图");
      accept(data.config,"custom",data.view);
    }else{accept(data);}
    status("已载入文件。");
  }catch(error){status(error.message,true);alert("载入失败："+error.message);}finally{$("file").value="";}
};
accept(presets.coincidence,"coincidence");
