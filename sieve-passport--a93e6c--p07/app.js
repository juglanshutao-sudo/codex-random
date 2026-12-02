"use strict";
const $ = id => document.getElementById(id);
const nfmt = (n,d=3) => Number(n.toFixed(d)).toString();
const size = n => Number(n.toPrecision(4)).toString();
const pct = n => n.toFixed(2);
const inputKeys = ["name","initial_g","tolerance_pct","pan_g","target_pct"];
let sample, result, dirty = false, lastField;
function tag(name, text, cls){
  const node=document.createElement(name);
  if (text !== undefined) node.textContent=text;
  if (cls) node.className=cls;
  return node;
}
function say(text, error=false){$("notice").textContent=text; $("notice").className=error?"error":"";}
function buildStack(){
  $("rows").replaceChildren();
  sample.sieves.forEach((row,i)=>{
    const tr=tag("tr");
    for(const [key, label] of [["mm","孔径 mm"],["retained_g","留存 g"]]){
      const td=tag("td"), input=tag("input");
      input.value=row[key]; input.inputMode="decimal"; input.setAttribute("aria-label","第 "+(i+1)+" 层"+label);
      input.addEventListener("focus",()=>{lastField=input;});
      input.addEventListener("input",()=>{
        dirty=true;row[key]=input.value;
        if(key==="retained_g" && row.weighing && (input.value.trim()==="" || Number(input.value)!==Sieve.netWeighing(row.weighing))){delete row.weighing;input.classList.remove("tare-done");input.removeAttribute("title");loadVessel();}
        if(key==="mm")syncVessels();
        calculate();
      });
      if(key==="retained_g" && row.weighing){input.classList.add("tare-done");input.title="已记录空容器与容器加样读数";}
      td.append(input); tr.append(td);
    }
    const del=tag("button","×","remove");
    del.setAttribute("aria-label","删除第 "+(i+1)+" 层"); del.disabled=sample.sieves.length===1;
    del.onclick=()=>{dirty=true; sample.sieves.splice(i,1); buildStack(); calculate();};
    const cell=tag("td"); cell.append(del); tr.append(tag("td","—","passing"),cell); $("rows").append(tr);
  });
  $("count").textContent=sample.sieves.length+" 层 + 底盘"; syncVessels();
}
function useSample(s){
  sample=s; dirty=false; lastField=null;
  inputKeys.forEach(k=>$(k).value=sample[k]);
  $("vessel").replaceChildren();
  buildStack(); setView("weigh",false); calculate();
}
function desc(q){
  switch(q.kind){
  case "above":return "> "+q.lower_mm;
  case "below":return "< "+q.upper_mm;
  case "plateau":return q.lower_mm+"–"+q.upper_mm;
  case "measured":return String(q.mm);
  case "withheld":return "暂缓";
  default:return size(q.mm);
  }
}
function details(q){
  const kinds={interpolated:"筛间对数内插",measured:"实测筛点",above:"大于最大筛孔",below:"小于最小筛孔",plateau:"水平段内无唯一解",withheld:"质量闭合超差，请复核称量"};
  return "D"+q.percent+" · "+kinds[q.kind]+(q.points.length?"　"+q.points.map(p=>size(p.mm)+" mm / "+pct(p.passing_pct)+"%").join(" → "):"");
}
function showQuantiles(){
  $("quantiles").replaceChildren(); const current=Number(sample.target_pct);
  for(const q of result.percentiles){
    const b=tag("button",undefined,q.percent===current?"chosen":""); b.setAttribute("aria-pressed",String(q.percent===current));
    b.setAttribute("aria-label","D"+q.percent+" "+desc(q)+(q.kind==="withheld"?"":" mm"));
    b.append(tag("b","D"+q.percent+" / mm"),tag("span",desc(q)));
    b.onclick=()=>{dirty=true; sample.target_pct=q.percent;$("target_pct").value=q.percent;calculate();};
    $("quantiles").append(b);
  }
  const selected=result.percentiles.find(q=>q.percent===current);
  $("trace").textContent=details(selected); $("traceLinks").replaceChildren();
  for(const point of selected.points){
    const idx=result.rows.findIndex(row=>row.mm===point.mm);
    const button=tag("button","回看 "+point.mm+" mm");
    button.onclick=()=>focusRow(idx);
    $("traceLinks").append(button);
  }
  $("mobileReading").textContent="D"+selected.percent+" "+desc(selected)+(selected.kind==="withheld"?"":" mm");
}
function plot(){
  const host=$("plot");
  if (!result){host.replaceChildren(tag("p","补全有效称量后显示曲线。","empty"));return;}
  const rows=[...result.rows].reverse(), w=Math.max(268,host.clientWidth-20), h=Math.min(280,Math.max(210,w*0.4));
  const l=36,r=w-25,t=20,b=h-30;
  let min=rows[0].mm,max=rows.at(-1).mm;
  if(min===max){min/=2;max*=2;}
  const x=d=>l+(r-l)*(Math.log(d)-Math.log(min))/(Math.log(max)-Math.log(min));
  const y=p=>b-(b-t)*p/100;
  const NS="http://www.w3.org/2000/svg";
  function shape(type,attrs={},parent=svg){
    const e=document.createElementNS(NS,type);
    for(const [key,value] of Object.entries(attrs))e.setAttribute(key,value);
    if(parent)parent.append(e);return e;
  }
  const svg=shape("svg",{viewBox:[0,0,w,h].join(" "),role:"img","aria-label":"实收质量通过率对数孔径曲线，逐点数值见称重表。"},null);
  const line=(x1,y1,x2,y2,stroke,extra={})=>shape("line",{x1,y1,x2,y2,stroke,...extra});
  function label(xx,yy,text,anchor="middle",color="#d2decd"){
    const el=shape("text",{x:xx,y:yy,fill:color,"font-size":w<380?12:11,"font-family":"monospace","text-anchor":anchor});
    el.textContent=text;
  }
  for(let p=0;p<=100;p+=20){line(l,y(p),r,y(p),"#49655a");label(l-7,y(p)+4,p,"end");}
  for(let e=Math.floor(Math.log10(min));e<=Math.ceil(Math.log10(max));e++){
    for(let m=1;m<=9;m++){
      const d=m*10**e;if(d>=min && d<=max)line(x(d),t,x(d),b,m===1?"#567266":"#304f43");
    }
  }
  let last=-Infinity;
  for(const point of rows){
    const xx=x(point.mm);
    if(point===rows[0]||point===rows.at(-1)||(xx-last>56 && r-xx>55)){label(xx,b+17,String(point.mm));last=xx;}
  }
  const q=result.percentiles.find(p=>p.percent===Number(sample.target_pct));
  if(q.mm){
    line(l,y(q.percent),x(q.mm),y(q.percent),"#f5ba78",{"stroke-dasharray":"4 4"});
    line(x(q.mm),y(q.percent),x(q.mm),b,"#f5ba78",{"stroke-dasharray":"4 4"});
  }
  shape("polyline",{points:rows.map(p=>x(p.mm)+","+y(p.passing_pct)).join(" "),fill:"none",stroke:"#ddec93","stroke-width":2.7});
  for(const p of rows){
    const dot=shape("circle",{cx:x(p.mm),cy:y(p.passing_pct),r:3.8,fill:"#193b33",stroke:"#ddec93","stroke-width":2});
    shape("title",{},dot).textContent=p.mm+" mm · "+pct(p.passing_pct)+"%";
  }
  if(q.mm){
    shape("circle",{cx:x(q.mm),cy:y(q.percent),r:4.8,fill:"#f5ba78",stroke:"#193b33","stroke-width":1.5});
    const left=x(q.mm)>l+50;
    const offsetY=left && y(q.percent)>30 ? -9 : 17;
    label(x(q.mm)+(left?-8:8),y(q.percent)+offsetY,"D"+q.percent,left?"end":"start","#f5ba78");
  } else if(q.kind==="plateau"){
    line(x(q.lower_mm),y(q.percent),x(q.upper_mm),y(q.percent),"#f5ba78",{"stroke-width":4});
  }
  host.replaceChildren(svg);
}
function audit(title,text,cls){
  $("audit").className="audit "+cls; $("audit").replaceChildren(tag("b",title),tag("span",text));
}
function calculate(){
  say("");
  let queryMessage="";
  try{Sieve.target($("target_pct").value);}catch(e){queryMessage="查询需为 0 与 100 之间的有效数值。当前显示、导出沿用 D"+sample.target_pct+"。";}
  $("queryHint").textContent=queryMessage;
  $("target_pct").setAttribute("aria-invalid",String(Boolean(queryMessage)));
  try{result=Sieve.analyze(sample);}catch(e){
    result=null; $("legendtext").textContent="待录入"; audit("数据待补全",e.message,"bad"); $("save").disabled=true;
    document.querySelectorAll(".passing").forEach(td=>td.textContent="—");
    $("recovered").textContent=""; $("mobileReading").textContent=""; $("traceLinks").replaceChildren(); $("quantiles").replaceChildren(); $("trace").textContent=e.message; plot(); return;
  }
  $("save").disabled=false;
  const within=result.status==="within_tolerance";
  $("legendtext").textContent=within?"实测通过率":"超差待复核";
  const signed=(val,d)=>(val>0?"+":"")+nfmt(val,d);
  audit(within?"质量闭合在容差内":"质量闭合超差", "差 "+signed(result.delta_g,6)+" g · "+((result.delta_pct>0?"+":"")+Number(result.delta_pct.toPrecision(8)))+"%",within?"good":"bad");
  document.querySelectorAll(".passing").forEach((td,i)=>td.textContent=pct(result.rows[i].passing_pct));
  $("recovered").textContent="实收 "+nfmt(result.recovered_g,6)+" g";
  showQuantiles(); plot();
}
inputKeys.forEach(k=>$(k).addEventListener("input",()=>{
  if(k==="target_pct"){
    try{sample[k]=Sieve.target($(k).value);dirty=true;}catch{/* keep the last committed query */}
  }else{
    dirty=true;sample[k]=$(k).value;
    if(k==="pan_g" && sample.pan_weighing && ($(k).value.trim()==="" || Number($(k).value)!==Sieve.netWeighing(sample.pan_weighing))){delete sample.pan_weighing;loadVessel();}
  }
  calculate();
}));
$("pan_g").onfocus=()=>{lastField=$("pan_g");};
function setView(view,scroll=true){
  $("bench").dataset.view=view;
  $("tabWeigh").setAttribute("aria-pressed",String(view==="weigh"));
  $("tabReview").setAttribute("aria-pressed",String(view==="review"));
  if(scroll && matchMedia("(max-width:690px)").matches){
    if(view==="weigh" && lastField?.isConnected){lastField.focus({preventScroll:true});lastField.scrollIntoView({block:"center"});}
    else $("mobileNav").scrollIntoView({block:"start"});
  }
  if(view==="review")plot();
}
function focusRow(index){
  setView("weigh",false);
  document.querySelectorAll(".trace-row").forEach(r=>r.classList.remove("trace-row"));
  const row=$("rows").children[index];
  row.classList.add("trace-row");
  const f=row.querySelectorAll("input")[1];f.focus({preventScroll:true});f.scrollIntoView({block:"center"});
}
$("tabWeigh").onclick=()=>setView("weigh");
$("tabReview").onclick=()=>setView("review");
function syncVessels(){
  const prev=$("vessel").value;
  $("vessel").replaceChildren();
  sample.sieves.forEach((r,i)=>$("vessel").add(new Option((i+1)+" · "+(r.mm||"—")+" mm",String(i))));
  $("vessel").add(new Option("底盘","pan"));
  if([...$("vessel").options].some(o=>o.value===prev))$("vessel").value=prev;
  loadVessel();
}
function loadVessel(){
  const pan=$("vessel").value==="pan";
  const row=sample.sieves[Number($("vessel").value)];
  const pair=pan?sample.pan_weighing:row?.weighing;
  $("tare_g").value=pair?.tare_g??""; $("gross_g").value=pair?.gross_g??"";
  $("pan_g").classList.toggle("tare-done",Boolean(sample.pan_weighing)); previewNet();
}
function previewNet(){
  try{
    const net=Sieve.netWeighing({tare_g:$("tare_g").value,gross_g:$("gross_g").value});
    $("net").textContent="净留存 "+net+" g"; $("applyTare").disabled=false;
  }catch(e){
    $("net").textContent=$("tare_g").value && $("gross_g").value?e.message:"填入两次读数后可采用净重。";
    $("applyTare").disabled=true;
  }
}
$("vessel").onchange=loadVessel;
$("tare_g").oninput=$("gross_g").oninput=previewNet;
$("applyTare").onclick=()=>{
  const pair={tare_g:Number($("tare_g").value),gross_g:Number($("gross_g").value)};
  const net=Sieve.netWeighing(pair), id=$("vessel").value;
  if(id==="pan"){sample.pan_g=net;sample.pan_weighing=pair;$("pan_g").value=net;}
  else{sample.sieves[Number(id)].retained_g=net;sample.sieves[Number(id)].weighing=pair;}
  dirty=true;buildStack();calculate();say("已记录两次称量，净留存 "+net+" g。");
};
$("add").onclick=()=>{
  if(sample.sieves.length===128){say("最多 128 层。",true);return;}
  dirty=true; sample.sieves.push({mm:"",retained_g:""});buildStack();calculate();$("rows").lastChild.querySelector("input").focus();
};
function replaceAllowed(){return !dirty || confirm("替换当前工作表？未导出的修改将被丢弃。");}
$("examples").onchange=e=>{
  const choice=e.target.value;e.target.value="";
  if(!choice || !replaceAllowed())return;
  if(choice==="new"){
    const next={name:"",initial_g:"",pan_g:"",target_pct:50,tolerance_pct:sample.tolerance_pct,
      sieves:sample.sieves.map(r=>({mm:r.mm,retained_g:""}))};
    useSample(next);$("name").focus();say("已沿用筛孔，新样品质量待填写。");
  }else{useSample(structuredClone(SAMPLES[Number(choice)]));say("已载入参考样表。");}
};
$("open").onclick=()=>$("file").click();
$("file").onchange=async e=>{
  const f=e.target.files[0];if(!f)return;
  try{
    if(f.size>Sieve.maxFileBytes)throw Error("记录超过 2 MiB。");
    const input=Sieve.readReport(JSON.parse(await f.text())); if(!replaceAllowed())return; useSample(input); say("已导入称量记录，结果已重新计算。");
  }catch(err){say("导入失败 · "+err.message,true);}finally{e.target.value="";}
};
$("save").onclick=()=>{
  const file=new Blob([Sieve.serialize(sample)],{type:"application/json"});
  const link=tag("a"); const url=URL.createObjectURL(file);link.href=url;
  link.download=(sample.name.replace(/[^\p{L}\p{N}._-]+/gu,"-")||"sample")+".sieve.json";link.click();dirty=false;
  setTimeout(()=>URL.revokeObjectURL(url),1000);say("报告已生成，包含原始称量、闭合结果和分位依据。");
};
useSample(structuredClone(SAMPLES[0])); new ResizeObserver(plot).observe($("plot"));
