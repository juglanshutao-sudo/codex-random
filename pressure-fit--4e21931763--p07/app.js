"use strict";
const $ = id => document.getElementById(id);
const api = globalThis.PressureFit;
let book = structuredClone(globalThis.sampleWorkspace);
let active = 0, result, study, creating = false;
const fmt=(v,n=2)=>Number(v).toLocaleString("en-US",{maximumFractionDigits:n, minimumFractionDigits:n, useGrouping:false});
const concise=v=>Number(v.toPrecision(5)).toString();
const signed=v=>(v>0?"+":"")+fmt(v);
const set=(id,t)=>{$(id).textContent=t;};
function download(name,text,type) {
  const url=URL.createObjectURL(new Blob([text],{type}));
  const link=document.createElement("a"); link.href=url; link.download=name; link.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function drawPlot(){
  const svg=$("plot"), f=result;
  const w=Math.max(255,Math.floor(svg.getBoundingClientRect().width)), h=Math.max(160,svg.clientHeight);
  const l=w<420?48:61, r=w-11, t=27, b=h-31;
  const maxP=Math.max(f.high,f.referencePa), maxQ=Math.max(f.qRef,...f.rows.map(s=>Math.max(s.q,s.pred)));
  const x=p=>l+(p/maxP)*(r-l)*.97;
  const y=q=>b-(q/maxQ)*(b-t)*.95;
  const ns="http://www.w3.org/2000/svg";
  const el=(tag,attrs,text)=>{
    const e=document.createElementNS(ns,tag);
    for(const [k,v] of Object.entries(attrs)) e.setAttribute(k,String(v));
    if(text!==undefined) e.textContent=text;
    svg.append(e); return e;
  };
  svg.replaceChildren(); svg.setAttribute("viewBox","0 0 "+w+" "+h);
  const label=(px,py,txt,anchor="start",color="#485e56")=>el("text",{x:px,y:py,"text-anchor":anchor,fill:color,"font-size":11},txt);
  const line=(a,b1,c,d,color,extra={})=>el("line",{x1:a,y1:b1,x2:c,y2:d,stroke:color,...extra});
  label(l,t-12,"包络风量 (L/s)");
  function ticks(max, goal) {
    const raw=max/goal, power=10**Math.floor(Math.log10(raw));
    if(!Number.isFinite(power) || power===0) return [0,max];
    const step=([1,2,5,10].find(s=>s*power>=raw)||10)*power;
    return Array.from({length:Math.floor(max/step)+1},(_,i)=>step*i);
  }
  for(const q of ticks(maxQ,5)) {
    const j=y(q);line(l,j,r,j,"#dae2d8");label(l-6,j+4,concise(q),"end");
  }
  for(const p of ticks(maxP,w<420?5:7)) {
    const k=x(p);line(k,t,k,b,"#e2e6dc");label(k,b+14,concise(p),"middle");
  }
  label((l+r)/2,h-1,"净压差绝对值 (Pa)","middle");
  const path=(lo,hi,dash)=>{
    const pts=[];
    for(let i=0;i<=70;i++){
      const p=lo+(hi-lo)*i/70;
      const q=Math.exp(Math.log(f.qRef)+f.n*(Math.log(p)-Math.log(f.referencePa)));
      if(Number.isFinite(q)) pts.push((i?"L":"M")+x(p).toFixed(2)+" "+y(q).toFixed(2));
    }
    el("path",{d:pts.join(" "),fill:"none",stroke:"#086655","stroke-width":2.8,"stroke-dasharray":dash||"none"});
  };
  path(f.low,f.high);
  if(f.extrapolated) path(Math.min(f.referencePa,f.referencePa<f.low?f.low:f.high),Math.max(f.referencePa,f.referencePa<f.low?f.low:f.high),"4 4");
  line(x(f.referencePa),t,x(f.referencePa),b,"#9b4e17",{"stroke-dasharray":"4 4"});
  for(const row of f.rows){
    const circle=el("circle",{cx:x(row.p),cy:y(row.q),r:4,fill:"#233f38",stroke:"#fffff7","stroke-width":1.1});
    const title=document.createElementNS(ns,"title");
    title.textContent="点 "+row.id+" · "+fmt(row.p)+" Pa · "+fmt(row.q)+" L/s"; circle.append(title);
  }
}
function showStudy(){
  const run=book.runs[active], panel=$("studyResult");
  set("flowStepLabel","风量步长 ("+run.flowUnit+")");
  const opts={minNetPa:$("minNet").valueAsNumber,pressureStepPa:$("pressureStep").valueAsNumber,flowStep:$("flowStep").valueAsNumber};
  panel.replaceChildren();
  try {
    const analysis=api.sensitivity(run,book.referencePa,opts);
    study={format:"pressure-fit-sensitivity/1",run,analysis};
    const a=analysis, summary=document.createElement("p");
    summary.textContent=a.pointIds.length+" 点 · "+concise(a.low)+"–"+concise(a.high)+" Pa · n = "+fmt(a.n,4)+" · "+(a.extrapolated?"外推":"区间内归算")+"，Q"+concise(a.referencePa)+" = "+fmt(a.qRef)+" L/s（较全场 "+signed(a.relativeToFullPct)+"%）。";
    panel.append(summary);
    const dl=document.createElement("dl");
    for(const [name,band] of [["只扰动风量",a.fixedPressureFlowBand],["逐点压力端值",a.singlePointPressureResults],["各压力情景叠加风量舍入",a.combinedScenarioResults]]){
      const dt=document.createElement("dt"),dd=document.createElement("dd");
      dt.textContent=name;dd.textContent=fmt(band[0],3)+" – "+fmt(band[1],3)+" L/s";dl.append(dt,dd);
    }
    panel.append(dl);
    const detail=document.createElement("small");
    detail.textContent="基线固定。压力每次只变动一个点至 ± 半步；每个固定压力情景中，求所有风量同时取舍入端值的精确范围。结果仅覆盖列举情景。";
    if(a.n<0.5 || a.n>1) detail.textContent+=" 子集指数超出 0.5–1。";
    if(a.pointIds.length===2) detail.textContent+=" 当前仅两点，残差无法独立检验。";
    panel.append(detail);$("saveStudy").disabled=false;
  } catch(e) {study=null;panel.textContent=e.message;$("saveStudy").disabled=true;}
}
$("studyForm").onsubmit=e=>{e.preventDefault();showStudy();};
$("studyForm").oninput=()=>{study=null;set("studyResult","参数已修改，计算后可导出。");$("saveStudy").disabled=true;};
$("saveStudy").onclick=()=>{if(study)download("sensitivity-"+(active+1)+".json",JSON.stringify(study,null,2)+"\n","application/json");};
function render(){
  const run=book.runs[active];
  result=api.fit(run,book.referencePa);
  const f=result, pressure=concise(book.referencePa);
  $("switch").replaceChildren(...book.runs.map((r,i)=>new Option(r.name,String(i),false,i===active)));
  $("reference").value=book.referencePa;
  set("qLabel","包络风量 Q"+pressure);set("achLabel",pressure+" Pa 换气次数");
  set("q",fmt(f.qRef,1));set("ach",fmt(f.ach,3));set("n",fmt(f.n,4));
  set("range",f.rows.length+" 个测点 · 实测 "+concise(f.low)+"–"+concise(f.high)+" Pa");
  set("state",f.extrapolated?"区间外推":"区间内归算");$("state").classList.toggle("warn",f.extrapolated);
  drawPlot();
  const basis=[
    ["测试边界",run.building+" · "+run.preparation],
    ["体积 / 方向",concise(run.volumeM3)+" m³ · "+(run.direction==="negative"?"负压":"正压")],
    ["基线处理",run.pressureMode==="raw"?"("+run.baselinePrePa+" + "+run.baselinePostPa+") / 2 = "+concise(f.baseline)+" Pa，逐点扣除":"压力已校正，未再次扣除；前 / 后记录 "+(run.baselinePrePa??"—")+" / "+(run.baselinePostPa??"—")+" Pa"],
    ["风量输入","Qenv · "+run.flowUnit+" → L/s（试验包络条件）"],
    ["拟合公式","Q = "+fmt(f.c,4)+" × |ΔP|^"+fmt(f.n,5)+"  (L/s, Pa)"]
  ];
  $("basis").replaceChildren();
  for(const [k,v] of basis){const term=document.createElement("dt"),val=document.createElement("dd");term.textContent=k;val.textContent=v;$("basis").append(term,val);}
  const largest=f.rows.reduce((a,b)=>Math.abs(a.residPct)>Math.abs(b.residPct)?a:b);
  set("diagnostics","对数域 R² "+(f.r2===null?"无法计算":fmt(f.r2,5))+"。第 "+largest.id+" 点相对残差绝对值最大 ("+signed(largest.residPct)+"%)。");
  set("note",f.warnings.join(" ")||"参考压差位于实测范围内。");
  $("table").replaceChildren(...f.rows.map(s=>{
    const tr=document.createElement("tr");
    for(const v of [s.id,fmt(s.raw,2),fmt(s.corrected,2),fmt(s.q,2),fmt(s.pred,2),signed(s.residual),signed(s.residPct),s.dropPct===null?"—":signed(s.dropPct)]){
      const td=document.createElement("td");td.textContent=v;tr.append(td);
    }
    return tr;
  }));
  const comp=api.compare(book.runs,book.referencePa);
  set("comparison",comp.note||comp.before+" → "+comp.after+"："+pressure+" Pa 风量变化 "+signed(comp.differenceLS)+" L/s ("+signed(comp.percent)+"%)，换气次数变化 "+signed(comp.differenceACH)+" h⁻¹。");
  set("source","场次来源 · "+run.source);
  showStudy();
}
function editorLock(locked){
  for(const id of ["switch","reference","save","open","print","exportCsv","edit","newRun"]) $(id).disabled=locked;
}
function edit(add){
  if(add && book.runs.length>=50){set("message","单个场册最多 50 场。");return;}
  creating=add;
  const run=add?{name:"",building:book.runs[active].building,source:"",preparation:book.runs[active].preparation,stage:"original",volumeM3:book.runs[active].volumeM3,direction:"negative",pressureMode:"raw",flowUnit:"L/s",flowKind:"envelope",readings:[]}:book.runs[active];
  const form=$("form");
  for(const field of form.elements) if(field.name) field.value=field.name==="csv"?api.writeCsv(run.readings):run[field.name]??"";
  set("editTitle",add?"新增试验场次":"编辑场次资料与读数");set("editError","");set("message","");
  $("editor").hidden=false;editorLock(true);form.elements.namedItem("name").focus();
}
function closeEditor(){ $("editor").hidden=true;editorLock(false);$("edit").focus(); }
$("edit").onclick=()=>edit(false); $("newRun").onclick=()=>edit(true); $("cancel").onclick=closeEditor;
$("form").onsubmit=e=>{
  e.preventDefault();
  try{
    const fields=Object.fromEntries(new FormData(e.target)), readings=api.readCsv(fields.csv);delete fields.csv;
    for(const k of ["baselinePrePa","baselinePostPa","volumeM3"]) fields[k]=fields[k].trim()===""?null:Number(fields[k]);
    const run={...fields,readings};api.fit(run,book.referencePa);
    if(creating){book.runs.push(run);active=book.runs.length-1;}else book.runs[active]=run;
    closeEditor();render();set("message","已应用场次。导出场册可保存此次修改。");
  }catch(err){set("editError",err.message);}
};
function fileInput(id,onRead,onError){
  $(id).onchange=async e=>{
    const input=e.target,file=input.files[0];
    if(!file)return;
    try{
      if(file.size>4*1024*1024) throw new Error("单个文件须小于 4 MiB");
      onRead(await file.text(),file.name);
    }catch(err){set(onError,err.message);}finally{input.value="";}
  };
}
fileInput("csvFile",text=>{api.readCsv(text);$("form").elements.namedItem("csv").value=text;set("editError","");},"editError");
fileInput("open",(text,name)=>{const imported=api.validate(JSON.parse(text));book=imported;active=0;render();set("message","已打开 "+name);},"message");
$("reference").onchange=e=>{
  const p=e.target.valueAsNumber;
  try{api.validate({...book,referencePa:p});book.referencePa=p;render();set("message","");}
  catch(err){e.target.value=book.referencePa;set("message",err.message+"。已恢复原参考压力。");}
};
$("switch").onchange=e=>{active=Number(e.target.value);render();set("message","");};
$("save").onclick=()=>download("pressure-fit.json",JSON.stringify(book,null,2)+"\n","application/json");
$("exportCsv").onclick=()=>download("residuals-"+(active+1)+".csv",api.residualCsv(result),"text/csv;charset=utf-8");
$("print").onclick=()=>window.print();
render(); new ResizeObserver(drawPlot).observe($("plot"));
