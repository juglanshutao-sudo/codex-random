"use strict";
const $ = id => document.getElementById(id);
const nfmt = (n,d=3) => Number(n.toFixed(d)).toString();
const size = n => Number(n.toPrecision(4)).toString();
const pct = n => n.toFixed(2);
const inputKeys = ["name","initial_g","tolerance_pct","pan_g","target_pct"];
let sample, result;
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
      input.addEventListener("input",()=>{row[key]=input.value; calculate();});
      td.append(input); tr.append(td);
    }
    const del=tag("button","×","remove");
    del.setAttribute("aria-label","删除第 "+(i+1)+" 层"); del.disabled=sample.sieves.length===1;
    del.onclick=()=>{sample.sieves.splice(i,1); buildStack(); calculate();};
    const cell=tag("td"); cell.append(del); tr.append(tag("td","—","passing"),cell); $("rows").append(tr);
  });
  $("count").textContent=sample.sieves.length+" 层 + 底盘";
}
function useSample(s){sample=structuredClone(s); inputKeys.forEach(k=>$(k).value=sample[k]);buildStack();calculate();}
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
    b.onclick=()=>{sample.target_pct=q.percent;$("target_pct").value=q.percent;calculate();};
    $("quantiles").append(b);
  }
  $("trace").textContent=details(result.percentiles.find(q=>q.percent===current));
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
    const el=shape("text",{x:xx,y:yy,fill:color,"font-size":w<380?10:11,"font-family":"monospace","text-anchor":anchor});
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
    if(point===rows[0]||point===rows.at(-1)||(xx-last>56 && r-xx>55)){label(xx,b+17,size(point.mm));last=xx;}
  }
  const q=result.percentiles.find(p=>p.percent===Number(sample.target_pct));
  if(q.mm){
    line(l,y(q.percent),x(q.mm),y(q.percent),"#f5ba78",{"stroke-dasharray":"4 4"});
    line(x(q.mm),y(q.percent),x(q.mm),b,"#f5ba78",{"stroke-dasharray":"4 4"});
  }
  shape("polyline",{points:rows.map(p=>x(p.mm)+","+y(p.passing_pct)).join(" "),fill:"none",stroke:"#ddec93","stroke-width":2.7});
  for(const p of rows){
    const dot=shape("circle",{cx:x(p.mm),cy:y(p.passing_pct),r:3.8,fill:"#193b33",stroke:"#ddec93","stroke-width":2});
    shape("title",{},dot).textContent=size(p.mm)+" mm · "+pct(p.passing_pct)+"%";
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
  try{result=Sieve.analyze(sample);}catch(e){
    result=null; $("legendtext").textContent="待录入"; audit("数据待补全",e.message,"bad"); $("save").disabled=true;
    document.querySelectorAll(".passing").forEach(td=>td.textContent="—");
    $("recovered").textContent=""; $("quantiles").replaceChildren(); $("trace").textContent=e.message; plot(); return;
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
inputKeys.forEach(k=>$(k).addEventListener("input",()=>{sample[k]=$(k).value;calculate();}));
$("add").onclick=()=>{
  if(sample.sieves.length===128){say("最多 128 层。",true);return;}
  sample.sieves.push({mm:"",retained_g:""});buildStack();calculate();$("rows").lastChild.querySelector("input").focus();
};
$("examples").onchange=e=>{if(e.target.value!==""){useSample(SAMPLES[Number(e.target.value)]);e.target.value="";say("已载入参考样表。");}};
$("open").onclick=()=>$("file").click();
$("file").onchange=async e=>{
  const f=e.target.files[0];if(!f)return;
  try{
    if(f.size>150000)throw Error("记录超过 150 KB。");
    const input=Sieve.readReport(JSON.parse(await f.text())); useSample(input); say("已导入称量记录，结果已重新计算。");
  }catch(err){say("导入失败 · "+err.message,true);}
  e.target.value="";
};
$("save").onclick=()=>{
  const file=new Blob([JSON.stringify(Sieve.report(sample),null,2)+"\n"],{type:"application/json"});
  const link=tag("a"); const url=URL.createObjectURL(file);link.href=url;
  link.download=(sample.name.replace(/[^\p{L}\p{N}._-]+/gu,"-")||"sample")+".sieve.json";link.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);say("报告已生成，包含原始称量、闭合结果和分位依据。");
};
useSample(SAMPLES[0]); new ResizeObserver(plot).observe($("plot"));
